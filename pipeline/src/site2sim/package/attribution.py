"""ATTRIBUTION.md: every source of the package, its license and its credit line, made from the layers'
own source blocks. never written by hand, so it cannot drift from site.json.
"""

from __future__ import annotations

HEADER = (
    "# Attribution\n\n"
    "Generated from the source block of every layer in site.json. Do not edit by hand.\n"
)


def group_sources(entries: list[tuple[str, dict]]) -> list[tuple[dict, list[str]]]:
    """(source, layer ids) per distinct source, in the order the layers first name them."""
    groups: list[tuple[dict, list[str]]] = []
    for layer_id, src in entries:
        for s, ids in groups:
            if s == src:
                ids.append(layer_id)
                break
        else:
            groups.append((src, [layer_id]))
    return groups


def attribution_md(entries: list[tuple[str, dict]]) -> str:
    """the file's text for (layer id, source block) pairs. one section per distinct source."""
    out = [HEADER]
    for src, ids in group_sources(entries):
        out.append(
            f"\n## {src['name']}\n\n"
            f"- Layers: {', '.join(ids)}\n"
            f"- License: {src['license']}\n"
            f"- License terms: {src['license_url']}\n"
            f"- Credit: {src['credit']}\n"
            f"- Release: {src.get('release', '')}\n"
        )
    return "".join(out)
