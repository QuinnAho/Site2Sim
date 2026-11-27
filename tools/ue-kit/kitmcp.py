"""The mcp and smoke verbs' client side: call an editor's MCP tools and read the replies.

Standard library only. Epic's client (Engine/Extras/AgentTools/mcp/mcp_smoke.py) is imported
from the engine folder, never copied. load_client_module is the one seam tests replace.
The server shows four tools (list_toolsets, describe_toolsets, describe_tools, call_tool),
every real tool is reached through call_tool.
"""
import base64
import importlib.util
import json
import urllib.error
from pathlib import Path

CLIENT_REL = "Engine/Extras/AgentTools/mcp/mcp_smoke.py"
REASON_CHARS = 300  # enough of a tool's own error to read it in the verdict line
IMAGE_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


class McpFail(Exception):
    """A failed call with a plain reason, shown in the verdict line."""


def load_client_module(engine):
    """epic's client module from the engine folder."""
    path = Path(engine) / CLIENT_REL
    if not path.is_file():
        raise McpFail(f"Epic's MCP client not found at {path}")
    spec = importlib.util.spec_from_file_location("ue_mcp_smoke", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def url_for(port, cfg):
    return f"http://127.0.0.1:{port}{cfg['mcp'].get('path', '/mcp')}"


class Session:
    """one MCP session; every transport or protocol error becomes McpFail."""

    def __init__(self, mod, url, timeout):
        self.mod, self.url = mod, url
        self.client = mod.Client(url, timeout=timeout)
        self.calls = []

    def _guard(self, what, fn, *args):
        try:
            return fn(*args)
        except self.mod.McpError as e:
            raise McpFail(f"{what}: {str(e)[:REASON_CHARS]}") from None
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            raise McpFail(f"no MCP server at {self.url}: {e}") from None
        except ValueError as e:  # a reply body that is not JSON
            raise McpFail(f"{what}: unreadable reply: {e}") from None

    def __enter__(self):
        self._guard("initialize", self.client.initialize)
        return self

    def __exit__(self, *_):
        self.client.close()

    def call(self, name, arguments):
        return self._guard(name, self.client.call, name, arguments)


def answers(mod, url, timeout):
    """True when an MCP server answers initialize at url."""
    try:
        with Session(mod, url, timeout):
            return True
    except McpFail:
        return False


def wait_ready(mod, url, mcp_cfg, clock, sleep):
    """wait until the server runs tools, not just answers. returns the seconds waited.

    a fresh editor answers initialize while it still compiles shaders, and refuses every
    tool with its slow task message until that ends.
    """
    t0 = clock()
    while True:
        try:
            with Session(mod, url, mcp_cfg["timeout_sec"]) as s:
                read_reply(s.call("list_toolsets", {}))
            return clock() - t0
        except McpFail as e:
            if mcp_cfg["busy_marker"] not in str(e) or clock() - t0 >= mcp_cfg["ready_wait_sec"]:
                raise
        sleep(mcp_cfg["ready_retry_sec"])


QUIT_SCRIPT = 'import unreal\nunreal.SystemLibrary.quit_editor()\n"quitting"'


def ask_quit(mod, url, python_toolset, timeout):
    """ask the editor to quit cleanly. returns the reason when the ask fails.

    the reply is usually a 'Canceled' tool error, since the editor exits mid call, so the caller
    judges by whether the process is gone, never by this answer.
    """
    try:
        with Session(mod, url, timeout) as s:
            s.call("call_tool", call_tool_args(python_toolset, "execute_python",
                                               {"script": {"content": QUIT_SCRIPT, "language": "Python"}}))
    except McpFail as e:
        return str(e)
    return None


def read_reply(res):
    """split a tools/call result into text, parsed JSON and decoded images; fail on error or empty."""
    if not isinstance(res, dict):
        raise McpFail("reply is not an object")
    parts = res.get("content")
    parts = parts if isinstance(parts, list) else []
    texts = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text"]
    if res.get("isError"):
        first = " ".join(t.strip() for t in texts)[:REASON_CHARS] or "no message"
        raise McpFail(f"tool error: {first}")
    if not parts:
        raise McpFail("reply has no content")
    values = []
    for t in texts:
        try:
            values.append(json.loads(t))
        except ValueError:
            values.append(None)
    images = []
    for p in parts:
        if isinstance(p, dict) and p.get("type") == "image":
            try:
                images.append((p.get("mimeType", ""), base64.b64decode(p.get("data", ""), validate=True)))
            except ValueError as e:
                raise McpFail(f"image part is not valid base64: {e}") from None
    return {"texts": texts, "values": values, "images": images}


def return_value(reply):
    """the tool's returnValue; a JSON string (as VerifyKit returns) is parsed once more."""
    for v in reply["values"]:
        if isinstance(v, dict) and "returnValue" in v:
            rv = v["returnValue"]
            if isinstance(rv, str):
                try:
                    return json.loads(rv)
                except ValueError:
                    return rv
            return rv
    return None


def save_images(images, folder, stem):
    paths = []
    for i, (mime, data) in enumerate(images):
        folder.mkdir(parents=True, exist_ok=True)
        p = folder / f"{stem}-{i}.{IMAGE_EXT.get(mime, 'bin')}"
        p.write_bytes(data)
        paths.append(str(p))
    return paths


def call_tool_args(toolset, tool, arguments):
    return {"toolset_name": toolset, "tool_name": tool, "arguments": arguments}


def tool(session, toolset, name, arguments, rec, clock):
    """one call_tool round trip, timed into the run record. returns (reply, returnValue)."""
    t = clock()
    step = {"name": f"call {toolset}.{name}"}
    rec["steps"].append(step)
    try:
        reply = read_reply(session.call("call_tool", call_tool_args(toolset, name, arguments)))
    finally:
        step["seconds"] = round(clock() - t, 3)
    return reply, return_value(reply)


def request_for(args):
    """(server tool, arguments, label) for an mcp sub-verb."""
    if args.action == "list":
        return "list_toolsets", {}, "list"
    if args.action == "describe":
        return "describe_toolsets", {"toolset_names": [args.toolset], "include_schemas": True}, \
            f"describe {args.toolset}"
    try:
        arguments = json.loads(args.args) if args.args else {}
    except ValueError as e:
        raise McpFail(f"--args is not JSON: {e}") from None
    if not isinstance(arguments, dict):
        raise McpFail("--args must be a JSON object")
    return "call_tool", call_tool_args(args.toolset, args.tool, arguments), f"call {args.toolset}.{args.tool}"


def do_mcp(args, cfg, engine, run_dir, rec, clock, out=print):
    mod = load_client_module(engine)
    port = args.port or cfg["mcp_ports"]["editor"]
    name, arguments, label = request_for(args)
    t = clock()
    with Session(mod, url_for(port, cfg), args.timeout_sec or cfg["mcp"]["timeout_sec"]) as s:
        res = s.call(name, arguments)
    secs = round(clock() - t, 3)
    rec["steps"].append({"name": label, "tool": name, "arguments": arguments, "seconds": secs,
                         "isError": bool(isinstance(res, dict) and res.get("isError"))})
    # keep the raw reply, minus image bytes, beside the run record
    slim = dict(res) if isinstance(res, dict) else {"raw": res}
    if isinstance(slim.get("content"), list):
        slim["content"] = [
            {**p, "data": f"<{len(p.get('data', ''))} base64 chars>"}
            if isinstance(p, dict) and p.get("type") == "image" else p for p in slim["content"]]
    (run_dir / "reply.json").write_text(json.dumps(slim, indent=2), encoding="utf-8")
    reply = read_reply(res)
    images = save_images(reply["images"], run_dir, "image")
    rec["metrics"] = {"seconds": secs, "images": images, "textParts": len(reply["texts"])}
    text = "\n".join(reply["texts"])
    for want in args.expect:
        if want not in text:
            raise McpFail(f"reply does not contain {want!r}")
    cap = cfg["mcp"]["print_chars"]
    if text:
        out(text[:cap] + (f"\n... ({len(text) - cap} more chars in reply.json)" if len(text) > cap else ""))
    return f"{label} ok, {len(reply['texts'])} text, {len(images)} image parts, {secs:.2f}s"
