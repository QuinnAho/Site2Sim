"""fetch contract: the registry, hashes, the record check and the all-or-nothing output folder."""

import hashlib
import io
import json
import urllib.error

import numpy as np
import pytest

from site2sim.fetch import (
    FetchError,
    FileEntry,
    Record,
    Source,
    array_sha256,
    atomic_dir,
    check_source,
    file_sha256,
    get_module,
    write_record,
)
from site2sim.fetch.download import get_bytes
from site2sim.fetch.tuning import USER_AGENT


def a_source(**over) -> Source:
    d = dict(
        name="test source", address=["https://example.invalid/a.tif"], release="2020-01-01",
        license="public domain", license_url="https://example.invalid/terms", credit="test credit",
        accuracy="none stated",
    )
    d.update(over)
    return Source(**d)


def test_registry_finds_the_elevation_module():
    mod = get_module("elevation", "usgs_3dep")
    print(mod.NAME, mod.VERSION)
    assert (mod.NAME, mod.VERSION, mod.SLOT) == ("usgs_3dep", 1, "elevation")
    assert callable(mod.fetch)
    with pytest.raises(FetchError, match="unknown slot"):
        get_module("weather", "usgs_3dep")
    with pytest.raises(FetchError, match="unknown module"):
        get_module("elevation", "srtm")


def test_file_sha256_known_value(tmp_path):
    # worked by hand: sha256("abc") is the fips 180-2 test vector ba7816bf...15ad
    p = tmp_path / "abc.bin"
    p.write_bytes(b"abc")
    h = file_sha256(p)
    print(h)
    assert h == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_array_hash_is_values_not_bytes():
    # worked by hand: the hash is sha256 of "<f4|2x2|" then the four little endian floats,
    # so a big endian copy of the same values matches and a reshape does not
    a = np.array([[1, 2], [3, 4]], dtype="<f4")
    expect = hashlib.sha256(b"<f4|2x2|" + a.tobytes()).hexdigest()
    print(array_sha256(a), expect)
    assert array_sha256(a) == expect
    assert array_sha256(a.astype(">f4")) == expect
    assert array_sha256(a.reshape(1, 4)) != expect


def test_record_has_every_contract_field(tmp_path):
    rec = Record(
        slot="elevation", module="usgs_3dep", module_version=1, site_sha256="r" * 64, site_id="s",
        files=[FileEntry("elevation.tif", "f" * 64, 10, "d" * 64)], source=a_source(),
        native={"crs": "EPSG:26917"}, vertical_datum="NAVD88",
    )
    d = json.loads(write_record(rec, tmp_path).read_text(encoding="utf-8"))
    print(sorted(d), sorted(d["source"]), sorted(d["files"][0]))
    assert set(d) == {
        "slot", "module", "module_version", "site_sha256", "site_id", "files", "source", "native",
        "vertical_datum", "schema", "extra",
    }
    assert set(d["source"]) == {"name", "address", "release", "license", "license_url", "credit", "accuracy"}
    assert set(d["files"][0]) == {"name", "sha256", "bytes", "data_sha256"}


@pytest.mark.parametrize("field", ["license", "license_url", "credit"])
def test_unread_terms_fail(field):
    with pytest.raises(FetchError, match="terms not recorded") as e:
        check_source(a_source(**{field: " "}))
    print(e.value)


def test_atomic_dir_failure_leaves_nothing(tmp_path):
    # the target's parents did not exist before, so they go too
    target = tmp_path / "sites" / "x" / "raw" / "elevation"
    with pytest.raises(FetchError), atomic_dir(target) as tmp:
        (tmp / "half.tif").write_bytes(b"part")
        raise FetchError("boom")
    left = list(tmp_path.rglob("*"))
    print("left behind:", left)
    assert left == []


def test_atomic_dir_replaces_on_success_and_keeps_old_on_failure(tmp_path):
    target = tmp_path / "raw" / "elevation"
    with atomic_dir(target) as tmp:
        (tmp / "a.txt").write_text("one")
    with atomic_dir(target) as tmp:
        (tmp / "a.txt").write_text("two")
    with pytest.raises(FetchError), atomic_dir(target) as tmp:
        (tmp / "a.txt").write_text("three")
        raise FetchError("boom")
    names = sorted(p.name for p in (tmp_path / "raw").iterdir())
    print(names, (target / "a.txt").read_text())
    assert names == ["elevation"]
    assert (target / "a.txt").read_text() == "two"


class FakeOpener:
    """answers with the given outcomes in turn: an exception to raise or bytes to return."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.requests = []

    def __call__(self, req, timeout):
        self.requests.append((req, timeout))
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return io.BytesIO(out)


def http_error(code):
    return urllib.error.HTTPError("https://example.invalid", code, "x", {}, None)


def test_download_retries_then_succeeds():
    # worked by hand: backoff 2 s doubles, so the waits before tries 2 and 3 are 2 s and 4 s
    waits = []
    op = FakeOpener(http_error(503), urllib.error.URLError("reset"), b"done")
    body = get_bytes("https://example.invalid/x", opener=op, sleep=waits.append)
    ua = op.requests[0][0].get_header("User-agent")
    print(body, waits, ua, op.requests[0][1])
    assert body == b"done"
    assert waits == [2.0, 4.0]
    assert ua == USER_AGENT == "geodata-fetch/0.1"
    assert op.requests[0][1] == 60.0


def test_download_gives_up_after_three_tries_and_not_on_404():
    op = FakeOpener(http_error(500), http_error(502), http_error(503))
    with pytest.raises(FetchError, match="after 3 tries"):
        get_bytes("https://example.invalid/x", opener=op, sleep=lambda s: None)
    op = FakeOpener(http_error(404), b"never")
    with pytest.raises(FetchError, match="404"):
        get_bytes("https://example.invalid/x", opener=op, sleep=lambda s: None)
    print("404 tries:", len(op.requests))
    assert len(op.requests) == 1
