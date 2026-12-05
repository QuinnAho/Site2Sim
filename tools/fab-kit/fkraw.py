"""save every raw reply of a scout run, and replay them with no editor.

RawSaver wraps a live session and writes each search page, details reply and first install call to a
folder. Replay answers the same calls from that folder, so a rank can be redone after a change to a
need's words or the weights. a replay cannot install, wait or export.
"""
import json
from pathlib import Path


def search_key(args):
    return json.dumps(args, sort_keys=True)


def _put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1), encoding="utf-8")


class RawSaver:
    def __init__(self, inner, folder):
        self.inner, self.dir = inner, Path(folder)
        self.index = []

    def __enter__(self):
        self.inner.__enter__()
        return self

    def __exit__(self, *a):
        _put(self.dir / "index.json", self.index)
        return self.inner.__exit__(*a)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def search(self, args):
        r = self.inner.search(args)
        name = f"search/{len(self.index):04d}.json"
        self.index.append({"key": search_key(args), "file": name})
        _put(self.dir / name, r)
        return r

    def details(self, listing_id):
        r = self.inner.details(listing_id)
        _put(self.dir / "details" / f"{listing_id}.json", r)
        return r

    def install(self, args):
        r = self.inner.install(args)
        if "fileId" not in args:
            _put(self.dir / "install" / f"{args['listingId']}.json", r)
        return r


class Replay:
    def __init__(self, folder):
        self.dir = Path(folder)
        idx = json.loads((self.dir / "index.json").read_text(encoding="utf-8"))
        self.pages = {}
        for e in idx:
            self.pages.setdefault(e["key"], e["file"])

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def search(self, args):
        f = self.pages.get(search_key(args))
        if f is None:
            return {"results": []}  # a query this need did not ask when it was saved
        page = json.loads((self.dir / f).read_text(encoding="utf-8"))
        # only listings whose details were saved can be ranked again
        page["results"] = [r for r in page.get("results", []) if (self.dir / "details" / f"{r['listingId']}.json").is_file()]
        return page

    def details(self, listing_id):
        return json.loads((self.dir / "details" / f"{listing_id}.json").read_text(encoding="utf-8"))

    def install(self, args):
        if "fileId" in args:
            raise RuntimeError("a replay cannot install")
        return json.loads((self.dir / "install" / f"{args['listingId']}.json").read_text(encoding="utf-8"))

    def sleep(self, sec):
        return None
