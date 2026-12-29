"""Reads what Google Ads, Meta, GA4 and Tag Manager export, and gives every file the same column names.

    python exports.py WORK                 what arrived, what it covers, and what is still missing
    python exports.py WORK --columns TEXT  the columns and first rows of the files whose name contains TEXT

Files go in WORK/exports/google, /meta, /ga4 and /gtm. If a file is not recognised, name it in WORK/brief.json:
"files": {"part of the file name": "google_age"}. The names are the first column of: python start.py --list google,meta,ga4,gtm
"""
import csv
import datetime as dt
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import catalog as C
import kit as K

DIMS = {
    "date": ["day", "date"], "month": ["month"], "weekday": ["day of the week", "day of week"],
    "hour": ["hour of the day", "hour", "time of day (ad account time zone)", "time of day (viewer's time zone)"],
    "campaign": ["campaign name", "campaign", "session campaign", "session campaign name", "first user campaign"], "group": ["ad set name", "ad group", "ad group name"], "ad": ["ad name"],
    "campaign_type": ["campaign type"], "ad_type": ["ad type"], "status": ["campaign delivery", "ad set delivery", "ad delivery", "campaign state", "campaign status", "ad group state", "ad status", "ad state", "status"],
    "objective": ["objective", "campaign objective"], "goal": ["optimization goal", "optimisation goal"], "asks_for": ["result indicator", "result type", "bid strategy type"],
    "network": ["network (with search partners)", "network"], "networks": ["networks"], "channel": ["channel"], "device": ["device", "device category", "impression device", "devices"],
    "age": ["age"], "gender": ["gender"], "income": ["household income"], "parent": ["parental status"],
    "region": ["region (user location)", "region", "country/territory (user location)", "country/territory", "country"], "city": ["city (user location)", "city", "town/city"], "location": ["location", "targeted location"],
    "platform": ["platform"], "placement": ["placement", "placement (group)", "app campaigns placement", "performance max placement", "content suitability placement name (group)"],
    "placement_type": ["placement type (group)", "placement type", "content suitability placement type"], "topic": ["topic"],
    "term": ["search term"], "keyword": ["search keyword", "keyword"], "match_type": ["match type"], "domain": ["display url domain"],
    "asset": ["asset", "app asset"], "asset_type": ["asset type", "app asset type"], "asset_group": ["asset group"], "product": ["product title", "product id", "item id"],
    "page": ["landing page", "page path and screen class", "page path + query string", "page title and screen name", "page path", "website url"], "landing": ["landing page + query string"],
    "source": ["session source / medium", "session source/medium", "first user source / medium", "source / medium", "session default channel group", "session primary channel group (default channel group)"],
    "event": ["event name"], "action": ["conversion action"], "action_source": ["conversion source"], "audience": ["audience segment", "included custom audiences", "audience"],
    "params": ["url parameters"], "changes": ["changes"], "activity": ["activity"], "setting": ["setting"], "check": ["check"], "creative": ["creative"], "tag": ["tag"], "version": ["version"],
    "invalid": ["invalid clicks"], "recommendation": ["recommendation"], "headline": ["headline 1", "headline", "long headline"], "kind_name": ["type"], "size": ["size"], "used_in": ["used in", "ads that use it"], "idea": ["idea"], "format": ["format"],
}
METRICS = {
    "spend": ["cost", "amount spent"], "impressions": ["impr.", "impressions"], "clicks": ["link clicks", "clicks"], "interactions": ["interactions"],
    "page_opens": ["landing page views"], "results": ["conversions", "results", "key events"], "all_results": ["all conv."],
    "value": ["conv. value", "conversion value", "purchases conversion value", "website purchases conversion value", "total revenue", "purchase revenue"],
    "purchases": ["purchases", "website purchases", "ecommerce purchases", "transactions"], "leads": ["leads", "website leads"], "signups": ["registrations completed", "website registrations completed"],
    "installs": ["installs", "app installs", "mobile app installs"], "engagements": ["post engagements"], "video_3s": ["3-second video plays"], "video_end": ["video plays at 100%"],
    "reach": ["reach", "accounts center accounts reached"], "sessions": ["sessions"], "engaged": ["engaged sessions"], "people": ["total users", "active users", "users"], "new_people": ["new users"],
    "views": ["views"], "events": ["event count"], "seconds": ["average engagement time per session", "average engagement time"],
    "budget": ["ad set budget", "campaign budget", "budget"], "quality": ["quality score"], "impression_share": ["search impr. share", "impression share"],
}
NOT_ADDED = {"reach", "seconds", "budget", "quality", "impression_share"}  # one number per row, never a sum
KNOWN = {h: k for m in (DIMS, METRICS) for k, hs in m.items() for h in hs}
PEOPLE = {"email", "e-mail", "email address", "phone", "phone number", "phone_number", "mobile number", "full name", "full_name", "first name", "first_name", "last name", "last_name"}
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


# ---------- cells ----------

def norm(h):
    """A heading in lower case without its currency: 'Amount spent (INR)' is 'amount spent'."""
    h = re.sub(r"\s+", " ", str("" if h is None else h)).strip().lower()
    return re.split(r":", re.sub(r" \([a-z]{3}\)$", "", h))[0] if h.startswith(("amount spent", "event count", "key events")) else h


def number(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.fullmatch(r"[₹$£€¥]?\s*(-?[\d,]*\.?\d+)\s*(%?)", str(v or "").strip().replace("\u202f", "").replace("\xa0", ""))
    if not m:
        return None
    n = float(m.group(1).replace(",", ""))
    return n / 100 if m.group(2) else int(n) if n == int(n) else n


def measure(v):
    """A number, or the platform's own words for a small one: '< 10%' stays 'under 10%'."""
    n = number(v)
    return "under " + str(v).strip().lstrip("< ") if n is None and str(v or "").strip().startswith("<") else n


def dates_in(text):
    """Every date in a text, in the ways the platforms write them."""
    out, t = [], str(text)
    for m in re.finditer(r"(?<!\d)(\d{4})-(\d\d)-(\d\d)|(?<!\d)(20\d\d)(\d\d)(\d\d)(?!\d)|\b([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})|\b(\d{1,2}) ([A-Za-z]{3,9})\.?,? (\d{4})", t):
        g = m.groups()
        try:
            if g[0]:
                out.append(dt.date(int(g[0]), int(g[1]), int(g[2])))
            elif g[3]:
                out.append(dt.date(int(g[3]), int(g[4]), int(g[5])))
            else:
                mon, d, y = (g[6], g[7], g[8]) if g[6] else (g[10], g[9], g[11])
                if mon[:3].lower() in MONTHS:
                    out.append(dt.date(int(y), MONTHS.index(mon[:3].lower()) + 1, int(d)))
        except ValueError:
            pass
    if not out and (m := re.fullmatch(r"([A-Za-z]{3,9}) (\d{4})", t.strip())) and m.group(1)[:3].lower() in MONTHS:
        out.append(dt.date(int(m.group(2)), MONTHS.index(m.group(1)[:3].lower()) + 1, 1))
    return out


def day_of(text, last):
    """The date of a change. Meta leaves the year out: '26 Dec at 00:41'."""
    if got := dates_in(text):
        return got[0]
    m = re.search(r"\b(\d{1,2}) ([A-Za-z]{3})|\b([A-Za-z]{3})[a-z]* (\d{1,2})\b", str(text))
    if not m:
        return None
    d, mon = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    got = dates_in(f"{d} {mon} {last.year}")
    return got[0] if got and got[0] <= last + dt.timedelta(31) else (dates_in(f"{d} {mon} {last.year - 1}") or [None])[0] if got else None


def say_date(d, year=False):
    return f"{d.day} {d:%b}" + (f" {d.year}" if year else "")


def say_period(p):
    if not p or not p[0]:
        return ""
    a, b = p
    return say_date(a, True) if a == b else f"{say_date(a, a.year != b.year)} to {say_date(b, True)}"


def say_dates(e):
    """The dates of a report in words. A list of settings has none, because it shows one moment."""
    return say_period(e.period) or ("As on the day it was saved" if C.BY_KEY.get(e.kind, {}).get("dates") == C.NOW else "No dates in the file")


STATUS = {"enabled": "Running", "active": "Running", "eligible": "Running", "serving": "Running", "paused": "Paused", "inactive": "Paused", "not_delivering": "Paused", "off": "Paused", "removed": "Removed",
          "archived": "Archived", "completed": "Ended", "ended": "Ended", "recently_completed": "Ended"}
GENDER = {"male": "Men", "female": "Women"}
OBJECTIVE = {"traffic": "Link clicks or page opens", "link_clicks": "Link clicks or page opens", "leads": "Leads", "lead_generation": "Leads", "sales": "Sales or sign-ups", "conversions": "Sales or sign-ups", "product_catalog_sales": "Sales or sign-ups",
             "awareness": "Being seen", "reach": "Being seen", "brand_awareness": "Being seen", "engagement": "Likes, comments and messages", "post_engagement": "Likes, comments and messages", "page_likes": "Likes, comments and messages", "messages": "Likes, comments and messages",
             "video_views": "Video views", "app_promotion": "App installs", "app_installs": "App installs"}
APP = {"facebook": "Facebook", "instagram": "Instagram", "audience_network": "Audience Network", "messenger": "Messenger", "threads": "Threads", "whatsapp": "WhatsApp"}


def tidy(field, v):
    """One way of writing the same thing on every platform."""
    s = re.sub(r"\s+", " ", str("" if v is None else v).replace("\u200b", "")).strip()
    if s in ("--", "—", "-", "(not set)" if field != "source" else ""):
        return ""
    low = s.lower()
    if field == "status":
        return STATUS.get(low, s)
    if field == "gender":
        return GENDER.get(low, "Not known")
    if field == "age":
        return "Not known" if low in ("unknown", "undetermined", "") else re.sub(r"\s*(-|–|to)\s*", " to ", re.sub(r"\s*(\+|& up|or more|and over)$", " and above", s))
    if field in ("income", "parent"):
        return "Not known" if low in ("unknown", "undetermined", "") else s
    if field == "platform":
        return APP.get(low, s[:1].upper() + s[1:])
    if field == "hour":
        m = re.match(r"\d+", s)
        return int(m.group()) if m else ""
    if field == "audience":
        return re.sub(r"\b\d{10,}:\s*", "", s)
    if field == "objective":
        return OBJECTIVE.get(re.sub(r"^outcome_", "", re.sub(r"[\s-]+", "_", low)), s)
    return s


def page_name(link):
    """A link without its tags, so that one page is one row: 'https://www.site.com/book?utm_source=x' is 'site.com/book'."""
    s = re.sub(r"^https?://(www\.)?", "", link)
    if s.startswith(("play.google.com/store", "market://")):
        return "Google Play, page of the app"
    if s.startswith(("apps.apple.com", "itunes.apple.com")):
        return "App Store, page of the app"
    s = re.split(r"[?#]", s)[0].rstrip("/")
    return "Home page" if not s else s if "/" in s or "." not in s else s + ", home page"


def came_from(source):
    """Puts a GA4 source / medium in plain words. Paid traffic goes to its platform, the rest keeps its own name."""
    s = source.lower()
    src, _, med = s.partition(" / ")
    paid = bool(re.search(r"cpc|ppc|paid|cross-network|display|demand|pmax|\bads?\b", med)) or "ads" in src or "paid" in src
    meta = bool(re.search(r"facebook|instagram|\bfb\b|\big\b|meta|audience.?network|\bmsg\b", src))
    if meta:
        return "Meta Ads" if paid else "Facebook and Instagram, no ad name"
    if "google" in src and paid and "play" not in src:
        return "Google Ads"
    if src == "google" and med == "organic":
        return "Google search, unpaid"
    if "direct" in src:
        return "Typed the address, or not known"
    return "Other sources"


# ---------- files ----------

def clean_xlsx(path):
    """Meta's settings export can hold characters that no reader accepts. Drop them and read a copy in memory."""
    out = io.BytesIO()
    with zipfile.ZipFile(path) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():
            body = a.read(n)
            if n.endswith(".xml"):
                body = re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", body.decode("utf-8", "ignore")).encode("utf-8")
            b.writestr(n, body)
    out.seek(0)
    return out


def tables_in(path):
    """[(sheet name, rows)] for a CSV, TSV or Excel file."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
        except Exception:
            wb = openpyxl.load_workbook(clean_xlsx(path), data_only=True)
        return [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
    head = "\n".join(text.split("\n")[:40])
    sep = max(",\t;", key=head.count)
    return [("", [list(r) for r in csv.reader(io.StringIO(text), delimiter=sep, skipinitialspace=True)])]


def blank(r):
    return all(c is None or str(c).strip() == "" for c in r)


def note(r):
    """GA4 writes its title and dates on lines that start with # and hold nothing else. A YouTube channel can start with # too."""
    return bool(r) and str(r[0] or "").startswith("#") and blank(r[1:])


class Export:
    """One report. data() gives its rows with the common names above."""
    def __init__(self, path, sheet, head, rows, title="", period=None, totals=(), source="", kind=""):
        self.path, self.sheet, self.head, self.rows, self.title, self.period, self.totals = path, sheet, head, rows, title, period, list(totals)
        self.cols = {}
        for wanted in (DIMS, METRICS):
            for k, hs in wanted.items():
                for h in hs:
                    i = next((i for i, x in enumerate(head) if norm(x) == h), None)
                    if i is not None:
                        self.cols[k] = i
                        break
        if "landing" not in self.cols and source == "ga4" and any(norm(h).startswith("landing page") for h in head):
            self.cols["landing"] = next(i for i, h in enumerate(head) if norm(h).startswith("landing page"))
        self.source, self.kind, self._data = source, kind, None
        self.currency = next((m.group(1) for h in head if (m := re.search(r"\(([A-Z]{3})\)\s*$", str(h or "")))), None)
        cur = next((i for i, h in enumerate(head) if norm(h) in ("currency", "currency code")), None)
        if cur is not None:
            self.currency = next((str(r[cur]).strip() for r in rows if len(r) > cur and re.fullmatch(r"[A-Z]{3}", str(r[cur] or "").strip())), self.currency)

    def data(self):
        if self._data is None:
            out = []
            for r in self.rows:
                d = {"_from": self}
                for k, i in self.cols.items():
                    v = r[i] if i < len(r) else None
                    d[k] = measure(v) if k in METRICS else v if isinstance(v, (dt.date, dt.datetime)) else tidy(k, v)
                self.extend(d)
                out.append(d)
            self._data = out
        return self._data

    def extend(self, d):
        """Fields worked out from others."""
        day = None
        if "date" in d:
            v = d["date"]
            day = v.date() if isinstance(v, dt.datetime) else v if isinstance(v, dt.date) else (dates_in(v) or [None])[0]
            d["date"] = day
        elif "month" in d:
            v = d["month"]
            day = v.date() if isinstance(v, dt.datetime) else v if isinstance(v, dt.date) else (dates_in(v) or [None])[0]
        if day:
            d["month"], d["_month"] = f"{day:%b} {day.year}", (day.year, day.month)
            if "date" in d:
                d["week"], d["weekday"] = day - dt.timedelta(day.weekday()), WEEKDAYS[day.weekday()]
        for f in ("page", "landing"):
            if d.get(f):
                d["link"], d[f] = d[f], page_name(d[f])
        if self.source in ("google", "meta"):
            d["ad_platform"] = "Google Ads" if self.source == "google" else "Meta Ads"
        elif "source" in d:
            d["came_from"] = d["ad_platform"] = came_from(d["source"])
        if d.get("placement") and d.get("platform"):
            d["place"] = d["placement"] if d["platform"].lower() in d["placement"].lower() else f"{d['platform']} {d['placement'][:1].lower() + d['placement'][1:]}"
        elif "placement" in d:
            d["place"] = d["placement"]
        elif "network" in d:
            d["place"] = d["network"]
        if "ad" in self.cols or "ad_type" in self.cols:
            d["ad"] = d.get("ad") or d.get("headline") or d.get("ad_type", "")

    def fields(self):
        """Every field and metric this report can be grouped by or counted on."""
        if not self.data():
            return set(self.cols)
        return {k for d in self._data[:50] for k in d if not k.startswith("_")}

    def total(self, metric):
        return sum(d.get(metric) or 0 for d in self.data()) if metric in self.cols and metric not in NOT_ADDED else None


def find_head(rows):
    """The row with the most headings we know. Titles, dates and small charts can stand above it."""
    best, at = 1, None
    for i, r in enumerate(rows[:800]):
        if note(r) or blank(r):
            continue
        n = sum(norm(c) in KNOWN for c in r)
        if n > best:
            best, at = n, i
    if at is None:  # a list copied from the screen: title, dates, headings
        full = [i for i, r in enumerate(rows[:6]) if not blank(r) and not note(r)]
        wide = [i for i in full if sum(1 for c in rows[i] if str(c or "").strip()) > 1]
        at = wide[0] if wide else None
    return at


def read(path, source=""):
    """The reports inside one file."""
    if path.suffix.lower() == ".json":
        return tag_manager(path)
    out = []
    for sheet, rows in tables_in(path):
        at = find_head(rows)
        if at is None:
            continue
        head = [str(c).strip() if c is not None else "" for c in rows[at]]
        while head and not head[-1]:
            head.pop()
        low = {norm(h) for h in head}
        if len(low & PEOPLE) >= 1 and "changes" not in low:
            sys.exit(f"STOPPED: {path.name} looks like a list of people ({', '.join(sorted(low & PEOPLE))}). The audit never needs names, emails or phone numbers. Delete this copy.")
        above = [str(c) for r in rows[:at] for c in r if c not in (None, "")]
        period = [d for t in above for d in dates_in(t)]
        title = next((t for t in above if not t.startswith("#") and not dates_in(t)), next((t.lstrip("# ").strip() for t in above if t.startswith("#") and re.search(r"[a-z]", t)), ""))
        ga4 = any(note(r) for r in rows[:at])
        src = source_of(low, ga4) or source
        body, totals = [], []
        for r in rows[at + 1:]:
            if ga4 and (note(r) or (blank(r) and body)):
                break
            if blank(r):
                continue
            first = str(r[0] or "").strip().lower()
            if first.startswith("total:") or first in ("total", "totals", "grand total"):  # a search term can start with "total" too
                totals.append(r)
            else:
                body.append(r)
        e = Export(path, sheet, head, body, title, (min(period), max(period)) if period else None, totals, src)
        dims = [i for k, i in e.cols.items() if k in DIMS and k not in ("status", "objective", "goal", "asks_for", "params", "page", "audience")]
        if src in ("meta", "ga4") and dims:  # the account total has no name in it
            empty = [r for r in e.rows if all(i >= len(r) or str(r[i] or "").strip() == "" for i in dims) and any(number(c) is not None for c in r)]
            e.rows, e.totals = [r for r in e.rows if not any(r is q for q in empty)], e.totals + empty
        se = [i for i, h in enumerate(head) if norm(h) in ("reporting starts", "reporting ends")]
        if se:
            ds = [d for r in e.rows + e.totals for i in se if i < len(r) for d in dates_in(r[i])]
            e.period = (min(ds), max(ds)) if ds else e.period
        if "date" in e.cols and not e.period:
            ds = [d["date"] for d in e.data() if d.get("date")]
            e.period = (min(ds), max(ds)) if ds else None
        out.append(e)
        if ga4 and (s := series(path, sheet, rows, e.period)):
            out.append(s)
    return out


def source_of(low, ga4):
    if ga4 or low & {"sessions", "engaged sessions", "session source / medium", "session campaign", "event name", "active users", "key events"}:
        return "ga4"
    if low & {"ad set name", "amount spent", "campaign delivery", "reporting starts", "activity details", "ad set delivery", "included custom audiences", "url parameters"}:
        return "meta"
    if low & {"impr.", "currency code", "campaign state", "conversion action", "search term", "display url domain", "changes", "search keyword"}:
        return "google"
    return ""


def series(path, sheet, rows, period):
    """GA4 puts the day by day line of its chart above the table, with days counted from 0."""
    at = next((i for i, r in enumerate(rows) if r and norm(r[0]) == "nth day"), None)
    if at is None or not period:
        return None
    names, out = rows[at][1:], []
    for r in rows[at + 1:]:
        if note(r) or blank(r) or number(r[0]) is None:
            break
        day = period[0] + dt.timedelta(int(number(r[0])))
        out += [[day, n, number(v) or 0] for n, v in zip(names, r[1:]) if str(n or "").strip()]
    return Export(path, sheet, ["Date", "Event name", "Event count"], out, "Day by day", period, (), "ga4", "ga4_daily") if out else None


def tag_manager(path):
    """An exported container: its tags with their triggers and the IDs they carry."""
    try:
        v = json.loads(path.read_text(encoding="utf-8-sig"))["containerVersion"]
    except Exception:
        return []
    trig = {t["triggerId"]: t["name"] for t in v.get("trigger", [])}
    trig.update({"2147479553": "All pages", "2147479572": "Consent, all pages", "2147479573": "Initialization, all pages"})
    kind = {"googtag": "Google tag", "gaawe": "GA4 event", "gaawc": "GA4 tag", "awct": "Google Ads conversion", "sp": "Google Ads remarketing", "gclidw": "Google click ID keeper", "html": "Own code", "img": "Image tag", "baut": "Microsoft Ads", "ua": "Old Google Analytics"}
    ids = lambda t: ", ".join(dict.fromkeys(re.findall(r"\b(?:G-[A-Z0-9]{6,}|AW-\d{6,}|GT-[A-Z0-9]{6,}|\d{14,17})\b", json.dumps(t))))
    rows = [[t["name"], kind.get(t["type"], "Ready-made tag"), "Paused" if t.get("paused") else ", ".join(trig.get(x, x) for x in t.get("firingTriggerId", [])) or "Never, it has no trigger", ids(t), "Paused" if t.get("paused") else "Live"] for t in v.get("tag", [])]
    return [Export(path, "", ["Tag", "Type", "When it fires", "IDs in it", "Status"], rows, "Tag Manager container", None, (), "gtm", "gtm_tags")]


def kind_of(e):
    for c in C.EXPORTS:
        if c["source"] == e.source and all(f in e.cols for f in c["has"]) and not any(f in e.cols for f in c["no"]):
            return c["key"]
    return ""


def load(work):
    """Every report in WORK/exports, with its kind."""
    work, out = Path(work), []
    f = work / "brief.json"
    brief = K.read_json(f, "brief.json") if f.exists() else {}
    named, last = brief.get("files", {}), brief_dates(brief, "year")[1] if brief.get("year") else dt.date.today()
    for p in sorted((work / "exports").rglob("*")):
        if p.suffix.lower() not in (".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".json") or p.name.startswith(("~$", "_", ".")):
            continue
        folder = next((s for s in C.SOURCES if s in [x.lower() for x in p.relative_to(work).parts[:-1]]), "")
        for e in read(p, folder):
            e.source = e.source or folder
            fixed = next((k for part, k in named.items() if part.lower() in p.name.lower()), "")
            if fixed and not e.kind:
                e.kind, e.source, e._data = fixed, fixed.split("_")[0], None
            e.kind = e.kind or kind_of(e)
            if e.kind.endswith("_changes") and not e.period:
                at = next((i for i, h in enumerate(e.head) if norm(h).startswith("date")), None)
                days = [d for r in e.rows if at is not None and at < len(r) and (d := day_of(r[at], last))]
                e.period = (min(days), max(days)) if days else None
            out.append(e)
    return out


def brief_dates(brief, which):
    v = brief.get(which) or []
    if len(v) != 2:
        sys.exit(f'brief.json: "{which}" needs a first and a last date, like ["2026-10-01", "2026-12-31"].')
    try:
        return dt.date.fromisoformat(v[0]), dt.date.fromisoformat(v[1])
    except ValueError:
        sys.exit(f'brief.json: "{which}" has a date that is not written as 2026-10-01.')


def covers(e, dates):
    """0: the report fits these dates. 1: nearly, a few days are missing. 2: it is for other dates. 3: it has no dates."""
    a, b = dates
    if not e.period:
        return 3
    first, last = e.period
    off = lambda x, y: abs((x - y).days)
    if "date" in e.cols:  # days can be cut to size, so a longer report fits too
        return 0 if (first - a).days <= 1 and (b - last).days <= 1 else 1 if (first - a).days <= 7 and (b - last).days <= 7 else 2
    if "month" in e.cols:
        return (0 if a.day == 1 else 1) if (first - a).days <= 31 and (b - last).days <= 7 else 2
    return 0 if off(first, a) <= 1 and off(last, b) <= 1 else 1 if off(first, a) <= 7 and off(last, b) <= 7 else 2


def usable(e, brief, dates):
    """The same as covers(), but a report for the whole year may start later, with the first ad of that platform."""
    c = covers(e, dates)
    if c == 2 and dates == brief_dates(brief, "year") and (brief_dates(brief, "focus")[0] - e.period[0]).days >= 30 and abs((dates[1] - e.period[1]).days) <= 7:
        return 1
    return c


def main():
    work = Path(sys.argv[1])
    brief = K.read_json(work / "brief.json", "brief.json. Run start.py first")
    n, es = K.Numbers(brief.get("currency", "INR")), load(work)
    if "--columns" in sys.argv:
        part = sys.argv[sys.argv.index("--columns") + 1].lower()
        for e in es:
            if part in e.path.name.lower():
                print(f"{e.path.name} [{e.kind or 'not recognised'}]\n  columns: {' | '.join(e.head)}\n  known as: {', '.join(sorted(e.fields()))}")
                for r in e.rows[:3]:
                    print("   ", " | ".join(str(c)[:40] for c in r))
        return
    if not es:
        sys.exit(f"No exports yet. Put the files in {work / 'exports'}, in the folder of their platform.")
    focus, year = brief_dates(brief, "focus"), brief_dates(brief, "year")
    print(f"{'WHAT IT IS':<30}{'FILE':<40}{'DATES':<28}{'ROWS':>7}{'SPEND':>14}{'RESULTS':>10}")
    for e in sorted(es, key=lambda e: (e.source, e.kind == "", e.kind, e.path.name)):
        what = C.BY_KEY[e.kind]["tab"] if e.kind in C.BY_KEY else "NOT RECOGNISED"
        s, r = e.total("spend"), e.total("results")
        r = "mixed" if len({d.get("asks_for") for d in e.data()} - {None, ""}) > 1 and e.source == "meta" and r else n.say(r) if r is not None else ""
        print(f"{what:<30}{e.path.name[:38]:<40}{say_dates(e):<28}{len(e.rows):>7,}{n.say(s, 'money') if s is not None else '':>14}{r:>10}")
    print()
    for src in ("google", "meta"):  # does every report add up to the account?
        for name, dates in (("last three months", focus), ("whole year", year)):
            base = [e for e in es if e.kind in (f"{src}_daily", f"{src}_campaigns", f"{src}_ads") and "spend" in e.cols and usable(e, brief, dates) < 2]
            if not base:
                continue
            total = max(money(e, dates) for e in base)
            print(f"{C.SOURCES[src]}, {name}: {n.say(total, 'money')} spent.")
            for e in es:
                if e.source == src and "spend" in e.cols and usable(e, brief, dates) < 2 and total and abs(money(e, dates) / total - 1) > .01 and e.kind not in ("google_assets", "google_goals"):
                    print(f"   {e.path.name}: {n.say(money(e, dates), 'money')}, which is {money(e, dates) / total:.0%}. {C.LEAVES.get(e.kind, 'Find out what is left out before you use it')}.")
    say_counts(es, brief, n)
    other = {}
    for e in es:
        if e.kind in C.BY_KEY and C.BY_KEY[e.kind]["dates"] != C.NOW and "changes" not in e.kind and not any(q.kind == e.kind and covers(q, focus) < 2 for q in es):
            other.setdefault(say_period(e.period) or "no dates", []).append(e.path.name)
    for p, files in other.items():
        print(f"\nCHECK DATES. The audit looks at {say_period(focus)}, and these {len(files)} files have {p}. Use them for the whole year only, or ask for them again:\n   {', '.join(files)}")
    got = {e.kind for e in es if e.rows}
    miss = [c for c in C.needed(brief["have"]) if c["key"] not in got and C.COVERED.get(c["key"]) not in got]
    for need in (C.MUST, C.CASE):
        part = [c for c in miss if c["need"] == need]
        if part:
            print(f"\nSTILL MISSING, {need.lower()}:")
            for c in part:
                print(f"   {c['tab']}: {c['what']}. {c['where']}" + (f" (only when {c['when']})" if c["when"] else ""))
    if part := [c["tab"] for c in miss if c["need"] == C.GOOD]:
        print(f"\nALSO USEFUL, if it is easy to get: {', '.join(part)}.")


def amount(e, metric, dates):
    """The sum of one column in these dates. A report without days counts as a whole."""
    a, b = dates
    dated = "date" in e.cols
    return sum(v for d in e.data() if isinstance(v := d.get(metric), (int, float)) and (not dated or (d["date"] and a <= d["date"] <= b)))


def money(e, dates):
    return amount(e, "spend", dates)


COUNTS = {"results": "Results", "purchases": "Purchases", "leads": "Leads", "signups": "Registrations", "installs": "App installs"}
BEHIND = {"google_conversions": "action", "ga4_events": "event", "meta_campaigns": "asks_for", "meta_adsets": "asks_for", "meta_ads": "asks_for"}


def counts(es, src, dates):
    """What a platform can count in these dates, {column: total}, and what stands behind its results, {name: total}."""
    got, made = {}, {}
    for e in es:
        if e.source != src or covers(e, dates) >= 2:
            continue
        if e.kind in [f"{src}_{k}" for k in ("daily", "campaigns", "adsets", "ads", "sources")]:
            for m in COUNTS:
                if m in e.cols and (v := amount(e, m, dates)):
                    got[m] = max(got.get(m, 0), v)
        if (f := BEHIND.get(e.kind)) in e.cols and "results" in e.cols:
            part = {}
            for d in e.data():
                if d.get(f) and isinstance(v := d.get("results"), (int, float)) and v:
                    name = re.sub(r"^\w+:|offsite_conversion\.fb_pixel_|omni_", "", str(d[f])).replace("_", " ").strip() if src == "meta" else d[f]
                    part[name] = part.get(name, 0) + v
            if sum(part.values()) > sum(made.values()):
                made = part
    return got, made


def say_counts(es, brief, n):
    """The first question of every audit: what is a result here?"""
    word, spans = (brief.get("result") or ["result"])[0], (brief_dates(brief, "focus"), brief_dates(brief, "year"))
    sources = [s for s in ("google", "meta", "ga4") if any(e.source == s and e.rows for e in es)]
    if sources:
        print("\nWHAT EACH ONE COUNTS")
    for src in sources:
        both, name = [counts(es, src, d) for d in spans], C.SOURCES[src].split(" (")[0]
        got, when = next(((g, d) for (g, _), d in zip(both, spans) if g), ({}, spans[0]))
        made = next((m for _, m in both if m), {})
        mixed, use = src == "meta" and len(made) > 1, brief.get("count", {}).get(src, "results")
        said = [f"{COUNTS[m]} {n.say(v)}" for m, v in got.items() if not (mixed and m == "results")]
        print(f"  {name}, {say_period(when)}: " + (", ".join(said) if said else "no column that holds one kind of result") + ".")
        if made:
            print(f"     {'Its column Results mixes' if mixed else 'Results are made of'}: " + ", ".join(f"{k} {n.say(v)}" for k, v in sorted(made.items(), key=lambda q: -q[1])[:6]) + "." + (f" Say which of them is the real {word}." if len(made) > 1 and not mixed else ""))
        rest = [m for m, v in got.items() if m != "results" and v >= 30]
        if use in got and got[use] >= 30 and not (mixed and use == "results"):
            print(f"     brief.json counts \"{use}\" here.")
        elif rest:
            print(f"     brief.json counts \"{use}\" here, and that {'mixes different things' if mixed and use == 'results' else 'is not in these files, or hardly'}. Set \"count\" to " + " or ".join(f'{{"{src}": "{m}"}}' for m in rest) + ".")
        else:
            print(f"     Nothing here can be judged by. Ask for {dict(google='Conversions', meta='Purchases, Leads or Registrations, each as a column of its own', ga4='the key event that is the real result')[src]}. If it can't be had, judge by clicks and page opens, and write that {name} can't see the {word} yet.")
    if sources:
        print(f"  Before the draft, find out what each number really is: a tap, an opened form, or the finished {word}. If it is not the finished {word}, give it its own name in \"count_name\".")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main()
