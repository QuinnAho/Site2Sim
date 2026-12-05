"""a fake session for the verbs: scripted replies, a record of every call, and folders made on disk the
way the editor would make them once an install finishes."""
from pathlib import Path

from fkplan import KIND_DIR


class FakeSession:
    def __init__(self, content, details=None, install_first=None, throttle=0, done="log", pages=None):
        self.content, self.details_by_id = Path(content), details or {}
        self.first, self.throttle, self.done = install_first, throttle, done
        self.pages = pages
        self.calls, self.slept, self.asked = [], [], []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def _ping(self, name, arg):
        self.calls.append((name, arg))

    def search(self, args):
        self._ping("search", args)
        if self.pages is not None:
            return self.pages.pop(0)
        return {"results": [{"listingId": i, "free": True} for i in self.details_by_id]}

    def details(self, listing_id):
        self._ping("details", listing_id)
        return self.details_by_id[listing_id]

    def install(self, args):
        self._ping("install", args)
        if self.throttle:
            self.throttle -= 1
            raise RuntimeError("tool error: Too many requests, slow down")
        if "fileId" not in args:
            return {**self.first, "listingId": args["listingId"], "title": args["title"]}
        return {"listingId": args["listingId"], "status": "handed-to-editor", "title": args["title"]}

    def wait_done(self, listing_id, scan_id, kind, timeout_sec):
        self._ping("wait", listing_id)
        if self.done == "timeout":
            return "timeout"
        title = next(a["title"] for n, a in reversed(self.calls) if n == "install")
        (self.content / "Fab" / "Megascans" / KIND_DIR[kind] / f"{title}_{scan_id}").mkdir(parents=True)
        return self.done

    def save_all(self):
        self._ping("save", None)

    def export_base_color(self, kind, folder):
        self._ping("export", folder)
        return None

    def export_height(self, kind, folder):
        return None

    def sleep(self, sec):
        self.slept.append(sec)
