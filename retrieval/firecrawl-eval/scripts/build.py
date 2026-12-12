"""Build the corpus and the structured fields from the Firecrawl snapshot. Deterministic, standard library only.

usage: <bakeoff venv python> -I build.py <workspace>   (needs the EmbeddingGemma-2 tokenizer, local files only)
in : raw/articles/<source>/*.json (Firecrawl /v2/scrape responses; rawHtml is parsed, nothing is executed)
out: data/corpus.jsonl  {doc_id, source, title, url, oldid, text}
     data/fields.jsonl  {doc_id, source, fields{...}}   (fields are extracted ONLY from `text`, so every label is
                         visible to every system; see PROTOCOL.md)
     data/build_report.json (accepted/rejected counts and reasons)

Document text (fixed before any scoring): "<title>" + one "<Label>: <value>" line per infobox row (first infobox on
the page; header/image/caption rows and the labels in DROP_LABELS skipped; each value cut to VALUE_CHARS characters
at a word boundary) + the lead paragraphs (before the first section heading), all citation markers removed; the whole
text cut to MAX_CHARS characters at a word boundary, then shortened (5% steps, word boundary) until the document
prompt + text is at most TOK_CAP EmbeddingGemma-2 tokens, so no system sees a truncated document.
"""
import calendar
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

MAX_CHARS = 1600
TOK_CAP = 500   # max EmbeddingGemma-2 tokens of document prompt + text, so no system truncates any document
# shared copy: the frozen run read the tokenizer from a local Hugging Face snapshot of this revision; set EG2_TOKENIZER
# to such a snapshot folder, or leave it as the Hub id (with HF_HUB_OFFLINE=1 it must already be in the HF cache)
EG2_TOKENIZER = os.environ.get("EG2_TOKENIZER", "google/embeddinggemma-2")
EG2_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
EG_D = "title: none | text: "
VALUE_CHARS = 160
DROP_LABELS = {"website", "coordinates", "logo", "image", "map", "slogan", "website and social", "codename"}
# phone infoboxes are long; these verbose rows (network bands, regional availability, chip/CPU/GPU details, dimensions,
# related models, connectivity lists) are dropped so the spec rows fit inside the cap; fixed before any scoring
PHONE_DROP = {"availability by region", "discontinued", "compatible networks", "predecessor", "successor", "related",
              "system-on-chip", "system on chip", "cpu", "gpu", "dimensions", "sound", "connectivity", "data inputs",
              "other", "model", "sar", "hearing aid compatibility", "units sold", "units shipped", "references",
              "first released (sim-free)", "life span", "lifespan", "networks", "input", "media", "sim", "charging",
              "rear camera", "front camera", "camera", "made in", "carrier", "carriers"}
VOID = {"br", "img", "meta", "link", "input", "hr", "wbr", "source", "area", "col", "base", "embed", "param", "track"}

US_STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "Florida",
             "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine",
             "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska",
             "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio",
             "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee",
             "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"]
BRANDS = ["Samsung", "Apple", "Google", "OnePlus", "Xiaomi", "Redmi", "Poco", "Motorola", "Sony", "Nokia", "HMD", "LG",
          "HTC", "Huawei", "Honor", "Asus", "Oppo", "Vivo", "Realme", "Nothing", "Fairphone", "BlackBerry", "ZTE",
          "Nubia", "Meizu", "Lenovo", "Sharp", "Kyocera", "Alcatel", "TCL", "Essential", "Razer", "Infinix", "Tecno",
          "Microsoft", "Lava", "Micromax", "Wiko", "Cat", "Blackview", "Ulefone", "Doogee", "Tecno", "iQOO"]


class Page(HTMLParser):
    """First infobox rows (label, value) and lead paragraphs of a Wikipedia article."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # open tags
        self.skip_at = None      # stack length at which a skipped element started
        self.main_at = None      # stack length of div.mw-parser-output
        self.ib_at = None        # stack length of the infobox table
        self.ib_done = False
        self.tables = 0          # open tables inside main content
        self.rows, self.row, self.cell = [], None, None
        self.lead, self.para, self.lead_done = [], None, False
        self.content, self.main_seen = False, False   # article body = first div.mw-parser-output in #mw-content-text

    def _cls(self, attrs):
        return dict(attrs).get("class") or ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        style = (a.get("style") or "").replace(" ", "").lower()
        if tag in VOID:
            if tag == "br":
                self._data("; ")
            return
        self.stack.append(tag)
        n = len(self.stack)
        if self.skip_at is not None:
            return
        if tag in ("style", "script") or (tag == "sup" and "reference" in cls) or "mw-editsection" in cls or \
                "display:none" in style or "noprint" in cls or "reference" == cls:
            self.skip_at = n
            return
        if a.get("id") == "mw-content-text":
            self.content = True
        if tag in ("div", "body") and "mw-parser-output" in cls and self.main_at is None and not self.main_seen and \
                (self.content or "parsoid-body" in cls):
            self.main_at, self.main_seen = n, True
            return
        if self.main_at is None:
            return
        if tag == "table":
            self.tables += 1
            if "infobox" in cls and not self.ib_done and self.ib_at is None and self.tables == 1:
                self.ib_at = n
        if self.ib_at is not None:
            if tag == "tr" and self.tables == 1:
                self.row = []
            elif tag in ("th", "td") and self.tables == 1 and self.row is not None:
                self.cell = [tag, cls, []]
                self.row.append(self.cell)
            elif tag == "li":
                self._data("; ")
        if not self.lead_done and self.tables == 0:
            if tag in ("h2", "h3") or (tag == "div" and "mw-heading" in cls):
                self.lead_done = True
                self.para = None
            elif tag == "p" and "mw-empty-elt" not in cls:
                self.para = []

    def handle_endtag(self, tag):
        if tag in VOID or tag not in self.stack:
            return
        while self.stack:
            t = self.stack.pop()
            n = len(self.stack) + 1
            if self.skip_at is not None and n <= self.skip_at:
                self.skip_at = None
            elif self.skip_at is None:
                self._close(t, n)
            if t == tag:
                break

    def _close(self, t, n):
        if self.main_at is None:
            return
        if t == "table":
            if self.ib_at is not None and n == self.ib_at:
                self.ib_at, self.ib_done = None, True
            self.tables = max(0, self.tables - 1)
        if self.ib_at is not None and t == "tr" and self.tables == 1 and self.row is not None:
            self.rows.append([(c[0], c[1], norm("".join(c[2]))) for c in self.row])
            self.row, self.cell = None, None
        if t in ("td", "th") and self.tables == 1:
            self.cell = None
        if t == "p" and self.para is not None:
            s = norm("".join(self.para))
            if s:
                self.lead.append(s)
            self.para = None
        if n == self.main_at and t == "div":
            self.main_at = None
            self.lead_done = True

    def _data(self, d):
        if self.skip_at is not None or self.main_at is None:
            return
        if self.ib_at is not None and self.cell is not None:
            self.cell[2].append(d)
        elif self.para is not None and self.tables == 0 and not self.lead_done:
            self.para.append(d)

    def handle_data(self, d):
        self._data(d)


def norm(s):
    s = s.replace(" ", " ").replace("​", "").replace(" ", " ").replace(" ", " ")
    s = re.sub(r"\[\s*(?:\d+|[a-z]|citation needed|note \d+|nb \d+)\s*\]", "", s)
    s = re.sub(r"(\s*;\s*)+", "; ", s)
    s = re.sub(r",\s*;", ",", s)
    s = re.sub(r"\s+", " ", s).strip(" ;")
    return s


def cut(s, n):
    if len(s) <= n:
        return s
    s = s[:n]
    return s[: s.rfind(" ")] if " " in s else s


def infobox_lines(rows, drop=frozenset()):
    out = []
    for r in rows:
        labs = [c for c in r if c[0] == "th" and "infobox-label" in c[1]]
        vals = [c for c in r if c[0] == "td" and "infobox-data" in c[1]]
        if not labs or not vals:
            continue
        lab, val = labs[0][2].strip(" :"), vals[0][2]
        if not lab or not val or lab.lower() in DROP_LABELS or lab.lower() in drop:
            continue
        out.append((lab, cut(val, VALUE_CHARS)))
    return out


def make_text(title, lines, lead, tok=None):
    t = title + "\n" + "\n".join(f"{a}: {b}" for a, b in lines)
    if lead:
        t += "\n" + " ".join(lead)
    t = cut(t, MAX_CHARS)
    while tok is not None and len(tok(EG_D + t)["input_ids"]) > TOK_CAP:
        t = cut(t, int(len(t) * 0.95))
    return t


# ------------------------------------------------------------------------------------------------ field extraction
MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
NUM = r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"


def num(s):
    return float(s.replace(",", ""))


def visible_rows(text):
    """label -> value from the document text itself (only rows that survived the cut)."""
    rows = {}
    for line in text.split("\n")[1:]:
        if ": " in line:
            a, b = line.split(": ", 1)
            if len(a) <= 40 and a.lower() not in rows:
                rows[a.lower()] = b
    return rows


def first_date(s):
    """(year, month|None, day|None) of the first date written in s."""
    m = re.search(r"\b(\d{1,2}) (" + "|".join(calendar.month_name[1:]) + r"),? (\d{4})\b", s)
    m2 = re.search(r"\b(" + "|".join(calendar.month_name[1:]) + r") (\d{1,2}),? (\d{4})\b", s)
    m3 = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", s)
    cands = []
    if m:
        cands.append((m.start(), int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))))
    if m2:
        cands.append((m2.start(), int(m2.group(3)), MONTHS[m2.group(1).lower()], int(m2.group(2))))
    if m3:
        cands.append((m3.start(), int(m3.group(1)), int(m3.group(2)), int(m3.group(3))))
    if cands:
        _, y, mo, d = min(cands)
        try:
            dt.date(y, mo, d)
            return y, mo, d
        except ValueError:
            pass
    m4 = re.search(r"\b(" + "|".join(calendar.month_name[1:]) + r") (\d{4})\b", s)
    m5 = re.search(r"\b(1[89]\d\d|20\d\d)\b", s)
    if m4 and (not m5 or m4.start() <= m5.start()):
        return int(m4.group(2)), MONTHS[m4.group(1).lower()], None
    if m5:
        return int(m5.group(1)), None, None
    return None


def all_dates(s):
    """every date written in s as (year, month|None, day|None); full dates first, else month-year, else years."""
    mn = "|".join(calendar.month_name[1:])
    full = []
    for m in re.finditer(r"\b(\d{1,2}) (" + mn + r"),? (\d{4})\b", s):
        full.append((m.start(), int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))))
    for m in re.finditer(r"\b(" + mn + r") (\d{1,2}),? (\d{4})\b", s):
        full.append((m.start(), int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))))
    out = []
    for _, y, mo, d in sorted(full):
        try:
            dt.date(y, mo, d)
            out.append((y, mo, d))
        except ValueError:
            pass
    if out:
        return out
    my = [(int(m.group(2)), MONTHS[m.group(1).lower()], None) for m in re.finditer(r"\b(" + mn + r") (\d{4})\b", s)]
    if my:
        return my
    return [(int(m.group(1)), None, None) for m in re.finditer(r"\b(19[89]\d|20[0-2]\d)\b", s)]


def unit_values(v, unit):
    """all numbers written before a unit, including lists and ranges such as '6/8 GB', '4 or 6 GB', '186–188 g'."""
    out = []
    pat = r"((?:" + NUM + r"\s*(?:/|,|or|and|–|-|to)\s*)*" + NUM + r")\s*" + unit
    for m in re.finditer(pat, v, flags=re.I if unit.startswith("mA") else 0):
        out += [num(x) for x in re.findall(NUM, m.group(1))]
    return out


def find_row(rows, *names):
    for n in names:
        for k, v in rows.items():
            if k == n:
                return v
    for n in names:
        for k, v in rows.items():
            if k.startswith(n):
                return v
    return None


def yes_no(v):
    if v is None:
        return None
    s = v.strip().lower()
    if re.match(r"^(no|none|not available|n/a|unavailable)\b", s):
        return False
    if re.match(r"^(yes|available)\b", s) or re.search(r"\d", s):
        return True
    return None


def phone_fields(title, text):
    rows = visible_rows(text)
    f = {}
    # brand: a known maker named in the Brand row; else in Developer/Manufacturer/title; else the Brand row as written
    bv = find_row(rows, "brand")
    b0 = re.split(r"[;(,]", bv)[0].strip() if bv else ""
    kb = [b for b in BRANDS if b0 and re.search(r"\b" + re.escape(b) + r"\b", b0, flags=re.I)]
    if re.fullmatch(r"(?i)moto", b0):
        f["brand"] = "Motorola"
    elif kb:
        f["brand"] = kb[0]
    else:
        mv = (find_row(rows, "developer") or "") + " ; " + (find_row(rows, "manufacturer") or "") + " ; " + title
        for b in BRANDS:
            if re.search(r"\b" + re.escape(b) + r"\b", mv):
                f["brand"] = b
                break
        if "brand" not in f and 0 < len(b0) <= 20 and len(b0.split()) <= 3:
            f["brand"] = b0
    osv = find_row(rows, "operating system")
    if osv:
        if re.search(r"\bandroid\b", osv, re.I):
            f["os"] = "Android"
        elif re.search(r"\bios\b|ipados", osv, re.I):
            f["os"] = "iOS"
    rel = find_row(rows, "first released", "release date", "released")
    if rel:
        ds = all_dates(rel)
        n_months = len(re.findall(r"\b(?:" + "|".join(calendar.month_name[1:]) + r")\b", rel))
        if ds and ds[0][2] is not None and len(ds) < n_months:  # some dates without a day: keep years only
            ds = [(y, None, None) for y in sorted({int(x) for x in re.findall(r"\b(20[0-2]\d|19[89]\d)\b", rel)})]
        if ds:
            f["release_year"] = sorted({d[0] for d in ds})
            if all(d[1] for d in ds):
                f["release_month"] = sorted({f"{d[0]}-{d[1]:02d}" for d in ds})
            if all(d[2] for d in ds):
                f["release_weekday"] = sorted({dt.date(*d).strftime("%A") for d in ds})
    for key, names, unit, lo, hi in (("ram_gb", ("memory", "ram"), r"GB\b", 0.5, 32),
                                     ("battery_mah", ("battery",), r"mA[·⋅ ]?h", 500, 12000),
                                     ("display_in", ("display", "screen", "primary display", "main display"),
                                      r"(?:-\s*)?(?:in\b|inch|″|\"|''|in\.)", 2.0, 9.0),
                                     ("weight_g", ("weight", "mass"), r"g\b", 80, 400)):
        v = find_row(rows, *names)
        if v:
            vals = sorted({x for x in unit_values(v, unit) if lo <= x <= hi})
            if vals:
                f[key] = vals
    rs = find_row(rows, "removable storage", "storage expansion", "expandable storage")
    if rs is not None:
        s = rs.lower()
        if re.match(r"^(no|none|not supported|n/a)\b", s) and not ("microsd" in s or "micro sd" in s):
            f["microsd"] = False
        elif ("microsd" in s or "micro sd" in s or "sd card" in s) and not re.match(r"^(no|none)\b", s):
            f["microsd"] = True
    wr = find_row(rows, "water resistance", "water resistant", "water-resistance", "ingress protection")
    if wr is not None:
        w2 = re.sub(r"IP[X\d]\d\s*/\s*(IP[X\d]\d)", r"\1", wr)   # "IP65/IP68" = one phone with both ratings
        ips = [int(x) for x in re.findall(r"\bIP[X\d](\d)\b", w2)]
        if ips and len({x >= 7 for x in ips}) == 1:   # variants that disagree (e.g. IP53 and IP68) stay unknown
            f["water_ip"] = max(ips)
        elif ips:
            pass
        if not ips and re.match(r"^(no|none)\b", wr.strip().lower()):
            f["water_ip"] = 0
    pr = find_row(rows, "introductory price", "price", "launch price")
    if pr:
        vals = sorted({num(x) for x in re.findall(r"(?:US\$|\$|USD\s?)\s?" + NUM, pr) if 50 <= num(x) <= 3000})
        if vals:
            f["price_usd"] = vals
    return f


def to_ft(v):
    """first length in a value: feet if written, else metres converted to feet."""
    m = re.search(NUM + r"\s*(?:ft|feet|foot)\b", v)
    if m:
        return num(m.group(1))
    m = re.search(NUM + r"\s*(?:m|metres|meters)\b", v)
    if m:
        return round(num(m.group(1)) * 3.28084)
    return None


def ski_fields(title, text, category_state):
    rows = visible_rows(text)
    f = {}
    loc = (find_row(rows, "location", "nearest major city", "nearest city") or "") + " " + text
    for s in sorted(US_STATES, key=len, reverse=True):
        if re.search(r"\b" + re.escape(s) + r"\b", loc) and s == category_state:
            f["state"] = s
            break
    for key, names in (("top_ft", ("top elevation", "summit elevation", "top")), ("base_ft", ("base elevation", "base")),
                       ("vertical_ft", ("vertical", "vertical drop"))):
        v = find_row(rows, *names)
        if v:
            x = to_ft(v)
            if x and 50 <= x <= 15000:
                f[key] = x
    ls = find_row(rows, "lift system", "lifts")
    if ls:
        m = re.search(r"(\d+)\s*(?:total|lifts)\b", ls, re.I)
        if m:
            f["lifts"] = int(m.group(1))
        else:  # sum the top-level items; "(...)" and "- ..." sub-items are breakdowns, not extra lifts
            words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                     "ten": 10}
            txt = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b(?=\s+[-a-z]*\s*(?:chair|lift|surface|"
                         r"gondola|tram|tow|carpet|t-bar|j-bar|platter|rope|quad|triple|double|poma))",
                         lambda mm: str(words[mm.group(1).lower()]), re.sub(r"\([^)]*\)", " ", ls), flags=re.I)
            top = []
            for seg in txt.split(";"):
                if re.match(r"\s*[-–—]", seg):
                    continue
                head, _, rest = seg.partition(":")   # "6 chairs: 2 quad, 4 double" -> the part before ":" is the count
                top.append(head if rest and re.search(r"\d", head) else seg)
            items = re.findall(r"(\d+)\s*((?:[-a-z']+\s+){0,3}?(?:chair|chairlift|lift|surface|gondola|tram|tow|carpet|t-bar|"
                               r"j-bar|platter|rope|quad|triple|double|six|high-speed|hsq|poma|conveyor)[a-z]*)",
                               ";".join(top), re.I)
            typ = r"quad|triple|double|six|single|high|fixed|detachable|hsq"
            generic = [d for _, d in items if re.search(r"chair", d, re.I) and not re.search(typ, d, re.I)]
            typed = [d for _, d in items if re.search(typ, d, re.I)]
            if items and not (generic and typed):   # "7 chairlifts; 3 quads; 1 triple" lists chairs twice: leave unknown
                f["lifts"] = sum(int(n) for n, _ in items)
    rn = find_row(rows, "runs", "trails", "number of trails")
    if rn:
        m = re.match(r"\s*(\d+)", rn)
        if m:
            f["runs"] = int(m.group(1))
    terr = " ".join(v for k, v in rows.items() if k.startswith(("runs", "trails", "terrain", "beginner", "intermediate",
                                                                   "advanced", "expert", "easiest", "more difficult",
                                                                   "most difficult")) or "%" in v)
    lev = {}
    for lvl, pats in (("beginner_pct", r"(?:beginner|easiest|novice)"), ("intermediate_pct", r"(?:intermediate|more difficult)"),
                      ("advanced_pct", r"(?:advanced|expert|most difficult|double black|extreme)")):
        xs = [int(x) for x in re.findall(r"(\d{1,3})\s*%\s*(?:[-–—:]\s*)?" + pats, terr, re.I)]
        if not xs:
            xs = [int(x) for x in re.findall(pats + r"\s*(?:[-–—:(]\s*)?(\d{1,3})\s*%", terr, re.I)]
        if xs:
            lev[lvl] = sum(xs)   # e.g. "31% Advanced; 2% Expert" -> advanced or expert = 33
    if lev and sum(lev.values()) <= 105:
        f.update(lev)
    ac = find_row(rows, "skiable area", "terrain area", "ski area")
    if ac:
        m = re.search(NUM + r"\s*acres", ac)
        if m:
            f["acres"] = num(m.group(1))
    ns = find_row(rows, "night skiing")
    if ns is not None and yes_no(ns) is not None:
        f["night_skiing"] = yes_no(ns)
    sm = find_row(rows, "snowmaking")
    if sm is not None and yes_no(sm) is not None:
        f["snowmaking"] = yes_no(sm)
    op = find_row(rows, "opened", "established", "founded")
    if op:
        d = first_date(op)
        if d and 1880 <= d[0] <= 2026:
            f["opened_year"] = d[0]
    return f


STATE_OF = {}


TOK = None


def main():
    global TOK
    import os
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    from transformers import AutoTokenizer
    TOK = AutoTokenizer.from_pretrained(EG2_TOKENIZER, revision=EG2_REVISION)
    ws = Path(sys.argv[1]).resolve()
    cfgj = json.loads((ws / "config" / "collect_config.json").read_text())
    cands = json.loads((ws / "raw" / "candidates.json").read_text())
    cat_state = json.loads((ws / "raw" / "ski_category_state.json").read_text()) if \
        (ws / "raw" / "ski_category_state.json").exists() else {}
    corpus, fields, sources, report = [], [], [], {"accepted": {}, "rejected": {}}
    seen_oldid = set()
    for src in cfgj["sources"]:
        for u in cands[src]["selected"]:
            p = ws / "raw" / "articles" / src / (hashlib.sha1(u.encode()).hexdigest()[:16] + ".json")
            why = None
            if not p.exists():
                why = "not scraped"
            else:
                js = json.loads(p.read_text())["response"]
                data = js.get("data") or {}
                raw = data.get("rawHtml") or ""
                if not js.get("success") or not raw:
                    why = "scrape failed"
            if why:
                report["rejected"].setdefault(src, {}).setdefault(why, []).append(u)
                continue
            md = data.get("metadata") or {}
            title = re.sub(r" - Wikipedia$", "", md.get("title") or "").strip() or \
                re.sub(r"_", " ", u.rsplit("/", 1)[-1])
            # Firecrawl returns Wikipedia articles as the Parsoid page HTML (Wikimedia REST) inside a thin wrapper:
            # revision id from html@about, canonical title from dc:isVersionOf; full-page HTML fallbacks kept
            m = re.search(r'about="(?:https:)?//en\.wikipedia\.org/wiki/Special:Redirect/revision/(\d+)"', raw) or \
                re.search(r'"wgRevisionId":(\d+)', raw)
            oldid = int(m.group(1)) if m else None
            canon = re.search(r'<link rel="dc:isVersionOf" href="([^"]+)"', raw) or \
                re.search(r'<link rel="canonical" href="([^"]+)"', raw)
            final_url = canon.group(1) if canon else (md.get("url") or u)
            if final_url.startswith("//"):
                final_url = "https:" + final_url
            pg = Page()
            pg.feed(raw)
            pg.close()
            lines = infobox_lines(pg.rows, PHONE_DROP if src == "phones" else frozenset())
            if len(lines) < 3:
                report["rejected"].setdefault(src, {}).setdefault("no infobox (<3 rows)", []).append(u)
                continue
            ckey = urllib.parse.unquote(final_url).replace(" ", "_").lower()
            if ckey in seen_oldid:
                report["rejected"].setdefault(src, {}).setdefault("duplicate page (redirect)", []).append(u)
                continue
            text = make_text(title, lines, pg.lead, TOK)
            if src == "phones":
                f = phone_fields(title, text)
                need = {"battery_mah", "display_in", "release_year", "ram_gb", "weight_g"}
                ok = "brand" in f and len(need & set(f)) >= 2
            else:
                f = ski_fields(title, text, cat_state.get(u))
                need = {"vertical_ft", "top_ft", "lifts", "runs", "acres", "night_skiing", "snowmaking", "opened_year",
                        "advanced_pct", "beginner_pct"}
                ok = "state" in f and len(need & set(f)) >= 2
            if not ok:
                report["rejected"].setdefault(src, {}).setdefault("too few fields / wrong infobox", []).append(u)
                continue
            seen_oldid.add(ckey)
            did = f"{src[:2]}-{hashlib.sha1(final_url.encode()).hexdigest()[:10]}"
            corpus.append({"doc_id": did, "source": src, "title": title, "url": final_url, "oldid": oldid,
                           "permalink": f"https://en.wikipedia.org/w/index.php?oldid={oldid}" if oldid else None,
                           "text": text})
            fields.append({"doc_id": did, "source": src, "fields": f})
            sources.append({"doc_id": did, "source": src, "title": title, "url": final_url, "oldid": oldid,
                            "permalink": f"https://en.wikipedia.org/w/index.php?oldid={oldid}" if oldid else None,
                            "history": final_url.replace("/wiki/", "/w/index.php?title=") + "&action=history",
                            "fetched_utc": json.loads(p.read_text()).get("fetched_utc"),
                            "licence": "CC BY-SA 4.0", "licence_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                            "attribution": f'"{title}", Wikipedia contributors, English Wikipedia, revision {oldid}, '
                                           f"CC BY-SA 4.0; excerpt: infobox rows reformatted and lead truncated",
                            "text_sha256": hashlib.sha256(text.encode()).hexdigest()})
            report["accepted"][src] = report["accepted"].get(src, 0) + 1
    corpus.sort(key=lambda d: d["doc_id"])
    fields.sort(key=lambda d: d["doc_id"])
    sources.sort(key=lambda d: d["doc_id"])
    with open(ws / "data" / "sources.jsonl", "w") as f:
        for d in sources:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    (ws / "data").mkdir(exist_ok=True)
    with open(ws / "data" / "corpus.jsonl", "w") as f:
        for d in corpus:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(ws / "data" / "fields.jsonl", "w") as f:
        for d in fields:
            f.write(json.dumps(d) + "\n")
    rep = {"accepted": report["accepted"],
           "rejected_counts": {s: {k: len(v) for k, v in r.items()} for s, r in report["rejected"].items()},
           "rejected": report["rejected"], "max_chars": MAX_CHARS, "value_chars": VALUE_CHARS, "tok_cap": TOK_CAP,
           "doc_chars": {"max": max(len(d["text"]) for d in corpus), "min": min(len(d["text"]) for d in corpus)},
           "doc_tokens_with_prompt_max": max(len(TOK(EG_D + d["text"])["input_ids"]) for d in corpus)}
    (ws / "data" / "build_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: rep[k] for k in ("accepted", "rejected_counts")}, indent=1))


if __name__ == "__main__":
    main()
