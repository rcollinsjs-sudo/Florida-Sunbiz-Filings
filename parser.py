"""
Parser for Florida Sunbiz daily corporate data files (yyyymmddc.txt).

Field positions below come directly from FL DOS's official "Corporate Data
File" layout (record length 1440 characters, up to 6 officers starting at
field 37, each officer block identical in structure).
"""
import re
import pandas as pd

TYPE_MAP = {
    "DOMP": "Domestic Profit Corporation",
    "DOMNP": "Domestic Non-Profit Corporation",
    "FORP": "Foreign Profit Corporation",
    "FORNP": "Foreign Non-Profit Corporation",
    "DOMLP": "Domestic Limited Partnership",
    "FORLP": "Foreign Limited Partnership",
    "FLAL": "Florida Limited Liability Company",
    "FORL": "Foreign Limited Liability Company",
    "NPREG": "Non-Profit Registration",
    "TRUST": "Declaration of Trust",
    "AGENT": "Designation of Registered Agent",
}

STATUS_MAP = {"A": "Active", "I": "Inactive"}

TITLE_MAP = {
    "P": "President", "T": "Treasurer", "C": "Chairman",
    "V": "Vice President", "S": "Secretary", "D": "Director",
    "MGR": "Manager", "AMBR": "Authorized Member", "AP": "Authorized Person",
}

RECORD_LEN = 1440

# (name, start, length) -- 1-indexed positions straight from the spec.
_HEADER_FIELDS = [
    ("doc_number", 1, 12),
    ("name", 13, 192),
    ("status", 205, 1),
    ("filing_type", 206, 15),
    ("addr1", 221, 42),
    ("addr2", 263, 42),
    ("city", 305, 28),
    ("state", 333, 2),
    ("zip", 335, 10),
    ("country", 345, 2),
    ("mail_addr1", 347, 42),
    ("mail_addr2", 389, 42),
    ("mail_city", 431, 28),
    ("mail_state", 459, 2),
    ("mail_zip", 461, 10),
    ("mail_country", 471, 2),
    ("file_date", 473, 8),
    ("fei", 481, 14),
    ("more_than_6_officers", 495, 1),
    ("last_transaction_date", 496, 8),
    ("state_of_formation", 504, 2),
    ("report_year_1", 506, 4),
    ("report_date_1", 511, 8),
    ("report_year_2", 519, 4),
    ("report_date_2", 524, 8),
    ("report_year_3", 532, 4),
    ("report_date_3", 537, 8),
    ("ra_name", 545, 42),
    ("ra_type", 587, 1),
    ("ra_addr", 588, 42),
    ("ra_city", 630, 28),
    ("ra_state", 658, 2),
    ("ra_zip", 660, 9),
]

_OFFICER_FIELD_TEMPLATE = [
    ("title", 0, 4),
    ("type", 4, 1),
    ("name", 5, 42),
    ("addr", 47, 42),
    ("city", 89, 28),
    ("state", 117, 2),
    ("zip", 119, 9),
]
_OFFICER_BLOCK_WIDTH = 128
_OFFICER_BLOCK_START = 669  # 1-indexed start of Officer 1 Title


def _slice(line, start_1idx, length):
    start = start_1idx - 1
    return line[start:start + length]


def _clean(s):
    return s.strip()


def _fmt_date(s):
    s = s.strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[0:2]}/{s[2:4]}/{s[4:8]}"
    return ""


def _fmt_zip(raw):
    """Zip fields may hold 5 or 9 digits (ZIP+4). Normalize to '#####'
    or '#####-####'."""
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 9:
        return f"{digits[:5]}-{digits[5:]}"
    return digits


def _fmt_name(raw):
    """The Name field is a single 42-char field holding either a company
    name or a person's name (Last / First / Middle), separated internally
    by runs of 2+ spaces. Splitting on those runs -- rather than assuming
    fixed sub-widths -- correctly preserves company names that contain
    single spaces (e.g. 'HOWELL MARTIN & WILSON') while still separating
    a person's Last/First/Middle into a readable 'Last, First Middle'."""
    raw = raw.rstrip()
    if not raw.strip():
        return ""
    parts = [p for p in re.split(r" {2,}", raw) if p.strip()]
    if len(parts) == 1:
        return parts[0].strip()
    last = parts[0].strip()
    rest = " ".join(p.strip() for p in parts[1:])
    return f"{last}, {rest}"


def _parse_officer_block(block):
    vals = {}
    for key, rel_start, length in _OFFICER_FIELD_TEMPLATE:
        vals[key] = block[rel_start:rel_start + length]

    name = _fmt_name(vals["name"])
    addr = _clean(vals["addr"])
    city = _clean(vals["city"])
    if not name and not addr and not city:
        return None

    title_raw = _clean(vals["title"])
    type_raw = _clean(vals["type"])
    return {
        "title": TITLE_MAP.get(title_raw, title_raw),
        "type": "Company" if type_raw == "C" else ("Person" if type_raw == "P" else ""),
        "name": name,
        "address": addr,
        "city": city,
        "state": _clean(vals["state"]),
        "zip": _fmt_zip(vals["zip"]),
    }


def parse_line(raw_line):
    line = raw_line.rstrip("\n").rstrip("\x00")
    if not line.strip():
        return None
    line = line.ljust(RECORD_LEN)

    f = {}
    for key, start, length in _HEADER_FIELDS:
        f[key] = _slice(line, start, length)

    filing_type = _clean(f["filing_type"])

    rec = {
        "Document Number": _clean(f["doc_number"]),
        "Entity Name": _clean(f["name"]),
        "Status": STATUS_MAP.get(f["status"], f["status"]),
        "Entity Type": TYPE_MAP.get(filing_type, filing_type),
        "Type Code": filing_type,
        "State Formed": _clean(f["state_of_formation"]),
        "Date Filed": _fmt_date(f["file_date"]),
        "Last Transaction Date": _fmt_date(f["last_transaction_date"]),
        "FEI/EIN Number": _clean(f["fei"]),
        "More Than 6 Officers": "Y" if _clean(f["more_than_6_officers"]) == "Y" else "N",
        "Principal Address": " ".join(x for x in [_clean(f["addr1"]), _clean(f["addr2"])] if x),
        "Principal City": _clean(f["city"]),
        "Principal State": _clean(f["state"]),
        "Principal Zip": _fmt_zip(f["zip"]),
        "Principal Country": _clean(f["country"]),
        "Mailing Address": " ".join(x for x in [_clean(f["mail_addr1"]), _clean(f["mail_addr2"])] if x),
        "Mailing City": _clean(f["mail_city"]),
        "Mailing State": _clean(f["mail_state"]),
        "Mailing Zip": _fmt_zip(f["mail_zip"]),
        "Mailing Country": _clean(f["mail_country"]),
        "Annual Report Year 1": _clean(f["report_year_1"]),
        "Annual Report Date 1": _fmt_date(f["report_date_1"]),
        "Annual Report Year 2": _clean(f["report_year_2"]),
        "Annual Report Date 2": _fmt_date(f["report_date_2"]),
        "Annual Report Year 3": _clean(f["report_year_3"]),
        "Annual Report Date 3": _fmt_date(f["report_date_3"]),
        "Registered Agent Name": _fmt_name(f["ra_name"]),
        "Registered Agent Type": "Company" if _clean(f["ra_type"]) == "C" else ("Person" if _clean(f["ra_type"]) == "P" else ""),
        "Registered Agent Address": _clean(f["ra_addr"]),
        "Registered Agent City": _clean(f["ra_city"]),
        "Registered Agent State": _clean(f["ra_state"]),
        "Registered Agent Zip": _fmt_zip(f["ra_zip"]),
    }

    officers = []
    base = _OFFICER_BLOCK_START - 1  # 0-indexed
    for _ in range(6):
        block = line[base:base + _OFFICER_BLOCK_WIDTH]
        base += _OFFICER_BLOCK_WIDTH
        off = _parse_officer_block(block)
        if off:
            officers.append(off)

    for idx in range(6):
        n = idx + 1
        if idx < len(officers):
            o = officers[idx]
            rec[f"Officer {n} Title"] = o["title"]
            rec[f"Officer {n} Type"] = o["type"]
            rec[f"Officer {n} Name"] = o["name"]
            rec[f"Officer {n} Address"] = o["address"]
            rec[f"Officer {n} City"] = o["city"]
            rec[f"Officer {n} State"] = o["state"]
            rec[f"Officer {n} Zip"] = o["zip"]
        else:
            rec[f"Officer {n} Title"] = ""
            rec[f"Officer {n} Type"] = ""
            rec[f"Officer {n} Name"] = ""
            rec[f"Officer {n} Address"] = ""
            rec[f"Officer {n} City"] = ""
            rec[f"Officer {n} State"] = ""
            rec[f"Officer {n} Zip"] = ""

    return rec


def parse_file(path):
    """Parse a Sunbiz daily corporate file into a pandas DataFrame."""
    records = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            rec = parse_line(raw)
            if rec:
                records.append(rec)
    return pd.DataFrame(records)
