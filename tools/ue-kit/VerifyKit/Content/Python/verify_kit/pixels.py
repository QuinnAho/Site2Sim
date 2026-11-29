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


def _pure(line, bpp, colour, level):
    """pixels in a row whose every colour channel is exactly level."""
    chans = [line[c::bpp] for c in range(colour)]
    if colour == 1:
        return chans[0].count(level)
    return sum(1 for px in zip(*chans, strict=True) if all(v == level for v in px))


def stats(png):
    """width, height, the mean and spread (population std dev) of the colour values, 0..255, and the
    share of pixels that are pure white (every channel 255) and pure black (every channel 0)."""
    width, height, ctype, rows = decode(png)
    bpp, colour = BYTES_PER_PIXEL[ctype], COLOUR_CHANNELS[ctype]
    count = total = squares = white = black = 0
    for line in rows:
        for c in range(colour):
            vals = line[c::bpp]
            count += len(vals)
            total += sum(vals)
            squares += sum(map(SQUARES.__getitem__, vals))
        white += _pure(line, bpp, colour, 255)
        black += _pure(line, bpp, colour, 0)
    mean = total / count if count else 0.0
    spread = math.sqrt(max(squares / count - mean * mean, 0.0)) if count else 0.0
    px = width * height or 1
    return {"width": width, "height": height, "mean": round(mean, 3), "spread": round(spread, 3),
            "white": round(white / px, 5), "black": round(black / px, 5)}


# srgb transfer, 8-bit code to linear light 0..1
LINEAR = [c / 255 / 12.92 if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in range(256)]


def _box(width, height, box):
    """pixel bounds of a box given as fractions of the image, (left, top, right, bottom)."""
    x0, y0, x1, y1 = (round(f * n) for f, n in zip(box, (width, height, width, height), strict=True))
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError(f"box {box} is empty or outside the image")
    return x0, y0, x1, y1


def region(png, box=(0.0, 0.0, 1.0, 1.0)):
    """per colour channel in a box (fractions of the image), the mean 8-bit code and the mean in linear
    light, plus the linear luminance (rec. 709 weights). rgb images only."""
    width, height, ctype, rows = decode(png)
    if COLOUR_CHANNELS[ctype] != 3:
        raise ValueError("region wants an rgb image")
    bpp = BYTES_PER_PIXEL[ctype]
    x0, y0, x1, y1 = _box(width, height, box)
    codes, lin, n = [0, 0, 0], [0.0, 0.0, 0.0], (x1 - x0) * (y1 - y0)
    for line in rows[y0:y1]:
        part = line[x0 * bpp:x1 * bpp]
        for c in range(3):
            vals = part[c::bpp]
            codes[c] += sum(vals)
            lin[c] += sum(map(LINEAR.__getitem__, vals))
    code = [v / n for v in codes]
    linear = [v / n for v in lin]
    lum = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return {"code": [round(v, 3) for v in code], "linear": [round(v, 6) for v in linear],
            "luminance": round(lum, 6), "pixels": n}


def mean_abs_diff(png_a, png_b):
    """mean absolute difference of two same-size images over every colour value, as a share of 255."""
    wa, ha, ca, ra = decode(png_a)
    wb, hb, cb, rb = decode(png_b)
    if (wa, ha, ca) != (wb, hb, cb):
        raise ValueError(f"images differ in shape: {wa}x{ha} type {ca} and {wb}x{hb} type {cb}")
    bpp, colour = BYTES_PER_PIXEL[ca], COLOUR_CHANNELS[ca]
    total = count = 0
    for la, lb in zip(ra, rb, strict=True):
        for c in range(colour):
            va, vb = la[c::bpp], lb[c::bpp]
            total += sum(abs(x - y) for x, y in zip(va, vb, strict=True))
            count += len(va)
    return total / count / 255 if count else 0.0
