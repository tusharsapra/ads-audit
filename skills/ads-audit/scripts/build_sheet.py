"""Builds the audit spreadsheet from WORK/brief.json, WORK/sheet.json and the exports.

    python build_sheet.py WORK            the file for the client
    python build_sheet.py WORK --draft    every tab, also those without an insight, to look at the tables

A tab without an insight is left out and named on screen. The numbers come from the exports, the words from sheet.json.
"""
import sys
from pathlib import Path

import book as B
import catalog as C
import exports as X
import kit as K
import tables as T

SHORT = {"google": "Google Ads", "meta": "Meta Ads", "ga4": "Google Analytics (GA4)", "gtm": "Google Tag Manager", "website": "the website", "stores": "the app stores"}


def join(names):
    names = list(dict.fromkeys(names))
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else ""


def periods(ctx, used):
    """The dates to print on top of a tab: what the reports really cover."""
    near = lambda p, q: p and abs((p[0] - q[0]).days) <= 3 and abs((p[1] - q[1]).days) <= 3
    late = lambda p: p and abs((p[1] - ctx.year[1]).days) <= 3 and (ctx.focus[0] - p[0]).days >= 30
    seen, out = [p for _, p in used if p], []
    if any(near(p, ctx.focus) for p in seen):
        out.append(X.say_period(ctx.focus))
    if any(late(p) for p in seen):
        out.append(X.say_period((min(p[0] for p in seen if late(p)), ctx.year[1])))
    other = {}
    for s, p in used:
        if p and not near(p, ctx.focus) and not late(p):
            other.setdefault(X.say_period(p), []).append(SHORT[s])
    out += [f"{p} for {join(names)}" if out or len(other) > 1 else p for p, names in other.items()]
    return ", and ".join(out) if len(out) < 3 else "; ".join(out)


def build(work, draft=False, quiet=False):
    work = Path(work)
    sheet = K.read_json(work / "sheet.json", "sheet.json. Run draft.py first")
    ctx = T.Context(work, sheet)
    b, left, done, notes, ctx.draft = ctx.brief, [], [], [], draft
    logo = b.get("logo")
    if logo and logo != "none":
        logo = str(logo if Path(logo).is_absolute() else work / logo)
    book = B.Book(b["brand"], logo, ctx.n, sheet.get("colours"))
    for t in sheet["tabs"]:
        text = ctx.say((t.get("insight") or "").strip())
        if not text and not draft:
            left.append(f"{t['tab']} (no insight)")
            continue
        if len(text) > 320 or "\n" in text:
            sys.exit(f"Tab '{t['tab']}': the insight has {len(text)} characters. Keep it to one or two sentences, 300 characters at most.")
        ctx.notes, ctx.used, tables = [], [], []
        for q in t["tables"]:
            try:
                got = T.resolve(q, ctx)
            except T.Missing as e:
                notes.append(f"{t['tab']}: '{q.get('title')}' left out, {e}")
                continue
            if got.rows:
                tables.append(got)
            elif q.get("rows") is None or draft:
                notes.append(f"{t['tab']}: '{q.get('title') or 'the table'}' has no rows")
        notes += [f"{t['tab']}: {n}" for n in ctx.notes]
        if not tables:
            left.append(f"{t['tab']} (nothing in its tables yet)")
            continue
        pics = t.get("pictures")
        if pics:
            pics = {**pics, "items": [[str(work / p if not Path(p).is_absolute() else p), c] for p, c in pics["items"]]}
        source = t.get("source") or join([SHORT[s] for s, _ in ctx.used] or [SHORT[s] for s in C.SOURCES if s in b["have"]])
        period = t.get("period") or periods(ctx, ctx.used) or X.say_period(ctx.focus)
        book.add(B.Tab(ctx.say(t["tab"]), ctx.say(t["title"]), ctx.say(t["question"]), period, source, text or "(draft, no insight yet)", tables, pics))
        done.append(t["tab"])
    if not done:
        sys.exit("No tab has an insight yet, so there is nothing to build. Use --draft to see the tables.")
    notes += book.left
    out = work / f"{b['brand']} - Ads Audit {ctx.year[1].year}{' DRAFT' if draft else ''}.xlsx"
    try:
        book.save(out)
    except PermissionError:
        sys.exit(f"{out.name} is open in another program. Close it and run this again.")
    if not quiet:
        print(f"Built: {out}\n{len(done)} tabs: {', '.join(done)}")
        if left:
            print(f"Left out: {', '.join(left)}")
        for n in dict.fromkeys(notes):
            print("  NOTE", n)
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1], "--draft" in sys.argv)
