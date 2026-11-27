"""ATTRIBUTION.md is made from the layers' source blocks: one section per source, every license and credit."""

from pkg_helpers import small_request, write_raw

from site2sim.package.attribution import attribution_md, group_sources
from site2sim.process import run_process

A = {"name": "dem", "license": "public domain", "license_url": "https://a.invalid", "credit": "credit a",
     "release": "2020"}
B = {"name": "canopy", "license": "CC BY 4.0", "license_url": "https://b.invalid", "credit": "credit b",
     "release": "2021"}


def test_one_section_per_source_in_first_seen_order():
    groups = group_sources([("height", A), ("canopy", B), ("slope", A)])
    print(groups)
    assert [(s["name"], ids) for s, ids in groups] == [("dem", ["height", "slope"]), ("canopy", ["canopy"])]
    text = attribution_md([("height", A), ("canopy", B), ("slope", A)])
    print(text)
    assert text.count("\n## ") == 2
    assert "- Layers: height, slope\n" in text
    assert "- License: CC BY 4.0\n" in text and "- Credit: credit b\n" in text


def test_process_writes_it_at_the_package_root(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    site = run_process(req, root=tmp_path).site
    text = (site / "ATTRIBUTION.md").read_text(encoding="utf-8")
    print(text)
    # height and slope both come from the test dem
    assert "## test dem" in text and "- Layers: height, slope" in text and "test credit" in text
