"""three measures on a base colour texture, numpy only: mean albedo, colour distance, tiling.

delta_e is CIEDE2000 after Sharma, Wu and Dalal (2005), and the tests hold it to their published pairs.
"""
import numpy as np

D65 = np.array([0.95047, 1.0, 1.08883])
RGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                    [0.2126729, 0.7151522, 0.0721750],
                    [0.0193339, 0.1191920, 0.9503041]])


def srgb_to_linear(c):
    """sRGB 0..1 to linear light."""
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _unit(image):
    a = np.asarray(image)
    a = a.astype(np.float64) / 255.0 if a.dtype == np.uint8 else a.astype(np.float64)
    if a.ndim == 2:
        a = np.stack([a] * 3, axis=-1)
    return a[..., :3]


def mean_linear_rgb(image):
    """mean colour of an image in linear light (the sRGB curve undone before the mean)."""
    return srgb_to_linear(_unit(image)).reshape(-1, 3).mean(axis=0)


def mean_albedo(image):
    """mean linear base colour over all pixels and channels, 0 to 1."""
    return float(mean_linear_rgb(image).mean())


def mean_lab(image):
    """the mean colour of an image as CIELAB (the mean is taken in linear light first)."""
    return linear_rgb_to_lab(mean_linear_rgb(image))


def linear_rgb_to_lab(rgb):
    xyz = (RGB2XYZ @ np.asarray(rgb, dtype=np.float64)) / D65
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def delta_e(lab1, lab2):
    """CIEDE2000 between two Lab colours (kL = kC = kH = 1)."""
    L1, a1, b1 = (float(x) for x in lab1)
    L2, a2, b2 = (float(x) for x in lab2)
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm7 = ((C1 + C2) / 2) ** 7
    G = 0.5 * (1 - np.sqrt(Cm7 / (Cm7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360 if C1p else 0.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360 if C2p else 0.0
    dL, dC = L2 - L1, C2p - C1p
    if C1p * C2p == 0:
        dh = 0.0
    else:
        dh = h2p - h1p
        dh -= 360 * np.sign(dh) if abs(dh) > 180 else 0
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbar, Cbar = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbar = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbar = (h1p + h2p) / 2
    else:
        hbar = (h1p + h2p + (360 if h1p + h2p < 360 else -360)) / 2
    T = (1 - 0.17 * np.cos(np.radians(hbar - 30)) + 0.24 * np.cos(np.radians(2 * hbar))
         + 0.32 * np.cos(np.radians(3 * hbar + 6)) - 0.20 * np.cos(np.radians(4 * hbar - 63)))
    dtheta = 30 * np.exp(-(((hbar - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cbar ** 7 / (Cbar ** 7 + 25.0 ** 7))
    Sl = 1 + 0.015 * (Lbar - 50) ** 2 / np.sqrt(20 + (Lbar - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbar, 1 + 0.015 * Cbar * T
    Rt = -np.sin(np.radians(2 * dtheta)) * Rc
    return float(np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2 + Rt * (dC / Sc) * (dH / Sh)))


def tiling_score(image, window_frac):
    """how visibly a tile repeats: the highest normalised autocorrelation peak outside a small window.

    luminance, mean removed, circular autocorrelation by FFT. the circular form is the autocorrelation of
    the tile repeated without end, so a 2 x 2 copy is implicit and the full-tile lag wraps to zero lag.
    the window is window_frac of the size on each axis around zero lag. 0 for no structure, 1 for an
    exact repeat inside the tile. a flat image has no structure and scores 0.
    """
    a = np.asarray(image, dtype=np.float64)
    if a.ndim == 3:
        a = srgb_to_linear(_unit(a)) @ np.array([0.2126729, 0.7151522, 0.0721750])
    a = a - a.mean()
    var = float((a * a).sum())
    if var <= 1e-12:
        return 0.0
    f = np.fft.fft2(a)
    ac = np.fft.ifft2(f * np.conj(f)).real / var
    h, w = ac.shape
    wy, wx = int(window_frac * h), int(window_frac * w)
    mask = np.ones_like(ac, dtype=bool)
    mask[np.ix_(np.arange(-wy, wy + 1) % h, np.arange(-wx, wx + 1) % w)] = False
    return float(ac[mask].max())
