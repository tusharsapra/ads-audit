"""Puts every export into one workbook: one clearly named tab for each report, and an Index that says what is where.

    python raw_book.py WORK

This is a working file for the agency, not one of the two client files. Numbers are real numbers, headings are frozen and have filters,
and the total row follows the filter. Reports whose rows overlap (assets, for example) get no total, because it would be wrong.
"""
import datetime as dt
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Side
from openpyxl.utils import get_column_letter as L

import catalog as C
import exports as X
import kit as K

HEAD, FIRST = 5, 6
ADDS = {h for k, hs in X.METRICS.items() if k not in X.NOT_ADDED for h in hs}
MONEY = re.compile(r"^(cost|amount spent|cpc|cpm|avg\. (cpc|cpm|cost)|budget|target cpa|.*budget|cost per .*|cost / .*|.*conv(ersion)? value|total revenue|purchase revenue)")
NO_TOTAL = {"google_assets", "google_changes", "meta_changes", "google_auction", "google_invalid"}
LINE = Border(bottom=Side(style="thin", color=K.LINE))


def value(head, v):
    """(value, number format) for one cell."""
    h = X.norm(head)
    if isinstance(v, (dt.datetime, dt.date)):
        return v, "d mmm yyyy"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v, "#,##0.00" if MONEY.match(h) or v != int(v) else "#,##0"
    s = ILLEGAL_CHARACTERS_RE.sub("", str("" if v is None else v)).strip()
    if s in ("", "--", "—"):
        return None, None
    if re.search(r"\bids?\b", h):
        return s, None
    if h in ("day", "date") and (d := X.dates_in(s)):
        return d[0], "d mmm yyyy"
    n = X.number(s)
    if n is None or h in X.KNOWN and X.KNOWN[h] in X.DIMS and X.KNOWN[h] != "hour":
        return s[:32000], None
    return n, "0.00%" if s.endswith("%") else "#,##0.00" if MONEY.match(h) or n != int(n) else "#,##0"


def names_for(exports, brief):
    """A short, clear and unique tab name for each report."""
    out, used = [], set()
    for e in exports:
        base = C.BY_KEY[e.kind]["tab"] if e.kind in C.BY_KEY else re.sub(r"[\[\]:*?/\\]", " ", f"{C.SOURCES.get(e.source, 'File').split(' (')[0].split()[0]} {e.path.stem.replace('_', ' ')}")
        same = [q for q in exports if q.kind == e.kind and e.kind]
        if len(same) > 1 and e.period and len({q.period for q in same}) > 1:
            days = (e.period[1] - e.period[0]).days
            base += " (3 months)" if X.covers(e, X.brief_dates(brief, "focus")) < 2 and days < 130 else f" ({X.say_date(e.period[0])} on)"
        name, k = base[:31], 2
        while name.lower() in used:
            name, k = f"{base[:28]} {k}", k + 1
        used.add(name.lower())
        out.append(name)
    return out


def sheet(wb, name, e, results, symbol):
    ws = wb.create_sheet(name)
    info = C.BY_KEY.get(e.kind, {})
    keep = [i for i, h in enumerate(e.head) if h and X.norm(h) not in ("currency", "currency code") and any(i < len(r) and str(r[i] if r[i] is not None else "").strip() not in ("", "--") for r in e.rows)]
    rows = e.rows
    spend, day = e.cols.get("spend"), e.cols.get("date", e.cols.get("month"))
    if day is not None:
        rows = [r for _, r in sorted(zip(e.data(), e.rows), key=lambda q: str(q[0].get("date") or q[0].get("_month") or ""))]
    elif spend is not None:
        rows = sorted(rows, key=lambda r: -(X.number(r[spend] if spend < len(r) else 0) or 0))
    ws["A1"], ws["A2"] = name, ". ".join(x for x in (info.get("what", ""), X.say_dates(e), f"Money in {e.currency}" if e.currency else "", f"From: {info['where']}" if info else f"File: {e.path.name}") if x)
    ws["A1"].font, ws["A2"].font = K.font(13, True, color=K.INK), K.font(9, color=K.MUTED)
    wide, number = [], set()
    for j, i in enumerate(keep, 1):
        c = ws.cell(HEAD, j, e.head[i])
        c.font, c.fill, c.border, c.alignment = K.font(bold=True, color=K.INK), K.HEAD, LINE, Alignment(wrap_text=True, vertical="center")
        wide.append(max(10, min(14, len(e.head[i]))))
    body = K.font()
    for r, row in enumerate(rows, FIRST):
        for j, i in enumerate(keep, 1):
            v, fmt = value(e.head[i], row[i] if i < len(row) else None)
            if v is None:
                continue
            c = ws.cell(r, j, v)
            c.font = body
            if isinstance(v, str):
                c.data_type = "s"  # a name that starts with = stays text
                wide[j - 1] = max(wide[j - 1], min(max(map(len, v.split("\n"))), 58))
            else:
                c.number_format = fmt
                number.add(j)
    last = HEAD + len(rows)
    if number and info.get("dates") != C.NOW and e.kind not in NO_TOTAL:
        put, sums = False, {}
        for j, i in enumerate(keep, 1):
            if j in number and j > 1 and X.norm(e.head[i]) in ADDS:
                c = ws.cell(4, j, f"=SUBTOTAL(109,{L(j)}{FIRST}:{L(j)}{last})")
                c.number_format = "#,##0.00" if MONEY.match(X.norm(e.head[i])) else "#,##0"
                results[(name, c.coordinate)] = sums[j] = sum(v for r in rows if isinstance(v := value(e.head[i], r[i] if i < len(r) else None)[0], (int, float)))
                put = True
        if put:
            ws.cell(4, 1, "Total of the rows shown")
            for j in range(1, len(keep) + 1):
                ws.cell(4, j).font, ws.cell(4, j).fill = K.font(bold=True, color=K.INK), K.TOTAL
    for j, w in enumerate(wide, 1):
        ws.column_dimensions[L(j)].width = w + 2
        if j in number:
            ws.cell(HEAD, j).alignment = Alignment(wrap_text=True, vertical="center", horizontal="right")
    ws.row_dimensions[HEAD].height = 42
    ws.freeze_panes = ws.cell(FIRST, 2)
    if keep:
        ws.auto_filter.ref = f"A{HEAD}:{L(len(keep))}{max(last, FIRST)}"
    return len(rows)


def build(work):
    work = Path(work)
    brief = K.read_json(work / "brief.json", "brief.json. Run start.py first")
    n = K.Numbers(brief.get("currency", "INR"))
    order = list(C.SOURCES)
    es = [e for e in X.load(work) if e.rows]
    if not es:
        sys.exit(f"No exports in {work / 'exports'} yet.")
    rank = {c["key"]: i for i, c in enumerate(C.EXPORTS)}
    es.sort(key=lambda e: (order.index(e.source) if e.source in order else 9, rank.get(e.kind, 999), e.path.name))
    focus = X.brief_dates(brief, "focus")
    total = {s: max([X.money(e, e.period) for e in es if e.source == s and e.kind in (f"{s}_daily", f"{s}_campaigns", f"{s}_ads") and "spend" in e.cols and e.period], default=0) for s in ("google", "meta")}
    wb, results = Workbook(), {}
    idx = wb.active
    idx.title = "Index"
    heads = [("Platform", 18), ("Tab", 32), ("What it shows", 62), ("Rows", 10), ("Dates", 28), ("Spend", 14), ("Good to know", 70)]
    r, _ = K.top(idx, "Raw data", "Every report we took from the accounts, one tab for each.", f"Client: {brief['brand']}   |   A working file for the agency. The names of people in the change history stay in here and never go into a client file.", None, {K.A + i: w for i, (_, w) in enumerate(heads)}, "none")
    for i, (h, _) in enumerate(heads):
        K.put(idx, r, K.A + i, h, K.font(bold=True, color=K.INK), h="left", fill=K.HEAD)
    idx.freeze_panes = idx.cell(r + 1, K.A)
    for e, name in zip(es, names_for(es, brief)):
        rows = sheet(wb, name, e, results, n.symbol)
        spend, note = e.total("spend"), []
        base = total.get(e.source)
        if e.kind in NO_TOTAL and spend is not None:
            spend, note = None, ["One asset can sit in many ads, so these rows are not added up."]
        elif spend is not None and base and X.usable(e, brief, X.brief_dates(brief, "year")) < 2 and spend < base * .99:
            note.append(f"Has {spend / base:.0%} of the account's spend. The platform leaves the rest out of this report.")
        if e.kind in C.BY_KEY and C.BY_KEY[e.kind]["dates"] != C.NOW and X.covers(e, focus) >= 2 and "changes" not in e.kind:
            note.append("Other dates than the last three months.")
        if e.kind not in C.BY_KEY:
            note.append(f"Not recognised, copied as it is from {e.path.name}.")
        r += 1
        cells = [C.SOURCES.get(e.source, "Other").split(" (")[0], name, C.BY_KEY.get(e.kind, {}).get("what", e.title or e.path.name), rows, X.say_dates(e), spend, " ".join(note)]
        for i, v in enumerate(cells):
            num = i in (3, 5)
            x = K.put(idx, r, K.A + i, v, K.font(color="0563C1" if i == 1 else K.TEXT), n.excel("money", total.get(e.source) or 0) if i == 5 else "#,##0" if i == 3 else "General", "right" if num else "left", wrap=i in (2, 6), border=LINE)
            if i == 1:
                x.hyperlink = f"#'{name}'!A1"
        idx.row_dimensions[r].height = 4 + 13 * max(K.lines(cells[2], 62 * 7 - 6), K.lines(cells[6], 70 * 7 - 6) if cells[6] else 1)
    out = work / f"{brief['brand']} - Raw Data {X.brief_dates(brief, 'year')[1].year}.xlsx"
    try:
        K.save(wb, str(out), results)
    except PermissionError:
        sys.exit(f"{out.name} is open in another program. Close it and run this again.")
    print(f"Built: {out}\n{len(es)} tabs and an Index: {', '.join(wb.sheetnames[1:])}")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1])
