"""the real session: the only code here that talks to the editor, through the ue-kit's MCP client.

it joins an editor that is already running and never starts or stops one. the toolset and tool names
are the ones the earlier one-off scripts used.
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
# exports one texture of an installed folder (name ending _B or _H) as a png into a scratch folder.
# the last expression is the file path, or 'none:<why>'
EXPORT_SCRIPT = """import unreal
import os
def _export(root, suffix, out_dir, stem):
    if not unreal.EditorAssetLibrary.does_directory_exist(root):
        return 'none:no folder'
    names = [p for p in unreal.EditorAssetLibrary.list_assets(root, recursive=True, include_folder=False)
             if p.split('/')[-1].split('.')[0].lower().endswith('_' + suffix)]
    if not names:
        return 'none:no texture'
    names.sort(key=lambda p: p.split('/')[-1])
    tex = unreal.EditorAssetLibrary.load_asset(names[-1])
    if not isinstance(tex, unreal.Texture2D):
        return 'none:not a texture'
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, stem + '_' + suffix + '.png')
    task = unreal.AssetExportTask()
    task.object = tex
    task.filename = path
    task.automated = True
    task.prompt = False
    task.replace_identical = True
    unreal.Exporter.run_asset_export_task(task)
    return path if os.path.isfile(path) else 'none:export wrote nothing'
_export({root!r}, {suffix!r}, {out!r}, {stem!r})
"""
SUB = {"surface": "Surfaces", "3d": "3D", "plant": "Plants"}


def is_busy(exc):
    return "slow task" in str(exc).lower()


class EditorSession:
    busy_wait_sec = 600

    def __init__(self, rec, scratch=None):
        self.rec, self.s = rec, None
        self.scratch = Path(scratch) if scratch else KIT.parents[1] / ".runs" / "ap" / "tex"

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
        """one tool call. an editor busy with a slow task (shaders, asset scan) refuses editor tools, so wait and ask again."""
        end = time.monotonic() + self.busy_wait_sec
        while True:
            try:
                return self.kitmcp.tool(self.s, toolset, tool, args, self.rec, time.monotonic)[1]
            except Exception as e:  # noqa: BLE001 - judged by its text
                if not is_busy(e) or time.monotonic() > end:
                    raise
                time.sleep(10)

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

    def _export(self, kind, folder, suffix):
        root = f"/Game/Fab/Megascans/{SUB[kind]}/{folder}"
        got = str(self._py(EXPORT_SCRIPT.format(root=root, suffix=suffix, out=self.scratch.as_posix(), stem=folder)))
        got = got.strip().strip('"')
        return None if got.startswith("none") or not Path(got).is_file() else got

    def export_base_color(self, kind, folder):
        """the path of the exported base colour png (texture name ending _B), or None."""
        return self._export(kind, folder, "b")

    def export_height(self, kind, folder):
        """the path of the exported height png (name ending _H), or None. only a High tier has one."""
        return self._export(kind, folder, "h")

    def sleep(self, sec):
        time.sleep(sec)
