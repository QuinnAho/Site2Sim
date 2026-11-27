"""png pixel stats with the standard library, enough to tell a blank frame from a real one.

no unreal import, so the kit's offline tests run it. 8-bit, non-interlaced png only,
which is what the scene capture toolset writes.
"""
import math
import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"
BYTES_PER_PIXEL = {0: 1, 2: 3, 4: 2, 6: 4}  # grey, rgb, grey+alpha, rgba
COLOUR_CHANNELS = {0: 1, 2: 3, 4: 1, 6: 3}  # alpha is left out of the stats
SQUARES = [i * i for i in range(256)]


def _chunks(png):
    pos = 8
    while pos + 8 <= len(png):
        n, kind = struct.unpack(">I4s", png[pos:pos + 8])
        yield kind, png[pos + 8:pos + 8 + n]
        pos += 12 + n


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _unfilter(kind, line, prev, bpp):
    n = len(line)
    if kind == 1:
        for i in range(bpp, n):
            line[i] = (line[i] + line[i - bpp]) & 255
    elif kind == 2:
        for i in range(n):
            line[i] = (line[i] + prev[i]) & 255
    elif kind == 3:
        for i in range(n):
            left = line[i - bpp] if i >= bpp else 0
            line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
    elif kind == 4:
        for i in range(n):
            left, upleft = (line[i - bpp], prev[i - bpp]) if i >= bpp else (0, 0)
            line[i] = (line[i] + _paeth(left, prev[i], upleft)) & 255
    elif kind != 0:
        raise ValueError(f"png filter type {kind} is not valid")


def decode(png):
    """(width, height, colour type, rows) where each row is a bytearray of raw pixels."""
    if not png.startswith(SIGNATURE):
        raise ValueError("not a png")
    header, idat = None, []
    for kind, data in _chunks(png):
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", data)
        elif kind == b"IDAT":
            idat.append(data)
        elif kind == b"IEND":
            break
    if header is None:
        raise ValueError("png has no header")
    width, height, depth, ctype, _, _, interlace = header
    if depth != 8 or ctype not in BYTES_PER_PIXEL or interlace:
        raise ValueError(f"png depth {depth}, colour type {ctype}, interlace {interlace} is not read here")
    raw = zlib.decompress(b"".join(idat))
    bpp = BYTES_PER_PIXEL[ctype]
    stride = width * bpp
    if len(raw) != height * (stride + 1):
        raise ValueError(f"png data is {len(raw)} bytes, want {height * (stride + 1)}")
    rows, prev = [], bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        line = bytearray(raw[start + 1:start + 1 + stride])
        _unfilter(raw[start], line, prev, bpp)
        rows.append(line)
        prev = line
    return width, height, ctype, rows


def stats(png):
    """width, height, and the mean and spread (population std dev) of the colour values, 0..255."""
    width, height, ctype, rows = decode(png)
    bpp, colour = BYTES_PER_PIXEL[ctype], COLOUR_CHANNELS[ctype]
    count = total = squares = 0
    for line in rows:
        for c in range(colour):
            vals = line[c::bpp]
            count += len(vals)
            total += sum(vals)
            squares += sum(map(SQUARES.__getitem__, vals))
    mean = total / count if count else 0.0
    spread = math.sqrt(max(squares / count - mean * mean, 0.0)) if count else 0.0
    return {"width": width, "height": height, "mean": round(mean, 3), "spread": round(spread, 3)}
