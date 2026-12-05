"""reading what a listing and its first install call say, no editor.

the scan area comes from the listing description, the scan id and tier from the file names the
first install call offers. file names carry the id in lower case, folders keep its real case.
"""
import re

TAGS = re.compile(r"<[^>]+>")
AREA = re.compile(r"Scan Area\s*:\s*([0-9]*\.?[0-9]+)\s*[x\u00d7]\s*([0-9]*\.?[0-9]+)\s*(cm|m)?", re.I)
# surfaces: name_id_4k_ue_high.zip   scans and plants: name_id_ue_high.zip
FILE = re.compile(r"^(?P<name>.+?)_(?P<id>[A-Za-z0-9]+)(?:_(?P<res>\d+k))?_ue_(?P<tier>raw|high|mid|low)\.zip$",
                  re.I)


def parse_scan_area(description):
    """the shorter side of the scan, in metres, or None when the text has no Scan Area line."""
    text = TAGS.sub(" ", description or "")
    m = AREA.search(text)
    if not m:
        return None
    side = min(float(m.group(1)), float(m.group(2)))
    return side / 100.0 if (m.group(3) or "m").lower() == "cm" else side


def scan_id_from_filename(name):
    """the scan id (lower case) in an install file name, or None."""
    m = FILE.match(name or "")
    return m.group("id").lower() if m else None


def tier_files(files):
    """{tier: {fileId, fileName, scan_id, res}} from a choose-file reply's files. unknown names are skipped."""
    out = {}
    for f in files or []:
        m = FILE.match(f.get("fileName", ""))
        if m:
            out[m.group("tier").lower()] = {"fileId": f["fileId"], "fileName": f["fileName"],
                                            "scan_id": m.group("id").lower(), "res": m.group("res")}
    return out
