"""the real session: the only code here that talks to the editor, through the ue-kit's MCP client.

it joins an editor that is already running and never starts or stops one. the toolset and tool names
are the ones the earlier one-off scripts used. nothing in this file has run against an editor yet.
"""
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "ue-kit"
FAB = "FabToolset.FabToolset"

# execute_python returns its last expression and allows only top level imports
WAIT_SCRIPT = """import unreal
import os
def _check(listing, scan, sub):
    root = '/Game/Fab/Megascans/' + sub
    n = 0
    if unreal.EditorAssetLibrary.does_directory_exist(root):
        n = len([p for p in unreal.EditorAssetLibrary.list_assets(root, recursive=True, include_folder=False)
                 if ('_' + scan.lower()) in p.lower()])
    d = unreal.Paths.project_log_dir()
    for f in os.listdir(d):
        if f.endswith('.log') and 'backup' not in f.lower():
            try:
                with open(os.path.join(d, f), errors='ignore') as fh:
                    if 'Fab workflow completed for asset ' + listing in fh.read():
                        return 'log:%d' % n
            except OSError:
                pass
    return 'assets:%d' % n
_check({listing!r}, {scan!r}, {sub!r})
"""
SAVE_SCRIPT = """import unreal
unreal.EditorAssetLibrary.save_directory('/Game/Fab', only_if_is_dirty=True, recursive=True)
'saved'
"""
SUB = {"surface": "Surfaces", "3d": "3D", "plant": "Plants"}


class EditorSession:
    def __init__(self, rec):
        self.rec, self.s = rec, None

    def __enter__(self):
        sys.path.insert(0, str(KIT))
        import kitmcp
        import uekit
        self.kitmcp = kitmcp
        cfg = uekit.load_config()
        mod = kitmcp.load_client_module(uekit.find_engine(cfg["uproject_path"]))
        url = kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
        if not kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
            raise kitmcp.McpFail("no editor answers on the MCP port, open one first")
        self.py = cfg["verify_kit"]["python_toolset"]
        self.s = kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"])
        self.s.__enter__()
        return self

    def __exit__(self, *a):
        self.s.__exit__(*a)

    def _call(self, toolset, tool, args):
        return self.kitmcp.tool(self.s, toolset, tool, args, self.rec, time.monotonic)[1]

    def _py(self, script):
        return self._call(self.py, "execute_python", {"script": {"content": script, "language": "Python"}})

    def search(self, args):
        return self._call(FAB, "SearchFabListings", args)

    def details(self, listing_id):
        return self._call(FAB, "GetFabListingDetails", {"listingId": listing_id})

    def install(self, args):
        return self._call(FAB, "InstallFabListing", args)

    def wait_done(self, listing_id, scan_id, kind, timeout_sec, poll_sec=5):
        """'log' or 'registry' when done, 'timeout' otherwise. a registry hit counts once the number of
        assets with the scan id stops growing between two polls, since assets show up while an import runs."""
        end, last = time.monotonic() + timeout_sec, None
        while time.monotonic() < end:
            got = str(self._py(WAIT_SCRIPT.format(listing=listing_id, scan=scan_id or "", sub=SUB[kind])))
            how, _, n = got.partition(":")
            if how == "log":
                return "log"
            if int(n or 0) > 0 and n == last:
                return "registry"
            last = n
            time.sleep(poll_sec)
        return "timeout"

    def save_all(self):
        if "saved" not in str(self._py(SAVE_SCRIPT)):
            raise self.kitmcp.McpFail("the editor did not confirm the save")

    def export_base_color(self, kind, folder):
        """part 2: export a surface's base colour to a scratch folder. not written yet, so no measures."""
        return None

    def sleep(self, sec):
        time.sleep(sec)
