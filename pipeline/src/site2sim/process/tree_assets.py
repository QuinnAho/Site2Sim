"""the tree asset table: one row per installed tree asset, its variants and the species each stands for.

a row names the pack (title, seller, listing, license, dates), the engine folder its variants live in and,
per variant, the bounds height the engine reports for it with foliage. the placement rules (tree_place.py)
pick a variant from these heights, so a new pack is a new row here and nothing else in the pipeline.

variants A to D of the oak were measured in lane x4, step 2, in the owner's project.
the license is the listing's own offer: Personal and Professional, both free. published is the date
the listing shows, date is the day the pack was read and installed (lane x2). the pack is marked
Experimental by its seller.
"""

from __future__ import annotations

SOURCE = "Fab, Quixel Megaplants"
LICENSE = "Fab Professional license, free listing"

ASSETS: dict[str, dict] = {
    "english_oak": {
        "title": "Megaplants: English Oak",
        "seller": "Quixel Megaplants",
        "listing": "https://www.fab.com/listings/83642c38-7661-4df1-8629-0422e1898d26",
        "published": "2026-11-06",
        "date": "2026-11-27",
        "source": SOURCE,
        "license": LICENSE,
        "folder": "/Game/Megaplant_Library/Tree_English_Oak/Tree_English_Oak_Forest_01",
        # variant -> (asset name in the folder, bounds height in metres with foliage)
        "variants": {
            "english_oak_a": ("Tree_English_Oak_Forest_01_A", 17.79),
            "english_oak_b": ("Tree_English_Oak_Forest_01_B", 15.01),
            "english_oak_c": ("Tree_English_Oak_Forest_01_C", 13.09),
            "english_oak_d": ("Tree_English_Oak_Forest_01_D", 8.45),
        },
    },
}

# species -> asset. every species is drawn as the oak for now. a pine pack is a row above and these lines
SPECIES_ASSET: dict[str, str] = {
    "oak": "english_oak", "hickory": "english_oak", "maple": "english_oak", "beech": "english_oak",
    "tulip_poplar": "english_oak", "hemlock": "english_oak", "pine": "english_oak",
    "ash_elm": "english_oak", "sycamore": "english_oak",
}

PACK_FIELDS = ("asset", "title", "seller", "source", "listing", "license", "date", "published")


def variants_of(asset: str) -> list[tuple[str, float]]:
    """the asset's variants in table order as (variant, bounds height in metres)."""
    return [(v, h) for v, (_, h) in ASSETS[asset]["variants"].items()]


def assets_block() -> list[dict]:
    """the build.json trees.assets list: one entry per variant, with the engine path and the bounds height."""
    out = []
    for name, a in ASSETS.items():
        for v, (leaf, h) in a["variants"].items():
            out.append({"variant": v, "asset": name, "path": f"{a['folder']}/{leaf}", "bounds_height_m": h})
    return out


def packs_block(assets: list[dict]) -> list[dict]:
    """the site.json tree_assets list, read off build.json's own trees.assets: one entry per pack in use,
    with its source, date and license and the variants it gives."""
    out = []
    for name in dict.fromkeys(a["asset"] for a in assets):
        row = ASSETS[name]
        out.append({"asset": name, **{k: row[k] for k in PACK_FIELDS if k != "asset"},
                    "variants": [a["variant"] for a in assets if a["asset"] == name]})
    return out
