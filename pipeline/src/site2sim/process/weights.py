"""weights in 0 .. 1 to 8-bit paint weights that sum to exactly 255 in every cell. pure, any rule set.

largest remainder: every weight is floored, then the cells' missing units go to the surfaces with
the biggest dropped fractions, ties to the earlier surface in the table. so a cell never sums to
254 or 256, which the engine would show as a dark or bright seam.
"""

from __future__ import annotations

import numpy as np

TOTAL = 255


def to_255(w: np.ndarray) -> np.ndarray:
    """(surfaces, ...) weights, any scale, to uint8 summing to 255 along axis 0."""
    w = np.clip(w.astype(np.float64), 0, None)
    s = w.sum(axis=0, keepdims=True)
    # a cell with no weight at all goes wholly to the first surface rather than to nothing
    first = np.zeros_like(w)
    first[0] = 1.0
    w = np.where(s > 0, w / np.where(s > 0, s, 1), first) * TOTAL
    base = np.floor(w)
    frac = w - base
    short = (TOTAL - base.sum(axis=0)).astype(np.int64)
    # rank of each surface by its fraction, biggest first, the earlier surface first on a tie
    order = np.argsort(-frac, axis=0, kind="stable")
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(w.shape[0]).reshape((-1,) + (1,) * (w.ndim - 1)), axis=0)
    out = base + (rank < short[None])
    return out.astype(np.uint8)


def to_255_blocks(w: np.ndarray, rows: int) -> np.ndarray:
    """to_255 over (surfaces, rows, cols) a block of rows at a time, so a big site stays small in memory."""
    out = np.empty(w.shape, dtype=np.uint8)
    for r in range(0, w.shape[1], rows):
        out[:, r : r + rows] = to_255(w[:, r : r + rows])
    return out


def strongest(w8: np.ndarray, ids: tuple[int, ...]) -> np.ndarray:
    """the id of the strongest surface per cell, the earlier one on a tie."""
    return np.asarray(ids, dtype=np.uint8)[np.argmax(w8, axis=0)]
