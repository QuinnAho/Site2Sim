"""block 3b: a rerun of the grass step loads the assets a clear left behind, no unreal. stand-in libraries."""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
from site2sim_build import asset_reuse as A  # noqa: E402
from site2sim_build import leaf_tile as L  # noqa: E402


class Eal:
    def __init__(self, existing, loadable=True):
        self.existing, self.loadable, self.loaded = existing, loadable, []

    def does_asset_exist(self, path):
        return path in self.existing

    def load_asset(self, path):
        self.loaded.append(path)
        return f"loaded:{path}" if self.loadable else None


class Tools:
    def __init__(self, result="made"):
        self.result, self.calls = result, []

    def create_asset(self, name, folder, cls, factory):
        self.calls.append((name, folder, cls, factory))
        return self.result


def test_an_existing_asset_is_loaded_and_never_created():
    eal, tools = Eal({"/G/step_grass/LGT_a"}), Tools()
    got = A.load_or_create(eal, tools, "LGT_a", "/G/step_grass", "cls", "fac")
    print("got", got, "loaded", eal.loaded, "creates", tools.calls)
    assert got == "loaded:/G/step_grass/LGT_a"
    assert eal.loaded == ["/G/step_grass/LGT_a"]
    assert tools.calls == []


def test_an_absent_asset_is_created_and_never_loaded():
    eal, tools = Eal(set()), Tools("made")
    got = A.load_or_create(eal, tools, "LGT_a", "/G/step_grass", "cls", "fac")
    print("got", got, "creates", tools.calls)
    assert got == "made"
    assert tools.calls == [("LGT_a", "/G/step_grass", "cls", "fac")]
    assert eal.loaded == []


def test_a_create_that_gives_none_raises_with_the_path():
    with pytest.raises(RuntimeError, match="could not create /G/step_grass/LGT_a"):
        A.load_or_create(Eal(set()), Tools(None), "LGT_a", "/G/step_grass", "cls", "fac")


def test_an_existing_asset_that_will_not_load_raises_and_never_creates():
    tools = Tools()
    with pytest.raises(RuntimeError, match="could not be loaded"):
        A.load_or_create(Eal({"/G/f/x"}, loadable=False), tools, "x", "/G/f", "cls", "fac")
    assert tools.calls == []


def test_the_patch_maker_command_renders():
    # the patch maker saves materials and needs the commandlet's rendering, the tile maker has its own args
    first, second = L.make_commands("open70_pulled", "/Game/Sites/_shared")
    print(first)
    head = f"python tools/ue-kit/uekit.py run {L.PATCH_MAKER} --ue-arg -AllowCommandletRendering "
    assert first.startswith(head)
    assert "--env GG_ROOT=/Game/Sites/_shared" in first
    assert "-AllowCommandletRendering" not in second
