"""test doubles for the kit: an in-process MCP server and a stand-in for Epic's client.

the stand-in speaks the same JSON-RPC over HTTP with the same surface (Client, McpError),
so the verbs are tested where no engine is installed. the real client is tested too when it is.
"""
import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class McpError(RuntimeError):
    pass


class Client:
    def __init__(self, url, protocol="2025-11-25", timeout=120.0):
        self.url, self.timeout, self.session, self.next_id = url, timeout, None, 1

    def _post(self, message):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(self.url, data=json.dumps(message).encode(), headers=headers,
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                self.session = r.headers.get("Mcp-Session-Id") or self.session
                body = r.read().decode()
        except urllib.error.HTTPError as e:
            raise McpError(f"{message.get('method')}: HTTP {e.code}") from None
        if "id" not in message:
            return None
        for line in body.splitlines():
            if line.startswith("data:"):
                data = json.loads(line[5:])
                if data.get("id") == message["id"]:
                    return data
        return json.loads(body) if body.strip() else None

    def request(self, method, params=None):
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params or {}}
        self.next_id += 1
        answer = self._post(msg) or {}
        if "error" in answer:
            raise McpError(f"{method}: JSON-RPC error {answer['error']}")
        return answer.get("result") or {}

    def initialize(self):
        result = self.request("initialize", {"protocolVersion": "2025-11-25"})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    def call(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self):
        pass


class StandInModule:
    Client = Client
    McpError = McpError


def text(value):
    return {"type": "text", "text": json.dumps(value)}


def serve(answer):
    """start a fake server. answer(name, arguments) gives a tools/call result. returns (server, port)."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            msg = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if "id" not in msg:
                self.send_response(202)
                self.end_headers()
                return
            method = msg.get("method")
            if method == "initialize":
                result = {"protocolVersion": "2025-11-25", "serverInfo": {"name": "fake"}, "capabilities": {}}
            elif method == "tools/call":
                result = answer(msg["params"]["name"], msg["params"].get("arguments") or {})
            else:
                result = {}
            body = json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}).encode()
            self.send_response(200)
            self.send_header("Mcp-Session-Id", "s1")
            self.send_header("Content-Type", "text/event-stream")
            data = b"data: " + body + b"\n\n"
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def verdict(capsys):
    """the last line the verb printed."""
    lines = capsys.readouterr().out.strip().splitlines()
    print("verdict:", lines[-1])
    return lines[-1]
