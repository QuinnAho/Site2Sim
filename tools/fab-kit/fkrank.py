"""the rank: hard filters first, then a score from tags, region family, category and texel density.

all weights, tier sizes and region word lists are data (tuning.json, and a needs file may override the
weights). a listing is a details reply from the Fab toolset.
"""
import re

from fkscan import parse_scan_area

WORD = re.compile(r"[a-z0-9]+")


def terms(detail):
    """lower case words of the tags and the title."""
    out = set()
    for t in detail.get("tags") or []:
        out.update(WORD.findall(t.lower()))
    out.update(WORD.findall((detail.get("title") or "").lower()))
    return out


def _hits(words, have):
    return sorted({w.lower() for w in words or []} & have)


def hard_filter(detail, need, tuning):
    """(True, "") when the listing may be considered, else (False, the first reason it may not)."""
    if detail.get("listingType") != need["listing_type"]:
        return False, f"listing type {detail.get('listingType')}, need {need['listing_type']}"
    if not detail.get("free"):
        return False, "not free"
    lic = detail.get("licenses") or []
    if not lic or not all(x.get("free") for x in lic):
        return False, "not free on every license"
    if detail.get("limitedTimeFree"):
        return False, "limited time offer"
    if detail.get("aiGenerated"):
        return False, "AI generated"
    if detail.get("seller") not in tuning["free_sellers"]:
        return False, f"seller {detail.get('seller')}"
    formats = detail.get("assetFormats")
    if formats and tuning.get("install_format") and tuning["install_format"] not in formats:
        return False, f"formats {'+'.join(formats)}, the kit installs {tuning['install_format']}"
    least = need.get("min_scan_m") or 0
    if least > 0:
        side = parse_scan_area(detail.get("description"))
        if side is None:
            return False, "no scan area in the description"
        if side < least:
            return False, f"scan {side:g} m under {least:g} m"
    return True, ""


def score(detail, need, tuning, scan_m=None):
    """(value, reasons). each reason is a short plain phrase with its points."""
    w = {**tuning["weights"], **(need.get("weights") or {})}
    fam = tuning["regions"].get(need.get("region_family"), {"up": [], "down": []})
    have = terms(detail)
    total, why = 0.0, []

    def add(label, words, weight):
        nonlocal total
        if words and weight:
            pts = weight * len(words)
            total += pts
            why.append(f"{label} {'+'.join(words)} {pts:+g}")

    add("wanted", _hits(need.get("wanted"), have), w["wanted_tag"])
    title_words = set(WORD.findall((detail.get("title") or "").lower()))
    add("wanted in title", _hits(need.get("wanted"), title_words), w.get("wanted_title", 0))
    add("region up", _hits(fam["up"], have), w["region_up"])
    add("region down", _hits(fam["down"], have), -w["region_down"])
    add("unwanted", _hits(need.get("unwanted"), have), -w["unwanted_tag"])
    cats = [c.lower() for c in need.get("categories") or []]
    if cats and (detail.get("category") or "").lower() in cats:
        total += w["category"]
        why.append(f"category {detail['category']} {w['category']:+g}")
    if scan_m:
        density = tuning["tier_px"][need["tier"]] / scan_m
        pts = w["texel"] * min(density / tuning["texel_ref_px_per_m"], 1.0)
        total += pts
        why.append(f"texel {density:g} px/m {pts:+g}")
    return total, why


def rank(details, need, tuning):
    """{"ranked": best first, "rejected": with reasons}. ties break on title, then listing id."""
    ranked, rejected = [], []
    for d in details:
        ok, reason = hard_filter(d, need, tuning)
        if not ok:
            rejected.append({"listingId": d.get("listingId"), "title": d.get("title"), "reason": reason})
            continue
        side = parse_scan_area(d.get("description"))
        value, why = score(d, need, tuning, side)
        ranked.append({"listingId": d["listingId"], "title": d.get("title"), "score": value,
                       "scan_m": side, "reasons": why})
    ranked.sort(key=lambda r: (-r["score"], r["title"] or "", r["listingId"]))
    return {"ranked": ranked, "rejected": rejected}


def prerank(results, need, tuning):
    """listing ids of search results, best first, from what a search reply holds (title, category, rating).

    the search reply has no tags, so this is a cheap word score on the title, run before the details cap
    cuts the list. a result with an unwanted word in the title goes last, never dropped.
    """
    w = {**tuning["weights"], **(need.get("weights") or {})}
    fam = tuning["regions"].get(need.get("region_family"), {"up": [], "down": []})
    cats = {c.lower() for c in need.get("categories") or []}
    out = []
    for r in results:
        have = set(WORD.findall((r.get("title") or "").lower()))
        pts = (w["wanted_tag"] * len(_hits(need.get("wanted"), have)) + w["region_up"] * len(_hits(fam["up"], have))
               - w["region_down"] * len(_hits(fam["down"], have)) - w["unwanted_tag"] * len(_hits(need.get("unwanted"), have)))
        if cats and (r.get("category") or "").lower() in cats:
            pts += w["category"]
        pts += 0.1 * (r.get("rating") or 0)
        out.append((-pts, r.get("title") or "", r["listingId"]))
    out.sort()
    return [x[2] for x in out]
