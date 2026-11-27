"""landscape layout: components x sections x quads + 1 vertices per axis, under world partition."""

from __future__ import annotations

import math
from dataclasses import dataclass

# engine facts, LandscapeConfigHelper.cpp and LandscapeEditorSubsystem.cpp in ue 5.9
SECTIONS_PER_COMPONENT = (1, 2)
QUADS_PER_SECTION = (7, 15, 31, 63, 127, 255)
MAX_COMPONENTS_WP = 16  # CreateLandscape under world partition
MAX_VERTICES = 8192  # 8191 quads per axis


@dataclass(frozen=True)
class Layout:
    components: int
    sections: int
    quads_per_section: int

    def __post_init__(self) -> None:
        if not 1 <= self.components <= MAX_COMPONENTS_WP:
            raise ValueError(f"{self.components} components is outside 1..{MAX_COMPONENTS_WP}")
        if self.sections not in SECTIONS_PER_COMPONENT:
            raise ValueError(f"{self.sections} sections per component is not one of {SECTIONS_PER_COMPONENT}")
        if self.quads_per_section not in QUADS_PER_SECTION:
            raise ValueError(f"{self.quads_per_section} quads per section is not one of {QUADS_PER_SECTION}")
        if self.vertices > MAX_VERTICES:
            raise ValueError(f"{self.vertices} vertices is over {MAX_VERTICES}")

    @property
    def quads(self) -> int:
        return self.components * self.sections * self.quads_per_section

    @property
    def vertices(self) -> int:
        return self.quads + 1


def valid_layouts() -> list[Layout]:
    """every layout world partition accepts, one axis."""
    out = []
    for q in QUADS_PER_SECTION:
        for s in SECTIONS_PER_COMPONENT:
            for c in range(1, MAX_COMPONENTS_WP + 1):
                if c * s * q + 1 <= MAX_VERTICES:
                    out.append(Layout(c, s, q))
    return out


def layout_for_vertices(wanted: int) -> Layout:
    """the smallest layout with at least `wanted` vertices per axis.

    ties go to fewer components (fewer actors to stream), then to fewer sections. this matches
    epic's usual sizes, for example 505 as 4 components of 2 x 63.
    """
    fits = [lay for lay in valid_layouts() if lay.vertices >= wanted]
    if not fits:
        raise ValueError(f"no world partition layout has {wanted} vertices per axis")
    return min(fits, key=lambda lay: (lay.vertices, lay.components, lay.sections))


def layout_for_extent(extent_m: float, pitch_m: float) -> Layout:
    """the smallest layout that covers `extent_m` metres per axis at `pitch_m` metres per quad."""
    if extent_m <= 0 or pitch_m <= 0:
        raise ValueError("extent and pitch must be positive")
    # round before ceil so 2000 / 1.0000000001 style noise does not add a whole quad
    quads = math.ceil(round(extent_m / pitch_m, 9))
    return layout_for_vertices(quads + 1)
