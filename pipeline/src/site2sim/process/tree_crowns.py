"""tree finder 2: one tree per crown of the canopy map, by a marker watershed. pure.

the recipe is docs/03 research, crown delineation from canopy height, section 5, and the lane note tc:

1. the canopy is smoothed, and tops are found as in tree_tops (a window that grows with height).
2. a watershed floods the inverted smoothed canopy from the tops, inside the canopy cells.
3. touching segments whose shared saddle is high against the lower top merge, unless the merge is too wide.
4. a segment too wide for its height is split: tops again with a smaller window inside it, flooded again.
5. each crown is capped: a radius share of its height, and no cell under a share of its top.
6. canopy left with no tree gets a tree at its highest cell, flooded and capped, for a few rounds.

each tree is its top cell, its height the canopy there and its crown radius sqrt(area / pi) of its segment.
scikit-image's watershed is used: scipy's watershed_ift prices a step by the difference of two neighbours,
so on a canopy it cuts on the steepest slope, not in the valley (research section 2, and the lane's own
reuse check).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, replace

import numpy as np
from scipy import ndimage, spatial
from skimage.segmentation import watershed

from site2sim.process import crown_tuning as C
from site2sim.process import tree_tops as tops
from site2sim.process import tree_tuning as T

NAME = "canopy_crowns"
VERSION = 1
METHOD = (
    "one tree per crown: tops as local maxima of the gaussian-smoothed canopy in a window that grows with "
    "height, a marker watershed of the inverted canopy inside the canopy cells, segments merged at high "
    "saddles, too wide ones split, each crown capped by a share of its height, and canopy left over given "
    "a tree at its highest cell. height is the canopy at the top, crown radius sqrt(area / pi)"
)


def enabled(on: bool | None) -> bool:
    return C.CROWNS_ON if on is None else bool(on)


@dataclass
class Crowns:
    tops: np.ndarray  # flat index of each tree's top cell, raster order
    labels: np.ndarray  # int32 grid: 0 no tree, i + 1 the crown of tree i
    radius: np.ndarray  # metres, sqrt(area / pi), never past the cap
    gap: np.ndarray  # True for a tree put in leftover canopy (step 6), False for a top the canopy shows
    counts: dict = field(default_factory=dict)  # what each step did, for the manifest and the lane's measure


def smooth(canopy: np.ndarray, pitch_m: float) -> np.ndarray:
    """the canopy with cells under the tree floor set to 0, then smoothed."""
    c = np.where(canopy >= T.MIN_TREE_M, canopy, 0).astype(np.float32)
    return ndimage.gaussian_filter(c, C.SMOOTH_SIGMA_M / pitch_m, mode="nearest")


def maxima(s: np.ndarray, ok: np.ndarray, pitch_m: float, share: float) -> np.ndarray:
    """flat indices of the cells that are the highest of s in a window of radius share x tree_tops' window,
    inside ok, one per flat."""
    m = np.clip(share * T.WINDOW_PER_HEIGHT * s, T.WINDOW_MIN_M, T.WINDOW_MAX_M)
    return peaks(s, ok, np.maximum(1, np.rint(m / pitch_m)).astype(np.int64))


def gap_maxima(score: np.ndarray, s: np.ndarray, ok: np.ndarray, pitch_m: float) -> np.ndarray:
    """flat indices of the cells that are the highest score in a window of the crown cap of their smoothed
    height, times GAP_WINDOW_SHARE, inside ok, one per flat."""
    m = np.maximum(C.GAP_WINDOW_SHARE * cap_radius(np.maximum(s, 0)), T.WINDOW_MIN_M)
    return peaks(score, ok, np.maximum(1, np.rint(m / pitch_m)).astype(np.int64))


def peaks(v: np.ndarray, ok: np.ndarray, win: np.ndarray) -> np.ndarray:
    cand = np.zeros(v.shape, bool)
    for r in np.unique(win[ok]):
        cand |= (win == r) & (v == ndimage.maximum_filter(v, footprint=tops.disk(int(r)), mode="nearest"))
    return tops.collapse_flats(cand & ok)


def spaced(new: np.ndarray, old: np.ndarray, h: np.ndarray, shape: tuple, pitch_m: float) -> np.ndarray:
    """the new tops kept: none within the spacing of an old top, and of a close new pair the lower goes."""
    if not len(new):
        return new
    rc_new = np.column_stack(np.divmod(new, shape[1])).astype(np.float64)
    spacing = T.MIN_SPACING_M / pitch_m
    if len(old):
        rc_old = np.column_stack(np.divmod(old, shape[1])).astype(np.float64)
        d, _ = spatial.cKDTree(rc_old).query(rc_new)
        new, rc_new = new[d >= spacing], rc_new[d >= spacing]
    keep = tops.thin(rc_new, h.ravel()[new].astype(np.float64), spacing)
    return new[keep]


def flood(s: np.ndarray, top_idx: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """int32 labels: cell -> 1 + the index of the top whose basin it falls in, 0 outside mask."""
    markers = np.zeros(s.shape, np.int32)
    markers.ravel()[top_idx] = np.arange(1, len(top_idx) + 1, dtype=np.int32)
    return watershed(-s, markers, connectivity=C.CONNECTIVITY, mask=mask).astype(np.int32)


def saddles(labels: np.ndarray, s: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """every pair of touching labels (a < b, both > 0) and the highest cell pair on their shared edge, as
    the lower of the two cells' smoothed heights."""
    pairs, vals = [], []
    for sl_a, sl_b in (((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
                       ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))):
        la, lb = labels[sl_a], labels[sl_b]
        edge = (la != lb) & (la > 0) & (lb > 0)
        a, b = la[edge], lb[edge]
        pairs.append(np.column_stack([np.minimum(a, b), np.maximum(a, b)]))
        vals.append(np.minimum(s[sl_a][edge], s[sl_b][edge]))
    p, v = np.vstack(pairs).astype(np.int64), np.concatenate(vals)
    if not len(p):
        return np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0, np.float32)
    key = p[:, 0] * (int(labels.max()) + 1) + p[:, 1]
    uk, inv = np.unique(key, return_inverse=True)
    best = np.full(len(uk), -np.inf, np.float64)
    np.maximum.at(best, inv, v)
    n = int(labels.max()) + 1
    return uk // n, uk % n, best


def merge(labels: np.ndarray, s: np.ndarray, top_idx: np.ndarray, canopy: np.ndarray, pitch_m: float,
          share: float) -> tuple[np.ndarray, np.ndarray, int]:
    """research step 3: merge touching segments whose saddle is over share of the lower top, highest
    saddle share first, never into a segment too wide for its tree. returns the labels renumbered to the
    kept tops (raster order), the kept tops and the number merged away."""
    n = len(top_idx)
    if n < 2:
        return labels, top_idx, 0
    a, b, sad = saddles(labels, s)
    top_s = s.ravel()[top_idx].astype(np.float64)
    top_h = canopy.ravel()[top_idx].astype(np.float64)
    low = np.minimum(top_s[a - 1], top_s[b - 1])
    ratio = sad / np.maximum(low, 1e-9)
    go = ratio > share
    order = np.argsort(-ratio[go], kind="stable")
    a, b = a[go][order], b[go][order]
    parent = np.arange(n + 1)
    area = np.bincount(labels.ravel(), minlength=n + 1).astype(np.float64)
    head = np.arange(n + 1)  # the root's top: the highest top of the group

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    merged = 0
    cell_m2 = pitch_m * pitch_m
    for i, j in zip(a.tolist(), b.tolist(), strict=True):
        ri, rj = root(i), root(j)
        if ri == rj:
            continue
        hi = head[ri] if top_s[head[ri] - 1] >= top_s[head[rj] - 1] else head[rj]
        width = 2 * np.sqrt((area[ri] + area[rj]) * cell_m2 / np.pi)
        if width > C.SPLIT_WIDTH_PER_HEIGHT * top_h[hi - 1]:
            continue
        parent[rj] = ri
        area[ri] += area[rj]
        head[ri] = hi
        merged += 1
    roots = np.array([root(i) for i in range(n + 1)])
    keep_heads = np.unique(head[roots[1:]])
    new_id = np.zeros(n + 1, np.int32)
    kept = top_idx[keep_heads - 1]
    order = np.argsort(kept, kind="stable")
    rank = np.empty(len(kept), np.int32)
    rank[order] = np.arange(1, len(kept) + 1, dtype=np.int32)
    head_rank = dict(zip(keep_heads.tolist(), rank.tolist(), strict=True))
    for i in range(1, n + 1):
        new_id[i] = head_rank[int(head[roots[i]])]
    return new_id[labels], np.sort(kept), merged


def split_wide(labels: np.ndarray, s: np.ndarray, top_idx: np.ndarray, canopy: np.ndarray,
               pitch_m: float) -> tuple[np.ndarray, np.ndarray, dict]:
    """lane note step 2: a segment too wide for its height looks for tops again with a smaller window and is
    flooded again inside itself, then its pieces merge at the split share."""
    n = len(top_idx)
    area = np.bincount(labels.ravel(), minlength=n + 1)[1:] * pitch_m * pitch_m
    h = canopy.ravel()[top_idx].astype(np.float64)
    wide = np.flatnonzero(2 * np.sqrt(area / np.pi) > C.SPLIT_WIDTH_PER_HEIGHT * h) + 1
    counts = {"wide": int(len(wide)), "split": 0, "new_tops": 0}
    if not len(wide):
        return labels, top_idx, counts
    in_wide = np.isin(labels, wide)
    cand = maxima(s, in_wide, pitch_m, C.SPLIT_WINDOW_SHARE)
    cand = spaced(cand, top_idx, s, s.shape, pitch_m)
    boxes = ndimage.find_objects(labels)
    out = labels.copy()
    all_tops = set(top_idx.tolist())
    cand_lab = labels.ravel()[cand]
    cols = labels.shape[1]
    next_id = int(labels.max()) + 1  # pieces get fresh ids past every label, renumbered below
    for w in wide.tolist():
        extra = cand[cand_lab == w]
        if not len(extra):
            continue
        sl = boxes[w - 1]
        sub_mask = labels[sl] == w
        r0, c0, sub_cols = sl[0].start, sl[1].start, sl[1].stop - sl[1].start
        here = np.sort(np.concatenate([[top_idx[w - 1]], extra]))
        hr, hc = np.divmod(here, cols)
        here_local = (hr - r0) * sub_cols + (hc - c0)
        sub_lab = flood(s[sl], here_local, sub_mask)
        sub_lab, kept_local, _ = merge(sub_lab, s[sl], here_local, canopy[sl], pitch_m, C.SPLIT_MERGE_SHARE)
        if len(kept_local) < 2:
            continue
        lr, lc = np.divmod(kept_local, sub_cols)
        counts["split"] += 1
        counts["new_tops"] += len(kept_local) - 1
        all_tops.discard(int(top_idx[w - 1]))
        all_tops.update(((lr + r0) * cols + (lc + c0)).tolist())
        out[sl] = np.where(sub_mask, sub_lab + next_id - 1, out[sl])
        next_id += len(kept_local)
    if not counts["split"]:
        return labels, top_idx, counts
    new_tops = np.sort(np.fromiter(all_tops, np.int64))
    return relabel(out, new_tops), new_tops, counts


def relabel(lab: np.ndarray, tops_idx: np.ndarray) -> np.ndarray:
    """labels renumbered so the segment holding top i is i + 1, whatever ids it had."""
    ids = lab.ravel()[tops_idx]
    lut_keys, lut_vals = ids, np.arange(1, len(tops_idx) + 1, dtype=np.int64)
    order = np.argsort(lut_keys)
    flat = lab.ravel().astype(np.int64)
    pos = np.searchsorted(lut_keys[order], flat)
    pos = np.clip(pos, 0, len(order) - 1)
    hit = lut_keys[order][pos] == flat
    return np.where(hit & (flat > 0), lut_vals[order][pos], 0).reshape(lab.shape).astype(np.int32)


def cap_radius(h: np.ndarray) -> np.ndarray:
    """the largest crown radius a tree of height h may have, metres."""
    return np.minimum(C.CAP_RADIUS_PER_HEIGHT * h, T.CROWN_MAX_M)


def cap(labels: np.ndarray, s: np.ndarray, top_idx: np.ndarray, canopy: np.ndarray,
        pitch_m: float) -> tuple[np.ndarray, np.ndarray]:
    """research step 5: cells past the radius cap from their top, or under the low share of their tree's
    height, leave their crown. returns the labels and the mask of the cells cut for being low."""
    if not len(top_idx):
        return labels, np.zeros(labels.shape, bool)
    lab = labels.ravel()
    cells = np.flatnonzero(lab)
    owner = lab[cells] - 1
    r, c = np.divmod(cells, labels.shape[1])
    tr, tc = np.divmod(top_idx[owner], labels.shape[1])
    dist = np.hypot(r - tr, c - tc) * pitch_m
    h = canopy.ravel()[top_idx].astype(np.float64)
    # the low share reads the canopy itself: smoothing pulls a crown's edge down where it meets bare ground
    low = canopy.ravel()[cells] < C.CAP_LOW_SHARE * h[owner]
    cut = (dist > cap_radius(h)[owner] + C.RADIUS_TOL_M) | low
    out = lab.copy()
    out[cells[cut]] = 0
    # a cut can leave a piece of a crown that no longer touches its top: it goes too
    out = out.reshape(labels.shape)
    lost = attached(out, top_idx)
    low_mask = np.zeros(labels.size, bool)
    low_mask[cells[low]] = True
    return np.where(lost, 0, out), low_mask.reshape(labels.shape)


def attached(labels: np.ndarray, top_idx: np.ndarray) -> np.ndarray:
    """the cells of a crown that do not connect to their own top inside their own crown."""
    pieces, _ = ndimage.label(labels > 0, structure=_conn())
    # a piece can hold two crowns that touch: split pieces by label too
    key = pieces.astype(np.int64) * (int(labels.max()) + 1) + labels
    good = np.zeros(0, np.int64) if not len(top_idx) else np.unique(key.ravel()[top_idx])
    return (labels > 0) & ~np.isin(key, good)


def _conn() -> np.ndarray:
    return ndimage.generate_binary_structure(2, C.CONNECTIVITY)


def gap_tops(labels: np.ndarray, s: np.ndarray, mask: np.ndarray, blocked: np.ndarray, top_idx: np.ndarray,
             pitch_m: float) -> np.ndarray:
    """lane note step 2: new tops in the canopy left with no tree. the leftover is often one web between the
    capped crowns, not a patch per gap, so a top is every cell that is the highest leftover cell in its
    window (off ribbons, water and buildings, and cells a sliver was dropped from: blocked holds them all), in
    a patch big enough, keeping the spacing."""
    left = mask & (labels == 0)
    patches, n = ndimage.label(left, structure=_conn())
    if not n:
        return np.zeros(0, np.int64)
    area = np.bincount(patches.ravel(), minlength=n + 1) * pitch_m * pitch_m
    free = left & ~blocked & (area[patches] >= C.GAP_MIN_AREA_M2)
    cand = gap_maxima(np.where(free, s, -np.inf).astype(np.float32), s, free, pitch_m)
    return np.sort(spaced(cand, top_idx, s, s.shape, pitch_m))


_MEMO: dict = {}


def delineate(canopy: np.ndarray, blocked: np.ndarray, pitch_m: float) -> Crowns:
    """the crowns, remembered for the last inputs: the validator rebuilds the table several times from one
    package, and a site takes most of a minute. the key holds the inputs' bytes and every crown number."""
    h = hashlib.sha256()
    for a in (np.ascontiguousarray(canopy, np.float32), np.ascontiguousarray(blocked, bool)):
        h.update(str(a.shape).encode())
        h.update(a.tobytes())
    key = (h.hexdigest(), float(pitch_m), repr(sorted((k, v) for k, v in vars(C).items() if k.isupper())),
           repr(sorted((k, v) for k, v in vars(T).items() if k.isupper() and isinstance(v, float))))
    if key not in _MEMO:
        _MEMO.clear()
        _MEMO[key] = _delineate(canopy, blocked, pitch_m)
    c = _MEMO[key]
    return replace(c, tops=c.tops.copy(), labels=c.labels.copy(), radius=c.radius.copy(), gap=c.gap.copy(),
                   counts=dict(c.counts))


def _delineate(canopy: np.ndarray, blocked: np.ndarray, pitch_m: float) -> Crowns:
    """the crowns of a canopy height grid in metres. blocked keeps the leftover-patch trees off ribbons,
    water and buildings. a top the canopy map shows is kept wherever it stands, as tree_tops keeps it."""
    mask = canopy >= T.MIN_TREE_M
    s = smooth(canopy, pitch_m)
    t = spaced(maxima(s, mask, pitch_m, 1.0), np.zeros(0, np.int64), s, s.shape, pitch_m)
    counts = {"tops": int(len(t))}
    lab = flood(s, t, mask)
    lab, t, counts["merged"] = merge(lab, s, t, canopy, pitch_m, C.MERGE_SADDLE_SHARE)
    lab, t, sp = split_wide(lab, s, t, canopy, pitch_m)
    counts.update({"wide": sp["wide"], "split": sp["split"], "split_new_tops": sp["new_tops"]})
    before = int((lab > 0).sum())
    lab, low = cap(lab, s, t, canopy, pitch_m)
    counts["cells_capped"] = before - int((lab > 0).sum())
    counts["gap_tops"], counts["gap_dropped"] = 0, 0
    # a cell cut for being low against its crown is that crown's edge, not another tree's top
    tried = blocked | low
    gaps = [np.zeros(0, np.int64)]
    for _ in range(C.GAP_ROUNDS):
        g = gap_tops(lab, s, mask, tried, t, pitch_m)
        if not len(g):
            break
        sub, low = cap(flood(s, g, mask & (lab == 0)), s, g, canopy, pitch_m)
        tried |= low
        # a leftover tree whose crown is a sliver is no tree. its cells stay open but seed no other tree
        a_g = np.bincount(sub.ravel(), minlength=len(g) + 1)[1:] * pitch_m * pitch_m
        h_g = canopy.ravel()[g].astype(np.float64)
        small = np.sqrt(a_g / np.pi) < C.GAP_MIN_RADIUS_SHARE * cap_radius(h_g)
        gone = np.isin(sub, np.flatnonzero(small) + 1)
        tried |= gone
        tried.ravel()[g[small]] = True
        counts["gap_dropped"] += int(small.sum())
        g = g[~small]
        if not len(g):
            continue
        sub = relabel(np.where(gone, 0, sub), g)
        t_all = np.sort(np.concatenate([t, g]))
        lab, t = relabel(np.where(sub > 0, sub + int(lab.max()), lab), t_all), t_all
        counts["gap_tops"] += int(len(g))
        gaps.append(g)
    area = np.bincount(lab.ravel(), minlength=len(t) + 1)[1:] * pitch_m * pitch_m
    h = canopy.ravel()[t].astype(np.float64)
    radius = np.minimum(np.sqrt(area / np.pi), cap_radius(h))
    counts["trees"] = int(len(t))
    counts["cover"] = float((lab > 0).sum() / max(int(mask.sum()), 1))
    return Crowns(t, lab, radius, np.isin(t, np.concatenate(gaps)), counts)


def group_counts(group: np.ndarray, canopy_ok: np.ndarray, idx: np.ndarray, pitch_m: float) -> dict:
    """per forest group, as tree_fill.quotas lays it out: the canopy area, the crowns per hectare found, and
    target and detected both the crown count, need 0. the leftover-round crowns count here, and the table
    marks them filled."""
    ha_per_cell = pitch_m * pitch_m / 10_000
    codes, cells = np.unique(group[canopy_ok], return_counts=True)
    det = dict(zip(*np.unique(group.ravel()[idx], return_counts=True), strict=True))
    out = {}
    for g, n in zip(codes.tolist(), cells.tolist(), strict=True):
        d = int(det.get(g, 0))
        ha = n * ha_per_cell
        out[int(g)] = {"canopy_ha": ha, "per_ha": d / ha, "target": d, "detected": d, "need": 0}
    return out
