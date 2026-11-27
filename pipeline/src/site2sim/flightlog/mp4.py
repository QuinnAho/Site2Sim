"""minimal mp4 reader: find the gpmd metadata track and the video track facts."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VideoInfo:
    width: int
    height: int
    duration_s: float
    frame_count: int
    fps: float


@dataclass
class GpmdSample:
    offset: int
    size: int
    t_s: float  # start time
    dur_s: float


def _boxes(f, start: int, end: int):
    """yield (type, payload_start, box_end) for the boxes in [start, end)."""
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        size, typ = struct.unpack(">I4s", f.read(8))
        hdr = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr:
            break
        yield typ.decode("latin-1"), pos + hdr, min(pos + size, end)
        pos += size


def _find(f, start, end, path):
    """first box along a path like ['mdia', 'minf'], returns (payload_start, end) or None."""
    for typ, s, e in _boxes(f, start, end):
        if typ == path[0]:
            return (s, e) if len(path) == 1 else _find(f, s, e, path[1:])
    return None


def _read(f, start, end):
    f.seek(start)
    return f.read(end - start)


@dataclass
class _Track:
    handler: str
    entry: str
    timescale: int
    duration: int
    width: float
    height: float
    stts: list[tuple[int, int]]
    stsz: list[int]
    stsc: list[tuple[int, int]]
    offsets: list[int]


def _parse_trak(f, s, e) -> _Track:
    tkhd = _read(f, *_find(f, s, e, ["tkhd"]))
    # width and height are the last two 16.16 fixed values
    w, h = struct.unpack(">II", tkhd[-8:])
    mdhd = _read(f, *_find(f, s, e, ["mdia", "mdhd"]))
    if mdhd[0] == 1:
        timescale, duration = struct.unpack(">IQ", mdhd[20:32])
    else:
        timescale, duration = struct.unpack(">II", mdhd[12:20])
    hdlr = _read(f, *_find(f, s, e, ["mdia", "hdlr"]))
    handler = hdlr[8:12].decode("latin-1")
    stbl = _find(f, s, e, ["mdia", "minf", "stbl"])
    stsd = _read(f, *_find(f, *stbl, ["stsd"]))
    entry = stsd[12:16].decode("latin-1")
    b = _read(f, *_find(f, *stbl, ["stts"]))
    n = struct.unpack(">I", b[4:8])[0]
    stts = [struct.unpack(">II", b[8 + 8 * i:16 + 8 * i]) for i in range(n)]
    b = _read(f, *_find(f, *stbl, ["stsz"]))
    fixed, count = struct.unpack(">II", b[4:12])
    stsz = [fixed] * count if fixed else list(struct.unpack(f">{count}I", b[12:12 + 4 * count]))
    b = _read(f, *_find(f, *stbl, ["stsc"]))
    n = struct.unpack(">I", b[4:8])[0]
    stsc = [struct.unpack(">II", b[8 + 12 * i:16 + 12 * i]) for i in range(n)]  # first_chunk, per_chunk
    co = _find(f, *stbl, ["stco"])
    if co:
        b = _read(f, *co)
        n = struct.unpack(">I", b[4:8])[0]
        offsets = list(struct.unpack(f">{n}I", b[8:8 + 4 * n]))
    else:
        b = _read(f, *_find(f, *stbl, ["co64"]))
        n = struct.unpack(">I", b[4:8])[0]
        offsets = list(struct.unpack(f">{n}Q", b[8:8 + 8 * n]))
    return _Track(handler, entry, timescale, duration, w / 65536, h / 65536, stts, stsz, stsc, offsets)


def _tracks(path: Path) -> list[_Track]:
    with open(path, "rb") as f:
        end = path.stat().st_size
        moov = _find(f, 0, end, ["moov"])
        if moov is None:
            raise ValueError("no moov box")
        return [_parse_trak(f, s, e) for typ, s, e in _boxes(f, *moov) if typ == "trak"]


def _sample_times(t: _Track) -> list[tuple[float, float]]:
    out, tick = [], 0
    for count, delta in t.stts:
        for _ in range(count):
            out.append((tick / t.timescale, delta / t.timescale))
            tick += delta
    return out


def _sample_offsets(t: _Track) -> list[int]:
    # walk chunks, using stsc runs to know how many samples sit in each
    out, idx = [], 0
    for ci, chunk_off in enumerate(t.offsets, start=1):
        per = [p for first, p in t.stsc if first <= ci][-1]
        off = chunk_off
        for _ in range(per):
            if idx >= len(t.stsz):
                break
            out.append(off)
            off += t.stsz[idx]
            idx += 1
    return out


def gpmd_samples(path: Path) -> list[GpmdSample]:
    tr = next((t for t in _tracks(path) if t.entry == "gpmd"), None)
    if tr is None:
        raise ValueError("no gpmd track in this file")
    times = _sample_times(tr)
    offs = _sample_offsets(tr)
    return [GpmdSample(o, sz, t0, d) for o, sz, (t0, d) in zip(offs, tr.stsz, times, strict=True)]


def read_sample(path: Path, s: GpmdSample) -> bytes:
    with open(path, "rb") as f:
        f.seek(s.offset)
        return f.read(s.size)


def video_info(path: Path) -> VideoInfo:
    tr = next((t for t in _tracks(path) if t.handler == "vide"), None)
    if tr is None:
        raise ValueError("no video track in this file")
    n = len(tr.stsz)
    dur = tr.duration / tr.timescale
    return VideoInfo(int(round(tr.width)), int(round(tr.height)), dur, n, n / dur if dur else 0.0)
