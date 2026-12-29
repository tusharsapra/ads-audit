"""Turns the short table descriptions in sheet.json into finished tables, straight from the exports, so no number is typed by hand.

    python tables.py WORK "Tab name"     prints every table of one tab as text, to read it before writing its insight
    python tables.py WORK --try FILE     prints the table, or list of tables, described in a small JSON file, to test an idea

The format is explained in references/sheet.md.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import book as B
import exports as X
import kit as K

FIRST = {  # field: heading of the first column and its width
    "campaign": ("Campaign", 34), "group": ("Ad set", 32), "ad": ("Ad", 38), "ad_platform": ("Platform", 18), "came_from": ("Source", 32), "source": ("Source", 30), "campaign_type": ("Type of campaign", 24),
    "objective": ("Goal of the campaign", 26), "asks_for": ("What is counted", 30), "goal": ("What the ad set asks for", 28), "month": ("Month", 14), "week": ("Week from", 13), "date": ("Date", 13), "weekday": ("Day", 14), "hour": ("Hour", 14),
    "network": ("Place", 28), "channel": ("Channel", 24), "place": ("Place", 32), "placement": ("Place", 34), "placement_type": ("Kind of place", 24), "platform": ("Platform", 20), "device": ("Device", 20),
    "age": ("Age", 15), "gender": ("Gender", 15), "income": ("Income, by Google's estimate", 22), "parent": ("Parental status", 20), "region": ("State or region", 24), "city": ("City", 22), "location": ("Place chosen", 30),
    "term": ("Search", 36), "keyword": ("Keyword", 34), "match_type": ("Match type", 16), "domain": ("Website", 28), "asset": ("Line, picture or video", 48), "asset_type": ("Kind", 20), "asset_group": ("Asset group", 28), "topic": ("Topic", 28), "product": ("Product", 40),
    "page": ("Page", 44), "landing": ("First page", 44), "event": ("Event", 28), "action": ("Action counted", 40), "audience": ("Audience", 34), "tag": ("Tag", 34), "priority": ("Who saw the ads", 22), "status": ("Status", 12),
}
ADD = {  # metric: heading, format, width
    "spend": ("Spend", "money", 13), "impressions": ("Times shown", "num", 13), "clicks": ("Clicks", "num", 11), "interactions": ("Clicks and views", "num", 12), "page_opens": ("Page opens", "num", 12),
    "results": ("{Results}", "num", 12), "all_results": ("All actions counted", "num", 12), "value": ("Sales value", "money", 14), "purchases": ("Purchases", "num", 12), "leads": ("Leads", "num", 10), "signups": ("Sign-ups", "num", 11),
    "installs": ("Installs", "num", 11), "engagements": ("Likes, comments, shares", "num", 13), "video_3s": ("Watched 3 seconds", "num", 12), "video_end": ("Watched to the end", "num", 12), "reach": ("People reached", "num", 12),
    "sessions": ("Visits", "num", 11), "engaged": ("Visits where people stayed", "num", 14), "people": ("People", "num", 11), "new_people": ("New people", "num", 11), "views": ("Page views", "num", 11), "events": ("Times counted", "num", 12),
    "seconds": ("Average time, seconds", "num", 12), "budget": ("Budget a day", "money", 12), "quality": ("Quality score", "num", 10), "impression_share": ("How often it showed", "pct", 13),
}
WORKED = {  # name: heading, format, how
    "share": ("Share of spend", "pct", dict(share="spend")), "results_share": ("Share of {results}", "pct", dict(share="results")), "visits_share": ("Share of visits", "pct", dict(share="sessions")),
    "cost_per_result": ("Cost per {result}", "auto", dict(ratio=("spend", "results"))), "cpc": ("Cost per click", "auto", dict(ratio=("spend", "clicks"))), "cpm": ("Cost for 1,000 views", "auto", dict(ratio=("spend", "impressions", 1000))),
    "ctr": ("Clicks per 100 views", "dec2", dict(ratio=("clicks", "impressions", 100))), "result_rate": ("{Results} per 100 clicks", "dec", dict(ratio=("results", "clicks", 100))),
    "page_open_rate": ("Clicks that open the page", "pct", dict(ratio=("page_opens", "clicks"))), "cost_per_page_open": ("Cost per page open", "auto", dict(ratio=("spend", "page_opens"))),
    "roas": ("Sales for each {one} spent", "dec2", dict(ratio=("value", "spend"))), "average_order": ("Average sale", "auto", dict(ratio=("value", "results"))),
    "per_visit": ("{Results} per 100 visits", "dec", dict(ratio=("results", "sessions", 100))), "stayed": ("Of 100 visits, stayed", "dec", dict(ratio=("engaged", "sessions", 100))),
}
NATURAL = {"month", "week", "date", "weekday", "hour", "age", "income"}
PERIOD = {"focus": "Last three months"}
BLANK = {"audience": "No saved audience"}


class Missing(Exception):
    pass


class Context:
    """The brief, the exports and the clean names of one audit."""
    def __init__(self, work, sheet=None):
        self.work = Path(work)
        self.brief = K.read_json(self.work / "brief.json", "brief.json. Run start.py first")
        self.n = K.Numbers(self.brief.get("currency", "INR"))
        self.exports = X.load(self.work)
        self.count = {"google": "results", "meta": "results", "ga4": "results", **self.brief.get("count", {})}
        put = lambda one, many: {"result": one, "results": many, "Result": one[:1].upper() + one[1:], "Results": many[:1].upper() + many[1:], "one": f"{self.n.symbol}1"}
        self.words = put(*(self.brief.get("result") or ["result", "results"]))
        self.own = {s: put(*w) for s, w in (self.brief.get("count_name") or {}).items() if w}  # Meta may count opened forms and not bookings
        self.names = (sheet or {}).get("names", {})
        self.focus, self.year = X.brief_dates(self.brief, "focus"), X.brief_dates(self.brief, "year")
        p = self.brief.get("priority") or {}
        self.priority = p if p.get("field") else None
        for e in self.exports:
            if self.priority and self.priority["field"] in e.fields():
                yes = {str(v).lower() for v in self.priority["values"]}
                for d in e.data():
                    v = str(d.get(self.priority["field"], "")).lower()
                    d["priority"] = self.priority["name"] if v in yes else "Not known" if v == "not known" else self.priority.get("others", "Everyone else")
        self.notes, self.used, self.draft = [], [], False  # a draft keeps its empty columns, so that they can be filled in

    def say(self, text, source=None):
        """Puts the brand's own words in: {result}, {results}, {Results}."""
        words = self.own.get(source, self.words)
        return re.sub(r"\{(\w+)\}", lambda m: words.get(m.group(1), m.group(0)), text)

    def dates(self, which):
        if which in ("focus", "year"):
            return getattr(self, which)
        try:
            return dt.date.fromisoformat(which[0]), dt.date.fromisoformat(which[1])
        except Exception:
            sys.exit(f'"dates" must be "focus", "year" or two dates like ["2026-10-01", "2026-10-31"], not {which}.')

    def val(self, d, metric):
        return d.get(self.count.get(d["_from"].source, "results") if metric == "results" else metric)

    def has(self, kind, *fields, dates=None):
        return any(e.kind == kind and set(fields) <= e.fields() and e.rows and (dates is None or X.usable(e, self.brief, dates) < 2) for e in self.exports)

    def pick(self, kind, fields, metrics, dates, file=""):
        """The report of this kind that holds these fields, for these dates."""
        best, why = None, []
        for e in self.exports:
            if e.kind != kind or not e.rows or (file and file.lower() not in e.path.name.lower()):
                continue
            f = e.fields()
            gone = [x for x in fields if x not in f]
            if gone:
                why.append(f"{e.path.name} has no {', '.join(gone)}")
                continue
            want = [self.count.get(e.source, "results") if m == "results" else m for m in metrics]
            c = X.usable(e, self.brief, dates)
            rank = (c >= 2, sum(m not in f for m in want), c, -(e.total("spend") or 0), -len(e.rows))
            if best is None or rank < best[0]:
                best = (rank, e, c)
        if not best:
            raise Missing(f"no {kind} report" + (f" with '{file}' in its name" if file else "") + (f" ({'; '.join(why)})" if why else ""))
        _, e, c = best
        if c >= 2:
            self.warn(f"{e.path.name} covers {X.say_period(e.period) or 'unknown dates'}, and the table asks for {X.say_period(dates)}")
        p = e.period
        self.used.append((e.source, (max(p[0], dates[0]), min(p[1], dates[1])) if p and ("date" in e.cols or "month" in e.cols) else p))
        return e

    def warn(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def rows(self, kinds, fields, metrics, dates, file="", where=None, quiet=False):
        """Rows of one or more reports, cut to the dates and filters. quiet: only names are read, so dates do not matter."""
        out, (a, b), before = [], dates, (list(self.notes), list(self.used))
        for kind in [kinds] if isinstance(kinds, str) else kinds:
            e = self.pick(kind, fields, metrics, dates, file)
            if quiet:
                self.notes, self.used = list(before[0]), list(before[1])
            for d in e.data():
                if "date" in e.cols:
                    if not d["date"] or not a <= d["date"] <= b:
                        continue
                elif "month" in e.cols and d.get("_month") and not a <= dt.date(*d["_month"], 1) <= b:
                    continue
                if all(self.fits(d, f, v) for f, v in (where or {}).items()):
                    out.append(d)
        return out

    def fits(self, d, field, values):
        if field not in d:
            return False
        v = str(d[field]).lower()
        return any(str(x).lower() in (v, self.name(d[field]).lower()) for x in (values if isinstance(values, list) else [values]))

    def name(self, v):
        return self.names.get(str(v), str(v))


def order_of(field, v):
    """Natural order for dates, ages, days and incomes."""
    s = str(v)
    if field == "weekday" and s in X.WEEKDAYS:
        return X.WEEKDAYS.index(s)
    if field == "income":
        return 999 if s == "Not known" else 900 if s.lower().startswith("lower") else 0 if s.lower().startswith("top") else int((re.findall(r"\d+", s) or [950])[0])
    if field == "age":
        return 999 if s == "Not known" else int((re.findall(r"\d+", s) or [0])[0])
    return v


class Grouping:
    """Which row of the table an export row belongs to."""
    def __init__(self, ctx, fields, groups=None, match=None, other="Others"):
        self.ctx, self.fields, self.match, self.other = ctx, fields, match, other
        self.groups = {str(v).lower(): g for g, vs in (groups or {}).items() for v in vs} if groups else None

    def key(self, d):
        """(order, label), or None when the row is left out."""
        raw = [d.get(f, "") for f in self.fields]
        name = " | ".join(self.ctx.name(v) for v in raw if str(v) != "")
        if self.groups is not None:
            text = " | ".join(str(v) for v in raw).lower()
            g = self.groups.get(text) or self.groups.get(name.lower()) or self.other
            return (list(self.groups.values()).index(g) if g in self.groups.values() else 999, g) if g else None
        if self.match:
            text = f"{' | '.join(str(v) for v in raw)} {name}".lower()
            for i, (g, words) in enumerate(self.match.items()):
                if any(w.lower() in text for w in words):
                    return i, g
            return (999, self.other) if self.other else None
        f, v = self.fields[0], raw[0]
        if v in ("", None):
            return (9999, BLANK.get(f, "Not known")) if f not in ("month", "week", "date") else None
        if f == "month":
            return d["_month"], str(v)
        if f in ("week", "date"):
            return v, X.say_date(v)
        if f == "hour":
            return v, f"{v:02d}:00"
        if f in NATURAL:
            return order_of(f, v), name
        return 0, name


def as_list(v):
    return v if isinstance(v, list) else [v]


def source_of(kinds):
    """The one platform behind a table or column, or None when there are several."""
    s = {k.split("_")[0] for k in as_list(kinds)}
    return s.pop() if len(s) == 1 else None


def counted(spec, ctx):
    """A table counted from the exports."""
    by, dates = as_list(spec["by"]), ctx.dates(spec.get("dates", "focus"))
    grouping = Grouping(ctx, by, spec.get("groups"), spec.get("match"), spec.get("other", "Others"))
    where, cols, heads, src = spec.get("where") or {}, [], {}, source_of(spec["from"])
    counts = src  # whose results these are, for the word in the heading
    want = [c for c in spec["columns"] if isinstance(c, str) and c in ADD] + [c["metric"] for c in spec["columns"] if isinstance(c, dict) and "metric" in c and "from" not in c]
    base = ctx.rows(spec["from"], by + list(where), want, dates, spec.get("file", ""), where)
    keys = {}
    for d in base:
        k = grouping.key(d)
        if k:
            keys.setdefault(k[1], k[0])

    def rows_for(c):
        if not ({"from", "dates", "where", "file"} & set(c)):
            return base
        kind, own = c.get("from", spec["from"]), c["where"] if "where" in c else None
        when = ctx.dates(c["dates"]) if "dates" in c else dates
        test = own if own is not None else where
        got = ctx.rows(kind, by + list(test) if own is not None else by, [c.get("metric", "")], when, c.get("file", "" if "from" in c else spec.get("file", "")), test if own is not None else None)
        if own is None:
            for f, v in where.items():
                if got and f not in got[0] and f not in by:
                    sys.exit(f"Column '{c.get('head', c.get('metric'))}': its report has no '{f}', so the table's filter can't be used on it. Give the column its own \"where\", or {{}} for no filter.")
                got = [d for d in got if f not in d or ctx.fits(d, f, v)]
        return got

    def add_up(rows, metric, split=None):
        """{row label: sum}, or {row label: {split label: sum}}"""
        out = {}
        for d in rows:
            k, v = grouping.key(d), ctx.val(d, metric)
            if not k or v is None:
                continue
            at = out.setdefault(k[1], {}) if split else out
            s = split.key(d) if split else k
            if not s:
                continue
            if metric in X.NOT_ADDED and s[1] in at:
                at[s[1]] = None if at[s[1]] != v else v  # two different numbers that can't be added
            elif at.get(s[1], 0) is not None:
                at[s[1]] = v if metric in X.NOT_ADDED else at.get(s[1], 0) + v
        return out

    for c in spec["columns"]:  # first the columns that hold data
        c = {"metric": c} if isinstance(c, str) and c in ADD else {"worked": c} if isinstance(c, str) else dict(c)
        if "worked" in c and c["worked"] not in WORKED:
            sys.exit(f"Table '{spec.get('title', '')}': no column called '{c['worked']}'. Use one of: {', '.join([*ADD, *WORKED])}.")
        if "split" in c:
            split = Grouping(ctx, as_list(c["split"]), c.get("groups"), c.get("match"), c.get("other", "Others"))
            rows = rows_for(c)
            if rows and as_list(c["split"])[0] not in rows[0]:
                sys.exit(f"Table '{spec.get('title', '')}': the report has no '{c['split']}' to split by.")
            got = add_up(rows, c["metric"], split)
            seen = {}
            for d in rows:
                if s := split.key(d):
                    seen.setdefault(s[1], s[0])
            names = c.get("order") or sorted(seen, key=lambda q: (str(type(seen[q])), seen[q], q))
            _, fmt, w = ADD[c["metric"]]
            for q in names:
                head = c["head"].replace("{}", q) if c.get("head") else q
                cols.append((B.Col(head, c.get("w", w), c.get("fmt", fmt)), {k: v.get(q, 0 if fmt in ("money", "num") else None) for k, v in got.items()}))
            if c.get("add"):
                col = B.Col(c["add"], c.get("w", w), c.get("fmt", fmt), add=[x[0].head for x in cols[-len(names):]])
                cols.append((col, None))
                heads.setdefault(c["metric"], c["add"])
            elif len(names) == 1:  # one platform only: this column is the whole
                heads.setdefault(c["metric"], cols[-1][0].head)
        elif "metric" in c:
            if c["metric"] not in ADD:
                sys.exit(f"Table '{spec.get('title', '')}': no metric called '{c['metric']}'. Use one of: {', '.join(ADD)}.")
            head, fmt, w = ADD[c["metric"]]
            whose = source_of(c.get("from", spec["from"]))
            counts = whose if c["metric"] == "results" and "results" not in heads else counts
            head = ctx.say(c.get("head") or head, whose)
            got = add_up(rows_for(c), c["metric"])
            if "blank" in c:
                got = {k: got.get(k, c["blank"]) for k in keys}
            cols.append((B.Col(head, c.get("w", w), c.get("fmt", fmt), total="none" if c["metric"] in X.NOT_ADDED else "sum"), got))
            heads.setdefault(c["metric"], head)
        elif "rate" in c:  # clicks per 100 views of women only, for example
            top, below, *times = c["rate"]
            rows = rows_for(c)
            a, b = add_up(rows, top), add_up(rows, below)
            cols.append((B.Col(ctx.say(c["head"], src), c.get("w", 12), c.get("fmt", "dec2"), total="none"), {k: a.get(k, 0) * (times[0] if times else 1) / v for k, v in b.items() if v}))
        elif "count" in c:  # "days" with spend, or the "first" or "last" of them
            seen = {}
            for d in rows_for(c):
                if (k := grouping.key(d)) and d.get("date") and (d.get("spend") or 0) > 0:
                    seen.setdefault(k[1], set()).add(d["date"])
            how = c["count"]
            col = B.Col(c.get("head") or {"days": "Days with ads", "first": "First day", "last": "Last day"}[how], c.get("w", 13 if how == "days" else 15), "num" if how == "days" else "text", total="none")
            cols.append((col, {k: len(v) if how == "days" else X.say_date(min(v) if how == "first" else max(v), True) for k, v in seen.items()}))
        elif "text" in c:
            if any(str(v).strip() for v in c["text"].values()):
                cols.append((B.Col(c["head"], c.get("w"), "text"), {k: ctx.say(v) for k, v in c["text"].items()}))
            else:
                ctx.warn(f"'{spec.get('title', '')}': the column '{c['head']}' is empty, so it is left out")
        elif "field" in c:
            got = {}
            rows = ctx.rows(c.get("from", spec["from"]), by + [c["field"]], [], ctx.dates(c.get("dates", spec.get("dates", "focus"))), c.get("file", ""), quiet=True)
            for d in rows:
                if (k := grouping.key(d)) and d[c["field"]] != "":
                    got.setdefault(k[1], dict())[ctx.name(d[c["field"]])] = 1
            name, w = FIRST.get(c["field"], (c["field"].capitalize(), 14))
            cols.append((B.Col(c.get("head") or name, c.get("w", max(14, min(w, 26))), "text"), {k: ", ".join(v) if len(v) < 4 else f"{len(v)} kinds" for k, v in got.items()}))
        else:
            cols.append((c, None))
    done = []
    for c, got in cols:  # then the ones worked out from them
        if isinstance(c, B.Col):
            done.append((c, got))
            continue
        if "worked" in c:
            head, fmt, how = WORKED[c["worked"]]
            (kind, parts), = how.items()
            gone = [p for p in ([parts] if kind == "share" else parts[:2]) if p not in heads]
            if gone:
                sys.exit(f"Table '{spec.get('title', '')}': '{c['worked']}' needs the column '{gone[0]}' in the same table.")
            how = {"share": heads[parts]} if kind == "share" else {"ratio": [heads[parts[0]], heads[parts[1]], *parts[2:]]}
            c = dict(head=ctx.say(head, counts), fmt=fmt, **how)
        done.append((typed_col(c, ctx, counts), None))
    names = sorted(keys, key=lambda k: (str(type(keys[k])), keys[k], k))
    sort = spec.get("sort")

    def held(head):
        """The numbers of a column, also of one that adds others."""
        c, got = next(((c, g) for c, g in done if c.head == head), (None, None))
        if c and c.add:
            parts = [held(h) or {} for h in c.add]
            return {k: sum(p.get(k) or 0 for p in parts) for k in keys}
        return got

    if sort != "key" and not (by[0] in NATURAL and sort is None):
        first = heads.get(sort) if sort else next((c.head for c, got in done if got is not None and c.fmt != "text"), None)
        got = held(first or ctx.say(sort or ""))
        if sort and got is None:
            sys.exit(f"Table '{spec.get('title', '')}': can't sort by '{sort}', which is not a column here.")
        if got:
            names.sort(key=lambda k: -(got.get(k) if B.is_num(got.get(k)) else 0))
        if (spec.get("groups") or spec.get("match")) and sort is None and by[0] in ("region", "city", "location", "hour"):
            names.sort(key=lambda k: keys[k])  # groups you named keep your order
    last = grouping.other if (spec.get("groups") or spec.get("match")) else None
    end = (last, "Not known", *BLANK.values())
    names = [k for k in names if k not in end] + [k for k in names if k in end]
    for metric, (low, high) in (spec.get("having") or {}).items():  # only rows with no results, for example
        got = held(heads.get(metric))
        if got is None:
            sys.exit(f"Table '{spec.get('title', '')}': \"having\" uses '{metric}', which is not a column here.")
        names = [k for k in names if low <= (got.get(k) or 0) <= high]
    if spec.get("order"):
        names = [k for k in spec["order"] if k in keys] + [k for k in names if k not in spec["order"]]
    rest = []
    if spec.get("top") and len(names) > spec["top"] + 1:
        names, rest = names[:spec["top"]], names[spec["top"]:]
    head, w = FIRST.get(by[0], (by[0].capitalize(), 26))
    if by[0] == "group" and "google" in str(spec["from"]):
        head = "Ad group"
    lead = B.Col(spec.get("head") or head, spec.get("w", w), "text")
    inputs = [(c, g) for c, g in done if not c.calc]
    rows = [[k, *(g.get(k) for _, g in inputs)] for k in names]
    if rest and spec.get("rest") is not False:
        def rest_of(c, g):
            v = [g.get(k) for k in rest if B.is_num(g.get(k))]
            return sum(v) if v and c.fmt != "text" and c.total == "sum" else None
        rows.append([(spec.get("rest") or "All others ({n})").replace("{n}", str(len(rest))), *(rest_of(c, g) for c, g in inputs)])
    table = finish(spec, ctx, [lead] + [c for c, _ in done], rows, heads, counts)
    if spec.get("rest") is False and rest and any(c.share for c in table.cols):
        ctx.warn(f"'{spec.get('title', '')}' leaves out {len(rest)} rows, so its shares are of the rows shown and not of everything")
    return table


def typed_col(c, ctx, src=None):
    if isinstance(c, str):
        return B.Col(ctx.say(c, src))
    fill = lambda v: ctx.say(v, src) if isinstance(v, str) else [fill(x) for x in v] if isinstance(v, list) else v
    known = {k: fill(c[k]) for k in ("head", "w", "fmt", "share", "ratio", "add", "prev", "total", "align", "bold") if k in c}
    if "head" not in known:
        sys.exit(f"A column has no heading: {c}")
    return B.Col(**known)


def finish(spec, ctx, cols, rows, heads, src=None):
    """Pictures, total row, charts and money formats, the same for counted and typed tables."""
    pics = None
    if spec.get("pictures"):
        named = spec["pictures"]
        find = lambda p: str(p if Path(p).is_absolute() else ctx.work / p) if p else None
        pics = [find(p) for p in named] if isinstance(named, list) else [find(named.get(str(r[0]))) for r in rows]
        cols, rows = [B.Col("Picture", 13, "text"), *cols], [["", *r] for r in rows]
    auto = [c for c in cols if c.fmt == "auto"]
    for c in auto:
        c.fmt = "money"
    adds = [c for c in cols if c.fmt != "text" and c.total == "sum"]
    total = spec.get("total", "Total" if "from" in spec and len(rows) > 1 and adds else None) or None
    if any(c.share for c in cols) and not total:
        total = "Total"
    t = B.Table(ctx.say(spec.get("title") or "", src), cols, rows, total, ctx.say(spec.get("note") or "", src), (), pics, spec.get("picture_height", 84), spec.get("page_break", False))
    for c in auto:  # small unit costs need two decimals
        seen = sorted(v[c.head] for v in t.values if B.is_num(v.get(c.head)) and v[c.head])
        typical = t.sums[c.head] if B.is_num(t.sums.get(c.head)) else seen[len(seen) // 2] if seen else 0
        c.fmt = "money2" if 0 < typical < 20 else "money"
    by_head = {c.head: c for c in cols}
    for s in spec.get("charts") or []:
        series = [heads.get(m, ctx.say(WORKED[m][0] if m in WORKED else m, src)) for m in as_list(s["series"])]
        cat = s.get("cat") or cols[1 if pics is not None else 0].head
        shown = s.get("rows") or (len(rows) if s["kind"] == "line" else min(len(rows), 12))
        fmt = s.get("fmt") or (by_head[series[0]].fmt if series[0] in by_head else "num")
        t.charts.append(B.chart(s["kind"], ctx.say(s["title"], src), cat, series, fmt, shown, s.get("skip", 0), s.get("labels", True), s.get("height", 235), s.get("wide", False), s.get("marks")))
    return t


def totals(spec, ctx):
    """One number for each line, for the last three months and the whole year. Used on the first tab."""
    year = f"Whole of {ctx.year[1].year}" if ctx.year[0].year == ctx.year[1].year else "Whole period"
    rows = []
    for line in spec["totals"]:
        row = [ctx.say(line["name"], source_of(line["from"]))]
        for dates in (ctx.focus, ctx.year):
            try:
                if any(X.usable(ctx.pick(k, list(line.get("where") or {}), [line["metric"]], dates, line.get("file", "")), ctx.brief, dates) >= 2 for k in as_list(line["from"])):
                    raise Missing("other dates")
                got = [ctx.val(d, line["metric"]) for d in ctx.rows(line["from"], list(line.get("where") or {}), [line["metric"]], dates, line.get("file", ""), line.get("where"))]
                got = [v for v in got if v is not None]
                row.append({"v": sum(got), "f": ADD[line["metric"]][1]} if got else "Not in the reports")
            except Missing:
                row.append("Not in the reports")
        rows.append(row)
    return finish(spec, ctx, [B.Col("What", 44), B.Col(PERIOD["focus"], 22, "num"), B.Col(year, 22, "num")], rows, {})


def typed(spec, ctx):
    """A table written by hand. A row nobody has answered is left out: "answer" says which cell must be filled, or any cell after the first."""
    cols = [typed_col(c, ctx) for c in spec["columns"]]
    fill = lambda v: ctx.say(v) if isinstance(v, str) else v
    full, need = lambda v: str(v if v is not None else "").strip() != "", spec.get("answer")
    rows = [r for r in spec["rows"] if (full(r[need]) if need is not None else len(r) < 2 or any(map(full, r[1:])))]
    if len(rows) < len(spec["rows"]):
        ctx.warn(f"'{spec.get('title') or 'a typed table'}': {len(spec['rows']) - len(rows)} rows have no answer yet, so they are left out: " + "; ".join(str(r[0]) for r in spec["rows"] if r not in rows)[:200])
    if spec.get("number"):  # 1, 2, 3 in the first column
        rows = [[i, *r[1:]] for i, r in enumerate(rows, 1)]
    if rows and not ctx.draft:  # a heading with nothing under it looks unfinished
        inputs = [c for c in cols if not c.calc]
        gone = [i for i in range(1, len(inputs)) if not any(i < len(r) and full(r[i]) for r in rows)]
        for i in gone:
            ctx.warn(f"'{spec.get('title') or 'a typed table'}': the column '{inputs[i].head}' is empty, so it is left out")
        cols = [c for c in cols if not any(c is inputs[i] for i in gone)]
        rows = [[v for i, v in enumerate(r) if i not in gone] for r in rows]
    return finish(spec, ctx, cols, [[fill(v) for v in r] for r in rows], {})


def resolve(spec, ctx):
    if "from" in spec:
        return counted(spec, ctx)
    if "totals" in spec:
        return totals(spec, ctx)
    if "columns" in spec and "rows" in spec:
        return typed(spec, ctx)
    sys.exit(f"Table '{spec.get('title', '')}' needs either \"from\" with \"by\" and \"columns\", or \"columns\" with \"rows\".")


def show(t, n, most=14):
    """The table as text."""
    cut = lambda s, w: s if len(s) <= w else s[:w - 1] + "…"
    heads = [c.head for c in t.cols]
    body = [[n.say(d.get(c.head), t.fmts[i].get(c.head, c.fmt)) if c.fmt != "text" or c.head in t.fmts[i] else str(d.get(c.head) or "") for c in t.cols] for i, d in enumerate(t.values)]
    if len(body) > most:
        body = body[:most] + [[f"... {len(body) - most} more rows"] + [""] * (len(heads) - 1)]
    if t.total:
        body.append([t.total] + [n.say(t.sums[c.head], c.fmt) if c.head in t.sums else "" for c in t.cols[1:]])
    wide = [min(38, max(len(r[i]) for r in [heads] + body)) for i in range(len(heads))]
    return "\n".join([f"  {t.title or ''}"] + ["    " + " | ".join(cut(v, w).ljust(w) for v, w in zip(r, wide)).rstrip() for r in [heads] + body])


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    work = Path(sys.argv[1])
    sheet = K.read_json(work / "sheet.json", "sheet.json. Run draft.py first") if (work / "sheet.json").exists() else {}
    ctx = Context(work, sheet)
    if sys.argv[2] == "--try":
        specs = as_list(json.loads(Path(sys.argv[3]).read_text(encoding="utf-8-sig")))
    else:
        tab = next((t for t in sheet.get("tabs", []) if t["tab"].lower() == sys.argv[2].lower()), None)
        if not tab:
            sys.exit(f"No tab called '{sys.argv[2]}'. Tabs: {', '.join(t['tab'] for t in sheet.get('tabs', []))}")
        specs = tab["tables"]
    for s in specs:
        try:
            print(show(resolve(s, ctx), ctx.n, 60))
        except Missing as e:
            print(f"  {s.get('title', '')}: {e}")
    for m in ctx.notes:
        print("  NOTE:", m)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
