"""lane gp step 3 part 1: the cover maps as unreal/cover_<n>.png and the build.json block. the packing, the
grid, no scores no file, the block, the manifest record and the checks' pure parts, pass and fail."""

import json

import numpy as np
import pytest
from pkg_helpers import GOLDEN, golden_sites

from site2sim.fetch import file_sha256
from site2sim.package.unreal import read_png8
from site2sim.process import engine_cover as E
from site2sim.process import ground_cover as G
from site2sim.process import ground_cover_tuning as T
from site2sim.process import run_process, score_tuning
from site2sim.request import load_request
from site2sim.validate import cover_checks as C


def test_pack_and_unpack_keep_every_group_in_its_channel():
    rng = np.random.default_rng(5)
    order = list(T.GROUPS)
    maps = {g: rng.integers(0, 256, (5, 6), dtype=np.uint8) for g in order}
    images = E.pack(maps, order)
    assert len(images) == 3 and all(i.shape == (5, 6, 4) and i.dtype == np.uint8 for i in images)
    # twelve groups: the leaf litter (lane gp step 3 part 2) fills the third image's fourth channel
    assert np.array_equal(images[2][..., 3], maps["leaf_litter"])
    back = E.unpack(images, order)
    assert all(np.array_equal(back[g], maps[g]) for g in order)
    assert np.array_equal(images[0][..., 3], maps["floor_forb"])
    assert np.array_equal(images[1][..., 2], maps["moss"])
    assert np.array_equal(images[1][..., 3], maps["talus_near"])
    assert np.array_equal(images[2][..., 2], maps["litter"])


def test_a_north_only_pattern_stays_north_and_the_block_is_made(tmp_path):
    rows, cols = 6, 8
    names = ["forest_floor", "grass", "bare_soil", "rock", "water_bed"]
    w = np.zeros((5, rows, cols), np.uint8)
    w[0, 0, :] = 255          # forest floor on the north row only
    w[1, 1:, :] = 255         # grass on the rest
    light = np.zeros((rows, cols), np.uint8)
    wet = np.ones((rows, cols))
    steep = np.zeros((rows, cols), np.uint8)
    build = {"site_id": "nowhere", "scale_cm": {"x": 100.0}, "location_cm": {"x": 0.0, "y": 0.0}}
    fields = {"cliff_foot": np.zeros((rows, cols)), "channel": np.zeros((rows, cols))}
    block = E.write_cover(tmp_path, build, w, names, light, wet, steep, None, fields)
    im0 = E.read_rgba8(tmp_path / "unreal/cover_0.png")
    assert im0.shape == (rows, cols, 4)
    # lawn (R): grass on rows 1 to 5, light 0 is gap = 1, wet 1 is 1, flat = 1
    assert (im0[0, :, 0] == 0).all() and (im0[1:, :, 0] == 255).all()
    # floor_fern (B): forest floor on row 0, light gap 0.3, wet 1 = 1, flat 1: 0.3 -> 76
    assert (im0[0, :, 2] == 76).all() and (im0[1:, :, 2] == 0).all()
    assert [f["file"] for f in block["files"]] == ["unreal/cover_0.png", "unreal/cover_1.png",
                                                    "unreal/cover_2.png"]
    assert block["files"][0]["sha256"] == file_sha256(tmp_path / "unreal/cover_0.png")
    g = {x["group"]: x for x in block["groups"]}
    assert (g["lawn"]["file"], g["lawn"]["channel"]) == ("unreal/cover_0.png", "r")
    assert (g["moss"]["file"], g["moss"]["channel"]) == ("unreal/cover_1.png", "b")
    assert g["lawn"]["mean_cover"] == pytest.approx(5 / 6)
    assert g["lawn"]["share_over_half"] == pytest.approx(5 / 6)
    assert block["patch"] is None and block["stored_cap_patch"] == T.STORED_CAP_PATCH
    # the site's expected lady fern: 0.4 per m2 at cover 1, 8 vertices of 76/255 on a 1 m pitch
    fern = next(c for c in block["classes"] if c["class"] == "lady_fern")
    assert fern["expected_count"] == {"site": round(0.4 * 8 * 76 / 255), "patch": None}
    # the block is what a reader of the files gets
    again = E.block_from_images(build, [E.read_rgba8(tmp_path / f["file"]) for f in block["files"]],
                                [f["sha256"] for f in block["files"]])
    assert again == block


def test_no_scores_no_files(tmp_path):
    w = np.zeros((4, 3, 3), np.uint8)
    build = {"site_id": "x", "scale_cm": {"x": 100.0}, "location_cm": {"x": 0.0, "y": 0.0}}
    assert E.write_cover(tmp_path, build, None, [], None, None, None) is None
    assert E.write_cover(tmp_path, build, w, ["a"] * 4, np.zeros((3, 3), np.uint8), None, None) is None
    assert not (tmp_path / "unreal").exists()


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    sites = golden_sites(tmp_path_factory.mktemp("g"))
    return run_process(load_request(GOLDEN / "request.json"), root=sites).site


def test_package_cover_is_on_the_paint_grid(site):
    b = json.loads((site / "unreal/build.json").read_text())
    assert b["schema_version"] == "0.10.0"
    paint = read_png8(site / b["paint_layers"][0]["file"])
    imgs = [E.read_rgba8(site / f["file"]) for f in b["ground_cover"]["files"]]
    gc = b["ground_cover"]
    print([i.shape for i in imgs], paint.shape, [(g["group"], g["mean_cover"]) for g in gc["groups"]])
    assert all(i.shape[:2] == paint.shape for i in imgs)
    assert [f["sha256"] for f in gc["files"]] == [file_sha256(site / f["file"]) for f in gc["files"]]
    m = json.loads((site / "site.json").read_text())
    assert m["schema_version"] == "0.10.0" and m["ground_cover"]["module"] == G.NAME
    out0 = {"file": "unreal/cover_0.png", "sha256": file_sha256(site / "unreal/cover_0.png")}
    assert out0 in m["provenance"]["outputs"]
    assert [c["class"] for c in m["ground_cover"]["classes"]] == list(T.CLASSES)


def test_the_scores_off_gives_no_cover(tmp_path_factory, monkeypatch):
    monkeypatch.setenv(score_tuning.ENV, "0")
    sites = golden_sites(tmp_path_factory.mktemp("off"))
    s = run_process(load_request(GOLDEN / "request.json"), root=sites).site
    b = json.loads((s / "unreal/build.json").read_text())
    assert "ground_cover" not in b and not (s / "unreal/cover_0.png").exists()
    assert "ground_cover" not in json.loads((s / "site.json").read_text())


def _block(site):
    return json.loads((site / "unreal/build.json").read_text())["ground_cover"]


def test_cover_problems_pass_and_fail(site):
    block = _block(site)
    order = [g["group"] for g in block["groups"]]
    imgs = [E.read_rgba8(site / f["file"]) for f in block["files"]]
    want = {g: a.copy() for g, a in E.unpack(imgs, order).items()}
    shape = imgs[0].shape[:2]
    assert C.cover_problems(imgs, block, want, shape) == []
    assert C.cover_problems([np.flipud(i).copy() for i in imgs], block, want, shape)
    assert C.cover_problems([i[:-1] for i in imgs], block, want, shape)
    off = {**want, "moss": np.clip(want["moss"].astype(int) + 2, 0, 255).astype(np.uint8)}
    assert C.cover_problems(imgs, block, off, shape)


def test_bound_problems_pass_and_fail():
    block = {"groups": [{"group": g} for g in T.GROUPS]}
    bound = {g: np.array([[0, 100], [255, 0]], np.uint8) for g in T.GROUPS}
    ok = {g: np.array([[0, 100], [200, 0]], np.uint8) for g in T.GROUPS}
    assert C.bound_problems(E.pack(ok, list(T.GROUPS)), block, bound) == []
    leak = {**ok, "lawn": np.array([[7, 100], [200, 0]], np.uint8)}
    assert any("bound is 0" in p for p in C.bound_problems(E.pack(leak, list(T.GROUPS)), block, bound))
    over = {**ok, "moss": np.array([[0, 101], [200, 0]], np.uint8)}
    assert any("more cover" in p for p in C.bound_problems(E.pack(over, list(T.GROUPS)), block, bound))


def test_class_problems_pass_and_fail(site):
    from site2sim.package.manifest import ground_cover_block

    b = json.loads((site / "unreal/build.json").read_text())
    names = [p["name"] for p in b["paint_layers"]]
    mb = ground_cover_block(b["ground_cover"], b["paint_layers"])
    assert C.class_problems(b["ground_cover"], mb, names) == []
    import copy

    bad = copy.deepcopy(b["ground_cover"])
    next(c for c in bad["classes"] if c["class"] == "bilberry")["license"] = ""
    assert C.class_problems(bad, mb, names)
    assert C.class_problems(b["ground_cover"], None, names)
    assert C.class_problems(b["ground_cover"], mb, names[:2])


def test_the_stored_count_follows_density_and_the_patch(site):
    block = _block(site)
    imgs = [E.read_rgba8(site / f["file"]) for f in block["files"]]
    whole = C.stored_count(block, imgs, 1.0, None)
    quarter = np.zeros(imgs[0].shape[:2], bool)
    quarter[:60, :60] = True
    part = C.stored_count(block, imgs, 1.0, quarter)
    print("stored whole", whole, "part", part)
    assert 0 < part < whole
    dense = {**block, "classes": [{**c, "density_per_m2": c["density_per_m2"] * 2} for c in block["classes"]]}
    assert C.stored_count(dense, imgs, 1.0, None) == pytest.approx(2 * whole, abs=2)


def test_block_cap_is_written_from_the_tuning_value(monkeypatch):
    build = {"site_id": "nowhere", "scale_cm": {"x": 100.0}, "location_cm": {"x": 0.0, "y": 0.0}}
    imgs = [np.zeros((2, 2, 4), dtype=np.uint8) for _ in range(3)]
    for cap in (T.STORED_CAP_PATCH, 12_345):
        monkeypatch.setattr(T, "STORED_CAP_PATCH", cap)
        block = E.block_from_images(build, imgs, ["0" * 64] * 3)
        print(cap, block["stored_cap_patch"])
        assert block["stored_cap_patch"] == cap
