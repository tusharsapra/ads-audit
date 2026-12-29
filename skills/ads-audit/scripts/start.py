"""Starts an audit from its use case: which accounts there are, and how we may look at them.

    python start.py WORK --brand "Name" --have meta --access exports --result "lead,leads"
    python start.py WORK --brand "Name" --have google,meta,website --access view --result "sale,sales" --currency USD

    --have      any of: google, meta, ga4, gtm, website, stores
    --access    exports (files only), view (a login that can look), both
    --result    what counts for this brand, one and many: "booking,bookings"
    --currency  INR unless you say another
    --focus     the last three months as 2026-10-01:2026-12-31 (without it: the last 13 full weeks)
    --year      the longer look back (without it: 1 January of that year to the same last day)

It makes the work folder with brief.json, never writes over one, and prints what the audit can and cannot answer, which data to collect,
what to ask the client and which tabs will come. It also writes "Data needed", a one-page list to send to the client.

    python start.py WORK                          prints all that again for a folder that is there already
    python start.py --list google,meta,ga4,gtm    the names of all reports
    python start.py --write-reference             writes references/data-needed.md again after a change in catalog.py
"""
import datetime as dt
import json
import sys
from pathlib import Path

import catalog as C
import exports as X
import kit as K

TABS = {  # which tabs to expect, before any file is there
    "both": ["Platforms"], "ads": ["Summary", "Year by month", "Week by week", "Inventory", "Ad goals", "Core markets", "Priority audience", "What worked", "What did not work", "Running today"],
    "google": ["Google campaigns", "Google top campaign", "Google app ads", "Google Search", "Google products", "Google age and income", "Google day and time", "Google locations", "Google placements", "Google ads"],
    "meta": ["Meta campaigns", "Meta placements", "Meta creatives", "Ads the priority audience answers", "Meta formats", "Meta creative fatigue", "Meta age", "Meta locations", "Meta audiences"],
    "ga4": ["Results by source", "Steps to the result"], "website": ["Landing pages"], "stores": ["App after install"], "end": ["Tracking", "Links and UTMs", "Gaps", "Recommendations", "A-B tests"],
}


def tabs_for(have):
    s = set(have)
    return (["Summary"] + (TABS["both"] if {"google", "meta"} <= s else []) + TABS["ads"][1:] + (TABS["google"] if "google" in s else []) + (TABS["meta"] if "meta" in s else [])
            + (TABS["ga4"] if "ga4" in s else []) + TABS["website"] + (TABS["stores"] if "stores" in s else []) + TABS["end"])


def weeks(today):
    """The last 13 full weeks, Monday to Sunday."""
    end = today - dt.timedelta(today.weekday() + 1)
    return end - dt.timedelta(13 * 7 - 1), end


def pair(text, name):
    try:
        a, b = (dt.date.fromisoformat(x.strip()) for x in text.split(":"))
        return a, b
    except ValueError:
        sys.exit(f'{name} needs two dates like 2026-10-01:2026-12-31, not "{text}".')


def make(work, arg):
    have = [x.strip().lower() for x in arg.get("have", "").split(",") if x.strip()]
    wrong = [x for x in have if x not in C.SOURCES]
    if wrong or not {"google", "meta"} & set(have):
        sys.exit(f"--have needs google, meta or both, and may add ga4, gtm, website, stores. Not known: {', '.join(wrong) or 'nothing, but no ad platform is named'}.")
    if arg.get("access") not in ("exports", "view", "both"):
        sys.exit("--access is exports (files only), view (a login that can look) or both.")
    if not arg.get("brand"):
        sys.exit("--brand is missing.")
    if any(x in arg["brand"] for x in '\\/:*?"<>|'):
        sys.exit(f"The brand name goes into file names, so it can't hold these signs: \\ / : * ? \" < > |")
    if not arg.get("result"):
        sys.exit('--result is missing. What counts for this brand, one and many: --result "booking,bookings"')
    word = [x.strip() for x in arg["result"].split(",")]
    word = word if len(word) == 2 else [word[0], word[0] + "s"]
    focus = pair(arg["focus"], "--focus") if arg.get("focus") else weeks(dt.date.today())
    year = pair(arg["year"], "--year") if arg.get("year") else (dt.date(focus[1].year, 1, 1) if focus[1].month > 3 else dt.date(focus[1].year - 1, 1, 1), focus[1])
    iso = lambda p: [d.isoformat() for d in p]
    plan = [f"{dt.date(focus[1].year + (focus[1].month + k - 1) // 12, (focus[1].month + k - 1) % 12 + 1, 1):%B %Y}" for k in ((1, 2, 3) if focus[1].day > 10 else (0, 1, 2))]
    brief = {
        "brand": arg["brand"], "logo": None, "have": [s for s in C.SOURCES if s in have], "access": arg["access"], "currency": arg.get("currency", "INR").upper(),
        "focus": iso(focus), "year": iso(year), "plan_months": plan, "result": word,
        "count": {"google": "results", "meta": "results", "ga4": "results"}, "count_name": {}, "ga4_event": "",
        "core_markets": {"primary": [], "secondary": [], "names": {}}, "priority": {"name": "", "field": "", "values": [], "others": "Everyone else"},
        "reader": "", "never_write": [], "files": {},
    }
    for s in ("google", "meta", "ga4", "gtm"):
        if s in have:
            (work / "exports" / s).mkdir(parents=True, exist_ok=True)
    (work / "pictures" / "ads").mkdir(parents=True, exist_ok=True)
    (work / "brief.json").write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in brief.items()) + "\n}\n", encoding="utf-8")
    return brief


def dates_text(c, focus, year):
    f, y = X.say_period(focus), X.say_period(year)
    return {C.FOCUS: f, C.YEAR: y, C.BOTH: f"{f}, and {y}", C.NOW: "as it is today"}[c["dates"]]


def explain(work, b):
    focus, year, have = X.brief_dates(b, "focus"), X.brief_dates(b, "year"), b["have"]
    print(f"{b['brand']}: {C.title(have)}. Access: {dict(exports='exported files only', view='a login that can look, nothing else', both='a login that can look, and exports')[b['access']]}.")
    print("RULE ONE: nothing is changed in any account. No edit, no draft, no Save, no Publish. See references/view-only.md before you open one.\n")
    print(f"Last three months: {X.say_period(focus)}. Longer look back: {X.say_period(year)}. Plan for: {', '.join(b.get('plan_months') or ['to be agreed'])}. What counts: {(b.get('result') or ['', 'results'])[-1]}.\n")
    print("THIS AUDIT CAN ANSWER")
    for t in C.answers(have):
        print(f"  - {t}")
    print("\nIT CANNOT ANSWER")
    for a, q in C.limits(have, b["access"]):
        print(f"  - {a}\n      Instead: {q}")
    for need in (C.MUST, C.CASE, C.GOOD):
        part = [c for c in C.needed(have) if c["need"] == need]
        print(f"\nDATA, {need.upper()}")
        for c in part:
            print(f"  - {c['tab']}: {c['what']}.{' Only when ' + c['when'] + '.' if c['when'] else ''}\n      {c['where']}. Dates: {dates_text(c, focus, year)}." + (f" Tick: {', '.join(c['also'])}." if c["also"] else "") + (f" Headings: {', '.join(C.SCREEN[c['key']][0])}." if c["key"] in C.SCREEN else ""))
    print(f"\nIF THE CLIENT WILL SEND ONLY A FEW FILES, ask for these: {', '.join(C.BY_KEY[k]['tab'] for s in have for k in C.FEW.get(s, []))}.")
    print("\nASK THE CLIENT OR THE USER")
    for q in C.ASK_ALWAYS + [q for s, q in C.ASK_IF.items() if s in have]:
        print(f"  - {q}")
    print(f"\nTABS THAT CAN COME: {', '.join(tabs_for(have))}.")
    print(f"\nPut the files in {work / 'exports'}, then run: exports.py, raw_book.py, draft.py.")


def data_list(work, b):
    """The list to send: one table, one look."""
    import book as B
    focus, year = X.brief_dates(b, "focus"), X.brief_dates(b, "year")
    rows = [[C.SOURCES[c["source"]].split(" (")[0], c["what"], c["where"].replace(", copied from the screen", ". A screenshot is enough").replace(", or copied from the Tags page", ", or a screenshot of the Tags page"), dates_text(c, focus, year)[:1].upper() + dates_text(c, focus, year)[1:], c["need"], c["when"][:1].upper() + c["when"][1:]] for need in (C.MUST, C.CASE, C.GOOD) for c in C.needed(b["have"]) if c["need"] == need]
    ask = [[i, q] for i, q in enumerate(C.ASK_ALWAYS + [q for s, q in C.ASK_IF.items() if s in b["have"]], 1)]
    look = "A login that can only look is enough, and it saves you most of this list. We do not change anything in the accounts." if b["access"] == "exports" else "We only look at the accounts and download reports. We do not change anything."
    logo = b.get("logo")
    bk = B.Book(b["brand"], logo if not logo or logo == "none" else str(logo if Path(logo).is_absolute() else work / logo), K.Numbers(b["currency"]))
    bk.add(B.Tab("Data needed", "Data we need for the ads audit", "What to send, and where to find it", X.say_period(focus) + ", with " + X.say_period(year) + " for the longer view", "", "Start with the lines marked \"Must have\". " + look, [
        B.Table("Reports", [B.Col("From", 20), B.Col("Report", 52), B.Col("Where to find it", 52), B.Col("Dates", 34), B.Col("Need", 16), B.Col("Only when", 32)], rows, note="Send each report as a CSV or Excel file. Please leave out names, emails and phone numbers of customers."),
        B.Table("Questions for you", [B.Col("No.", 6, "num"), B.Col("Question", 110)], ask)]))
    out = work / f"{b['brand']} - Data needed.xlsx"
    bk.save(out)
    return out


def reference_text():
    out = ["# Data the audit needs", "", "Written by `python start.py --write-reference` from scripts/catalog.py. Change the catalog, not this file.", "",
           "`start.py` prints only the part that fits the use case. Use this page when you need the whole list, a report's name for `brief.json`, or the headings of a list that has no download.", ""]
    for s in ("google", "meta", "ga4", "gtm"):
        out += [f"## {C.SOURCES[s]}", "", "| Name | Report | Where to find it | Need | Dates | Only when |", "|---|---|---|---|---|---|"]
        out += [f"| `{c['key']}` | {c['what']} | {c['where']}{'. Tick: ' + ', '.join(c['also']) if c['also'] else ''} | {c['need']} | {c['dates']} | {c['when']} |" for c in C.EXPORTS if c["source"] == s] + [""]
    out += ["## Lists that are read from the screen", "", "These have no download, or an incomplete one. Read them on the screen or in a screenshot, and save each as a CSV in the folder of its platform. Any file name will do.", "Line 1 is a title, line 2 the date you looked, line 3 the headings. The headings are what the reader knows the list by, so keep them as they are here. A value with a comma in it stands in double quotes.", ""]
    for key, (heads, row) in C.SCREEN.items():
        out += [f"**{C.BY_KEY[key]['tab']}** (`{key}`)", "", "```", ",".join(heads), ",".join(f'"{v}"' if "," in v else v for v in row), "```", ""]
    out += ["In the creatives list, put a semicolon between the ads that use one picture or video. The audit then writes the idea and the format beside each of them.", ""]
    out += ["## Questions for the client", ""] + [f"- {q}" for q in C.ASK_ALWAYS + list(C.ASK_IF.values())] + ["", "## What each source answers", ""] + [f"- {' + '.join(C.SOURCES[s].split(' (')[0] for s in need)}: {text}" for need, text in C.ANSWERS] + [""]
    return "\n".join(out)


def reference():
    f = K.ASSETS.parent / "references" / "data-needed.md"
    f.parent.mkdir(exist_ok=True)
    f.write_text(reference_text(), encoding="utf-8", newline="\n")
    print(f"Written: {f}")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--write-reference":
        return reference()
    if args[0] == "--list":
        for c in C.needed((args[1] if len(args) > 1 else "google,meta,ga4,gtm").split(",")):
            print(f"{c['key']:<24}{c['what']}")
        return
    if args[0].startswith("--"):
        sys.exit("The first thing after start.py is the work folder.\n" + __doc__)
    work, arg = Path(args[0]), {a.lstrip("-"): v for a, v in zip(args[1::2], args[2::2])}
    known = {"brand", "have", "access", "result", "currency", "focus", "year"}
    if set(arg) - known or len(args) % 2 == 0:
        sys.exit(f"Not understood: {', '.join(set(arg) - known) or args[-1]}. Known: {', '.join('--' + k for k in sorted(known))}")
    if K.ASSETS.parent.resolve() in [work.resolve(), *work.resolve().parents]:
        sys.exit("Not inside the skill's own folder: the skill is shared with other people, and client data would go with it.")
    if (work / "brief.json").exists():
        if arg:
            print("brief.json is already there and was not changed. Edit it by hand.\n")
        b = K.read_json(work / "brief.json", "brief.json")
    else:
        b = make(work, arg)
        b = K.read_json(work / "brief.json", "brief.json")
    explain(work, b)
    print(f"A list to send to the client: {data_list(work, b)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
