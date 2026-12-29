"""Is this copy of the skill working?

    python selftest.py --quick   checks Python, its add-ons, the browser and LibreOffice
    python selftest.py           also builds audits on invented data for four use cases and checks every total, in about a minute

Everything is made in a temporary folder and removed afterwards. No client data is used. Run the full test after changing any script.
"""
import csv
import datetime as dt
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL, EXAMPLE = HERE.parent, HERE.parent / "assets" / "example"
ALL = ["google", "meta", "ga4", "gtm", "website"]
results = []


def check(name, wrong=()):
    wrong = [str(w).strip() for w in wrong if str(w).strip()]
    results.append(not wrong)
    print("PASS" if not wrong else "FAIL", name, *(f"\n     {w[-700:]}" for w in wrong[:6]))


def ready():
    """Only the three add-ons and a browser are needed to build. The rest makes the checks stronger."""
    if sys.version_info < (3, 10):
        sys.exit(f"NOT READY: this is Python {sys.version.split()[0]}. The skill needs 3.10 or newer.")
    gone = [pip for module, pip in (("openpyxl", "openpyxl"), ("PIL", "pillow"), ("pypdfium2", "pypdfium2")) if not importlib.util.find_spec(module)]
    if gone:
        sys.exit(f"NOT READY: missing {', '.join(gone)}. Ask the user first, then install with:\n  \"{sys.executable}\" -m pip install {' '.join(gone)}")
    import figures as F
    import pages as P
    from check import slop_checker
    if not F.browser():
        sys.exit("NOT READY: no Chrome, Edge or Chromium found. One of them draws the pictures of the plan. If it is in an unusual place, set the BROWSER_PATH variable to it.")
    print("READY: Python, its add-ons and a browser are here.")
    print("  LibreOffice: " + ("found." if P.soffice() else "not found. The files can be built, but the pages can't be drawn and the formulas can't be worked out a second time. It is free at libreoffice.org."))
    slop = slop_checker() and shutil.which("node")
    print("  Deslop skill: " + ("found, it gives a second opinion on the wording." if slop else "not found. The skill's own wording check is used."))


def run(script, *args):
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", str(HERE / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def must(script, *args):
    code, said = run(script, *args)
    if code:
        raise RuntimeError(f"{script}: {said}")
    return said


# ---------- four use cases, with the totals added up by hand ----------

def grid(ws, first):
    """{row name: {heading: value}} of the first table whose first heading is this one. A total row is included."""
    out, heads = {}, None
    for r in ws.iter_rows(min_col=2, values_only=True):
        if heads is None:
            if r[0] == first or (r[0] == "Picture" and first in r):
                heads = r
                at = r.index(first)
        elif r[at] is None and not any(r):
            break
        else:
            out[str(r[at])] = {str(h).replace("\n", " "): v for h, v in zip(heads, r) if h}
    return out


def fill(work):
    """The words a person or Claude would write."""
    f = work / "sheet.json"
    sheet = json.loads(f.read_text(encoding="utf-8"))
    for t in sheet["tabs"]:
        t["insight"] = "A test line."
        for q in t["tables"]:
            if "rows" in q:
                q["rows"] = [["Test" if str(v if v is not None else "").strip() == "" else v for v in r] for r in q["rows"]] or [["Test"] * len(q["columns"])]
    f.write_text(json.dumps(sheet), encoding="utf-8")


def case(tmp, name, have, shop=False):
    import invent as I
    import openpyxl
    work, wrong = tmp / name.replace(" ", "_"), []
    must("invent.py", work, ",".join(have), *(["shop"] if shop else []))
    w = I.World()
    if "NOT RECOGNISED" in (said := must("exports.py", work)):
        wrong.append("a file was not recognised: " + said)
    if any("Change History" in q and "No dates" in q for q in said.split("\n")):
        wrong.append("the change history is shown without its dates")
    if name == "Meta only":  # nobody has said yet what counts here, so the scripts must say it
        f = work / "brief.json"
        full = f.read_text(encoding="utf-8")
        f.write_text(json.dumps({k: v for k, v in json.loads(full).items() if k not in ("count", "count_name")}), encoding="utf-8")
        if '{"meta": "leads"}' not in must("exports.py", work) or "NO BOOKING IN THE META TABLES" not in must("draft.py", work):
            wrong.append("nobody is told that Meta's own column of results can't be used")
        f.write_text(full, encoding="utf-8")
        (work / "sheet.json").unlink()
    must("raw_book.py", work)
    must("draft.py", work)
    fill(work)
    must("build_sheet.py", work)
    wb = openpyxl.load_workbook(next(work.glob("* - Ads Audit *.xlsx")), data_only=True)
    tabs = wb.sheetnames
    total = lambda rows, m, dates, **only: sum(q.get(m) or 0 for q in rows if dates[0] <= q["day"] <= dates[1] and all(q[k] == v for k, v in only.items()))

    def want(tab, first, row, col, value):
        got = grid(wb[tab], first).get(row, {}).get(col) if tab in tabs else "no such tab"
        if not isinstance(got, (int, float)) or abs(got - value) > .011:
            wrong.append(f"{tab}, {row}, {col}: {got}, by hand {value:.2f}")

    for s, rows, res, word in (("Google Ads", w.g, "res", "Sales" if shop else "Bookings"), ("Meta Ads", w.m, "leads", "Sales" if shop else "Opened forms")):
        if s.split()[0].lower() not in have:
            wrong += [f"tab '{t}' should not be there" for t in tabs if t.startswith(s.split()[0])]
            continue
        for col, dates in (("Last three months", I.FOCUS), (f"Whole of {I.YEAR[1].year}", I.YEAR)):
            want("Summary", "What", f"Spend on {s}", col, total(rows, "spend", dates))
            want("Summary", "What", f"{word}, as {'Google Ads counts' if res == 'res' else 'Meta counts'} them", col, total(rows, res, dates))
            if shop:
                want("Summary", "What", f"Sales value, as {'Google Ads counts' if res == 'res' else 'Meta counts'} it", col, total(rows, res, dates) * I.PRICE)
        monday = I.FOCUS[0]
        while monday < I.FOCUS[1]:
            want("Week by week", "Week from", f"{monday.day} {monday:%b}", s if {"google", "meta"} <= set(have) else "Spend", total(rows, "spend", (monday, monday + dt.timedelta(6))))
            monday += dt.timedelta(7)
        key, tab, first = ("campaign", "Google campaigns", "Campaign") if res == "res" else ("ad", "Meta creatives", "Ad")
        for n in {q[key] for q in rows if I.FOCUS[0] <= q["day"] <= I.FOCUS[1]}:
            for col, m in (("Spend", "spend"), ("Clicks", "clicks"), *([(word, res)] if total(rows, res, I.FOCUS, **{key: n}) else [])):
                want(tab, first, n, col, total(rows, m, I.FOCUS, **{key: n}))
            if shop and (sold := total(rows, res, I.FOCUS, **{key: n})):
                want(tab, first, n, "Sales value", sold * I.PRICE)
                want(tab, first, n, "Sales for each ₹1 spent", sold * I.PRICE / total(rows, "spend", I.FOCUS, **{key: n}))
        if len({"google", "meta"} & set(have)) == 1:  # the platform's own count, and never the money of one platform against the results of every source
            want("Core markets", "State or region", "Total", word, total(rows, res, I.FOCUS))
        if res == "leads" and grid(wb["Meta creatives"], "Ad").get("Festival offer 50%", {}).get("What it shows") != "50% off, no person in it":
            wrong.append("the list of creatives is not beside the ads")
        for tab, first in (("Google locations", "City"), ("Google day and time", "Hour")) if res == "res" else (("Meta placements", "Place"), ("Meta age", "Age"), ("Meta locations", "State or region")):
            want(tab, first, "Total", "Spend", total(rows, "spend", I.FOCUS))
    if ("Platforms" in tabs) != ({"google", "meta"} <= set(have)):
        wrong.append("the tab Platforms is only for two platforms")
    if "ga4" in have:
        text = (work / "exports" / "ga4" / "Traffic_acquisition_source_medium.csv").read_text(encoding="utf-8")
        by_hand = sum(int(r[-1]) for r in csv.reader(q for q in text.split("\n") if q and not q.startswith("#")) if r[-1].isdigit())
        want("Bookings by source", "Source", "Total", "Bookings", by_hand)
        want("Summary", "What", "Bookings from every source, counted by GA4", "Last three months", by_hand)
    elif gone := [t for t in tabs for row in wb[t].iter_rows(values_only=True) for v in row if isinstance(v, str) and "GA4" in v and t not in ("Tracking",)]:
        wrong.append(f"GA4 is named without GA4: {', '.join(dict.fromkeys(gone))}")
    return f"{name}: {len(tabs)} tabs, every total the same as by hand", wrong


# ---------- the first step, and files that must be refused ----------

def first_step(tmp):
    wrong, dates = [], ["--focus", "2026-06-29:2026-09-27", "--year", "2026-01-01:2026-09-27"]
    for have, access, yes, no in (("meta", "exports", ["Meta only, no GA4 and no Tag Manager", "RULE ONE", "Meta Placements", "real customers"], ["Google Search Terms", "Tag Manager Tags:"]),
                                  ("google,meta", "view", ["Meta + Google, no GA4 and no Tag Manager", "never add them up", "public container"], ["GA4 Sources"]),
                                  ("google,meta,ga4,gtm,website,stores", "both", ["with GA4 and Tag Manager", "same neutral count", "App after install"], ["never add them up"])):
        work = tmp / f"start_{have.count(',')}"
        code, said = run("start.py", work, "--brand", "Test brand", "--have", have, "--access", access, "--result", "lead,leads", *dates)
        wrong += [f"{have}: {said}"] if code else [f"{have}: '{t}' is missing" for t in yes if t not in said] + [f"{have}: '{t}' should not be there" for t in no if t in said]
        if not (work / "Test brand - Data needed.xlsx").exists():
            wrong.append(f"{have}: no list of data for the client")
    if run("start.py", SKILL / "client", "--brand", "X", "--have", "meta", "--access", "view", "--result", "lead")[0] == 0 or (SKILL / "client").exists():
        wrong.append("client data was let into the skill's own folder")
    folder = tmp / "start_0" / "exports" / "meta"
    (folder / "leads.csv").write_text("Full name,Email,Phone number,Campaign name\nA Person,a@b.example,900,Test\n", encoding="utf-8")
    code, said = run("exports.py", tmp / "start_0")
    if code == 0 or "STOPPED" not in said:
        wrong.append("a list of people was read")
    (folder / "leads.csv").unlink()
    (folder / "odd.csv").write_text("Fruit,Colour\nApple,Red\n", encoding="utf-8")
    if "NOT RECOGNISED" not in run("exports.py", tmp / "start_0")[1]:
        wrong.append("an unknown file was not named")
    import catalog as C
    import exports as X
    for key, lines in C.SCREEN.items():  # the headings in data-needed.md must be the ones the reader knows
        f = tmp / "screen" / f"{key}.csv"
        f.parent.mkdir(exist_ok=True)
        with f.open("w", encoding="utf-8", newline="") as h:
            csv.writer(h).writerows([["Seen on the screen"], ["27 Sep 2026"], *lines])
        got = [X.kind_of(e) for e in X.read(f, key.split("_")[0]) if len(e.rows) == 1]
        if got != [key]:
            wrong.append(f"the list {key} is read as {got or 'nothing'}")
    return "The first step fits each use case, and refuses customer lists", wrong


# ---------- the finished example, then the same with mistakes in it ----------

def example(tmp):
    work = tmp / "example"
    must("invent.py", work, ",".join(ALL))
    for f in ("brief.json", "sheet.json", "plan.json"):
        shutil.copy(EXAMPLE / f, work / f)
    shutil.copytree(EXAMPLE / "pictures", work / "pictures", dirs_exist_ok=True)
    with ThreadPoolExecutor(2) as two:
        list(two.map(lambda s: must(s, work), ("build_sheet.py", "build_doc.py")))
    bad = tmp / "mistakes"
    shutil.copytree(work, bad)
    with ThreadPoolExecutor(2) as two:
        good, caught = two.submit(run, "check.py", work, "--no-pages"), two.submit(mistakes, bad)
        code, said = good.result()
        return [("The example builds again and passes every check", [said] if code else []), ("Planted mistakes are caught", caught.result())]


def mistakes(work):
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    plan["blocks"].insert(0, {"p": "The previous agency spent ₹9,87,654 on this, and Some One agreed!"})
    (work / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    sheet = json.loads((work / "sheet.json").read_text(encoding="utf-8"))
    sheet["tabs"] = [t for t in sheet["tabs"] if t["tab"] in ("Summary", "Platforms", "Core markets", "Links and UTMs", "Gaps", "Recommendations")]  # enough for the mistakes. The whole file is checked in example()
    tab = {t["tab"]: t for t in sheet["tabs"]}
    for t in tab["Recommendations"]["tables"]:
        t["rows"] = t["rows"][:-1]
    tab["Summary"]["tables"][-1]["rows"][0][-1] = "No such tab"
    tab["Core markets"]["insight"] = "Google Ads took ₹4,25,868."  # right for the whole year, but it stands on another tab
    tab["Links and UTMs"]["tables"][-1]["rows"][0][1] = "utm_campaign=PLACE_WHO_GOAL_TYPE_MONTH"
    (work / "sheet.json").write_text(json.dumps(sheet), encoding="utf-8")
    must("build_sheet.py", work)
    must("build_doc.py", work, "--keep")
    book = next(work.glob("* - Ads Audit *.xlsx"))
    with zipfile.ZipFile(book) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    n = next(n for n in sorted(parts) if n.startswith("xl/worksheets/sheet") and re.search(rb"</f><v>[1-9]\d+", parts[n]))
    parts[n] = re.sub(rb"(</f><v>)[1-9]\d+", rb"\g<1>5", parts[n], count=1)  # a saved result that its formula does not give
    with zipfile.ZipFile(book, "w", zipfile.ZIP_DEFLATED) as z:
        for k, body in parts.items():
            z.writestr(k, body)
    code, said = run("check.py", work, "--no-pages")
    import pages as P
    want = {"a number that is nowhere": "9,87,654", "blame": "FAIL  Blame", "a staff name": "'Some One' in", "a gap without a recommendation": "FAIL  Each of the", "a tab that does not exist": "'No such tab'", "a placeholder": "PLACE_WHO_GOAL_TYPE", "an insight about another tab": "₹4,25,868. It stands on another tab"}
    if P.soffice():
        want["a wrong saved result"] = "worked out again it is"
    return ([] if code else ["the check let the mistakes through"]) + [f"not caught: {k}" for k, t in want.items() if t not in said]


# ---------- the skill's own folder ----------

def folder():
    import start
    wrong, texts = [], {p: p.read_text(encoding="utf-8") for p in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")] if p.exists()}
    main = texts.get(SKILL / "SKILL.md", "")
    head = re.match(r"---\n(.*?)\n---\n", main, re.S)
    about = re.search(r"^description: (.+)$", head.group(1), re.M) if head else None
    if not head or not re.search(r"^name: ads-audit$", head.group(1), re.M) or not about:
        wrong.append("SKILL.md does not start with its name and description")
    elif len(about.group(1)) > 1024 or re.search(r"[<>]", about.group(1)):
        wrong.append(f"the description has {len(about.group(1))} characters, or a < or >. 1,024 are allowed")
    if texts.get(SKILL / "references" / "data-needed.md") != start.reference_text():
        wrong.append("references/data-needed.md is older than catalog.py. Run: python start.py --write-reference")
    if len(main.split("\n")) > 500:
        wrong.append("SKILL.md is longer than 500 lines")
    for p, t in texts.items():
        wrong += [f"{p.name} points to {x}, which is not there" for x in set(re.findall(r"\]\(([\w./-]+\.(?:md|py|json|xlsx|docx))(?:#[\w-]+)?\)", t)) if not (p.parent / x).exists()]
        wrong += [f"{p.name} names {x}, which is not in scripts" for x in set(re.findall(r"\b([a-z_]+\.py)\b", t)) if not (HERE / x).exists()]
        wrong += [f"{p.name} holds a path of one computer: {x}" for x in re.findall(r"[A-Z]:[\\/]Users[\\/][^\s`]+|/(?:Users|home)/\w[^\s`]*", t)]
    return "The skill's own pages are complete", wrong


def main():
    ready()
    if "--quick" in sys.argv:
        return
    t = time.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        jobs = [lambda: example(tmp), lambda: [case(tmp, "Meta only", ["meta", "website"])], lambda: [case(tmp, "Google only, with GA4", ["google", "ga4"])], lambda: [case(tmp, "A shop with Meta and Google, without GA4 and Tag Manager", ["google", "meta"], True)], lambda: [case(tmp, "All sources", ALL)], lambda: [first_step(tmp)], lambda: [folder()]]

        def safe(job):
            try:
                return job()
            except Exception as e:
                return [("A test could not run", [f"{type(e).__name__}: {e}"])]
        with ThreadPoolExecutor(3) as pool:
            for part in pool.map(safe, jobs):
                for name, wrong in part:
                    check(name, wrong)
    print(f"\n{sum(results)} of {len(results)} passed in {time.time() - t:.0f} seconds." + ("" if all(results) else " Do not use the skill for a client until all pass."))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
