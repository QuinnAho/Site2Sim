"""the full weight judge, with no unreal: 8 x 8 masks made by hand.

layer a is 255 on columns 0 to 3 and 0 on 4 to 7, layer b the other way round. the merged copy matches,
then gets the swap the 5.9 merge made on hocking_hills (columns 2, 3 traded with 4, 5 on rows 1 to 4), which
is 4 rows x 4 columns = 16 vertices, each wrong in both layers, so 32 layer values, worst 255.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import weights_judge as W  # noqa: E402


def masks():
    a = np.zeros((8, 8), np.uint8)
    a[:, :4] = 255
    return {"a": a, "b": (255 - a).astype(np.uint8)}


def test_match_passes():
    m = masks()
    ok, line, nums = W.judge(m, {k: v.copy() for k, v in m.items()}, 2)
    print(line)
    assert ok
    assert line == "PASS full weights: 64 vertices x 2 layers within 2 of 255 (worst 0)"
    assert nums["off_vertices"] == 0


def test_within_tolerance_passes():
    m = masks()
    got = {k: v.copy() for k, v in m.items()}
    got["a"][0, 0] = 253  # off by 2, the tolerance
    ok, line, nums = W.judge(m, got, 2)
    print(line)
    assert ok and nums["worst"] == 2


def test_swapped_columns_fail_with_count_and_worst():
    m = masks()
    got = {k: v.copy() for k, v in m.items()}
    for k in got:
        got[k][1:5, 2:4], got[k][1:5, 4:6] = m[k][1:5, 4:6], m[k][1:5, 2:4]
    ok, line, nums = W.judge(m, got, 2)
    print(line, nums)
    assert not ok
    assert nums["off_vertices"] == 16 and nums["off_values"] == 32 and nums["worst"] == 255
    # argmax takes the first worst value: layer a, row 1, column 2, which the swap made 0
    assert nums["worst_at"] == {"layer": "a", "row": 1, "col": 2, "got": 0, "want": 255}
    assert line.startswith("FAIL full weights: 16 of 64 vertices (32 layer values) off by more than 2")


def test_missing_layer_fails():
    m = masks()
    ok, line, _ = W.judge(m, {"a": m["a"]}, 2)
    print(line)
    assert not ok and "1 layers not dumped, first b" in line


def test_load_reads_the_dump(tmp_path):
    from PIL import Image

    m = masks()
    (tmp_path / "unreal").mkdir()
    layers = []
    for k, v in m.items():
        Image.fromarray(v).save(tmp_path / "unreal" / f"layer_{k}.png")
        v.tofile(tmp_path / f"w_merged_{k}.bin")
        layers.append({"name": k, "file": f"unreal/layer_{k}.png"})
    masks_read, merged = W.load(tmp_path, tmp_path, layers, 8)
    ok, line, _ = W.judge(masks_read, merged, 2)
    print(line)
    assert ok and set(merged) == {"a", "b"}
