"""gpmf payload parser: bytes in, nested data out, no file access.

format: key (4 chars), type char, struct size, big-endian repeat, data padded to 4 bytes.
type 0 is a nested container. see the format section of the gpmf-parser readme.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field

# type char -> (struct code, byte size)
_TYPES = {
    "b": ("b", 1), "B": ("B", 1), "s": ("h", 2), "S": ("H", 2),
    "l": ("i", 4), "L": ("I", 4), "j": ("q", 8), "J": ("Q", 8),
    "f": ("f", 4), "d": ("d", 8), "F": ("4s", 4), "G": ("16s", 16),
    "q": ("i", 4), "Q": ("q", 8), "c": ("c", 1), "U": ("16s", 16),
}


@dataclass
class Klv:
    key: str
    type: str  # "" for nested
    size: int
    repeat: int
    raw: bytes = b""
    children: list[Klv] = field(default_factory=list)


@dataclass
class Stream:
    device: str
    name: str
    scal: list[float]
    units: str
    type_str: str
    samples: list[tuple]  # scaled values, one tuple per sample
    tsmp: int | None = None


def parse_klv(buf: bytes) -> list[Klv]:
    """split a buffer into klv items, recursing into nested ones."""
    out: list[Klv] = []
    pos = 0
    while pos + 8 <= len(buf):
        key = buf[pos:pos + 4]
        tchar, size, repeat = struct.unpack(">cBH", buf[pos + 4:pos + 8])
        n = size * repeat
        data = buf[pos + 8:pos + 8 + n]
        if len(data) < n:
            break  # truncated tail
        pos += 8 + ((n + 3) & ~3)
        try:
            ks = key.decode("ascii")
        except UnicodeDecodeError:
            break
        if tchar == b"\x00":
            out.append(Klv(ks, "", size, repeat, children=parse_klv(data)))
        else:
            out.append(Klv(ks, tchar.decode("latin-1"), size, repeat, raw=data))
    return out


def _expand_type(type_str: str) -> list[str]:
    # "c[16]" style repeats are not used by the karma streams, but keep them cheap
    chars: list[str] = []
    for ch, cnt in re.findall(r"(.)(?:\[(\d+)\])?", type_str):
        chars.extend([ch] * int(cnt or 1))
    return chars


def decode(klv: Klv, type_str: str = "") -> list[tuple]:
    """decode a leaf klv into one tuple per sample (unscaled)."""
    if klv.type == "c" and klv.size == 1:  # one char per row, keep spaces
        return [(klv.raw[i:i + 1].decode("latin-1"),) for i in range(klv.repeat)]
    if klv.type == "c":
        return [(klv.raw[i * klv.size:(i + 1) * klv.size].rstrip(b"\x00 ").decode("latin-1"),)
                for i in range(klv.repeat)]
    if klv.type == "?":
        fmt = _expand_type(type_str)
    else:
        code, width = _TYPES[klv.type]
        fmt = [klv.type] * (klv.size // width)
    codes = ">" + "".join(_TYPES[c][0] for c in fmt)
    if struct.calcsize(codes) != klv.size:
        raise ValueError(f"{klv.key}: type {type_str or klv.type} does not fit size {klv.size}")
    rows = []
    for i in range(klv.repeat):
        row = struct.unpack(codes, klv.raw[i * klv.size:(i + 1) * klv.size])
        rows.append(tuple(v.decode("latin-1") if isinstance(v, bytes) else v for v in row))
    return rows


def _text(klv: Klv) -> str:
    rows = decode(klv)
    if klv.size == 1:  # one char per row, join them
        return "".join(r[0] for r in rows).rstrip("\x00 ")
    return rows[0][0] if rows else ""


def parse_streams(payload: bytes) -> list[Stream]:
    """one payload -> every stream of every device, values scaled by SCAL."""
    streams: list[Stream] = []
    for devc in parse_klv(payload):
        if devc.key != "DEVC":
            continue
        device = ""
        for item in devc.children:
            if item.key == "DVNM":
                device = _text(item)
            elif item.key == "STRM":
                s = _parse_stream(device, item)
                if s:
                    streams.append(s)
    return streams


def _parse_stream(device: str, strm: Klv) -> Stream | None:
    name = units = type_str = ""
    scal: list[float] = []
    tsmp = None
    samples: list[tuple] | None = None
    for item in strm.children:
        if item.key == "STNM":
            name = _text(item)
        elif item.key == "SCAL":
            scal = [float(r[0]) for r in decode(item)]
        elif item.key in ("SIUN", "UNIT"):
            units = ",".join(r[0] for r in decode(item))
        elif item.key == "TYPE":
            type_str = _text(item)
        elif item.key == "TSMP":
            tsmp = int(decode(item)[0][0])
        elif item.key in ("STMP", "TICK", "TMPC", "EMPT", "TIMO", "DVID", "RMRK", "ORIN", "ORIO", "MTRX"):
            continue
        elif item.type and samples is None:
            samples = decode(item, type_str)
    if samples is None:
        return None
    if scal and item_numeric(samples):
        samples = [tuple(v / scal[min(i, len(scal) - 1)] if isinstance(v, int | float) else v
                         for i, v in enumerate(row)) for row in samples]
    return Stream(device, name, scal, units, type_str, samples, tsmp)


def item_numeric(samples: list[tuple]) -> bool:
    return bool(samples) and any(isinstance(v, int | float) for v in samples[0])
