"""Checks the finished files before the client sees them, and draws their pages so that you can look at them.

    python check.py WORK              both files, and pictures of their pages in WORK/pages
    python check.py WORK --no-pages   the same without the pictures

FAIL: must be put right. LOOK: read it and decide. The numbers are checked against each other. Whether a sentence is true, only you can tell.
"""
import html
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import kit as K
import pages as P
import tables as T
import wording as W

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DRAW = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
LEFT = re.compile(r"PLACE_WHO_GOAL|IDEA_v1|\bAPP_ID\b|\bKEYWORD\b|\{(?:result|results|Result|Results|one)\}|(?i:lorem ipsum)|\bTODO\b|\bTBD\b")
SCALE = {"lakh": 1e5, "lakhs": 1e5, "crore": 1e7, "crores": 1e7, "million": 1e6, "thousand": 1e3}
NUMBER = re.compile(r"(?<![\w.,/#])(?:[₹$£€]\s?)?(\d[\d,]*(?:\.\d+)?)(?:\s?(lakhs?|crores?|million|thousand)\b)?")
ROUGH = re.compile(r"\b(?:about|around|nearly|almost|roughly|(?:less|more|fewer) than|under|over|below|above)\s+$", re.I)  # "about 700" may be 719
WHEN = re.compile(r"\b\d{1,2}(?: (?:to|and|-|–) \d{1,2})? (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b(?: \d{4})?|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b|\b20\d\d\b")


class Result:
    def __init__(self):
        self.bad, self.look = 0, 0

    def say(self, good, what, more=(), level="FAIL", most=25):
        """One line, and the details under it when it is not good."""
        more = [str(m) for m in more]
        if good:
            print("PASS ", what)
            return
        self.bad += level == "FAIL"
        self.look += level == "LOOK"
        print(f"{level} ", what)
        for m in more[:most]:
            print("       ", m)
        if len(more) > most:
            print(f"        and {len(more) - most} more")


# ---------- the spreadsheet ----------

def formulas(wb):
    return [(ws.title, c.coordinate, c.value) for ws in wb for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=") and c.data_type == "f"]


def recalculated(path, tmp):
    """The workbook as LibreOffice works it out from the formulas alone."""
    import openpyxl
    if not P.soffice():
        return None
    bare = Path(tmp) / "bare" / "book.xlsx"
    bare.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(path)
    for ws in wb:  # only the cells are needed, and without charts this takes half the time
        ws._charts, ws._images = [], []
    wb.save(bare)  # saving this way drops the saved results
    made = P.convert(bare, Path(tmp) / "new", "xlsx")
    return openpyxl.load_workbook(made, data_only=True) if made else None


def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-6 * max(1, abs(a))
    return a == b or (a in (None, "") and b in (None, ""))


def unsaved(path, tabs):
    """Formulas without a saved result. Phones and mail previews would show them as blanks."""
    with zipfile.ZipFile(path) as z:
        return [f"{tab} {c}" for i, tab in enumerate(tabs, 1) for c in re.findall(r'<c r="([A-Z]+\d+)"[^>]*><f>[^<]*</f>(?!<v>)', z.read(f"xl/worksheets/sheet{i}.xml").decode("utf8"))]


def spreadsheet(path, sheet, ctx, again, r):
    import openpyxl
    wb, seen = openpyxl.load_workbook(path), openpyxl.load_workbook(path, data_only=True)
    f = formulas(wb)
    got = [(t, c, seen[t][c].value) for t, c, _ in f]
    r.say(not (bad := unsaved(path, wb.sheetnames)), f"Every one of {len(f):,} formulas has a saved result", bad)
    r.say(not (bad := [f"{t} {c}: {v}" for t, c, v in got if isinstance(v, str) and v.startswith("#")]), "No formula shows an error", bad)
    if again:
        r.say(not (bad := [f"{t} {c}: the file says {v}, worked out again it is {again[t][c].value}" for t, c, v in got if not same(v, again[t][c].value)]), "Worked out again from the formulas, every result is the same", bad)
    else:
        r.say(False, "LibreOffice is not here, so the formulas were not worked out a second time", level="LOOK")
    r.say(not (bad := [f"{t} {c}: {v}" for t, c, v in f if "!" in v]), "No tab depends on another tab", bad)
    texts = [(f"{ws.title} {c.coordinate}", str(c.value)) for ws in seen for row in ws.iter_rows() for c in row if isinstance(c.value, str)]
    r.say(not (bad := [f"{w}: {t[:90]}" for w, t in texts if LEFT.search(t)]), "No placeholder is left in the spreadsheet", bad)
    r.say(not [1 for _, t in texts if t == "Client logo"], "The client's logo is there", ["Put its path in brief.json as \"logo\", or write \"none\"."])
    open_to = [(w, x.strip()) for t in sheet["tabs"] for q in t["tables"] for h, *rest in [[c.get("head") if isinstance(c, dict) else c for c in q.get("columns", [])] or [""]] if "Tab to open" in rest for w, row in [(t["tab"], v) for v in q.get("rows", [])] for x in str(row[rest.index("Tab to open") + 1]).split(",") if x.strip()]
    names = {n.lower() for n in wb.sheetnames}
    r.say(not (bad := [f"{w} points to '{x}'" for w, x in open_to if x.lower() not in names]), "Every tab that the file points to exists", bad)
    gaps, closes = {}, set()
    for t in sheet["tabs"]:
        for q in t["tables"]:
            heads = [c.get("head") if isinstance(c, dict) else c for c in q.get("columns", [])]
            if t["tab"] == "Gaps" and "Gap" in heads:
                gaps.update({str(i): row[heads.index("Gap")] for i, row in enumerate([v for v in q["rows"] if any(str(x or "").strip() for x in v[1:])], 1)})
            if t["tab"] == "Recommendations" and "Closes" in heads:
                closes |= {n for row in q["rows"] for n in re.findall(r"\d+", str(row[heads.index("Closes")]))}
    if gaps:
        r.say(not (bad := [f"{n}. {g}" for n, g in gaps.items() if n not in closes]), f"Each of the {len(gaps)} gaps has a recommendation", bad)
    return seen, texts


# ---------- the Word file ----------

def document(path, r):
    z = zipfile.ZipFile(path)
    names, wrong = set(z.namelist()), []
    parts = {}
    for n in names:
        if n.endswith((".xml", ".rels")):
            try:
                parts[n] = ET.fromstring(z.read(n))
            except ET.ParseError as e:
                wrong.append(f"{n}: {e}")
    if not wrong:
        d, rel = parts["word/document.xml"], parts["word/_rels/document.xml.rels"]
        ids = {x.get("Id"): (x.get("Target"), x.get("TargetMode")) for x in rel}
        used = set(re.findall(r'r:(?:id|embed)="([^"]+)"', z.read("word/document.xml").decode("utf8")))
        wrong += [f"link or picture {i} leads nowhere" for i in used - set(ids)] + [f"missing part: {t}" for t, m in ids.values() if m != "External" and f"word/{t}" not in names]
        known = {s.get(WORD + "styleId") for s in parts["word/styles.xml"].iter(WORD + "style")}
        wrong += [f"unknown style {s}" for s in {e.get(WORD + "val") for e in d.iter() if e.tag in (WORD + "pStyle", WORD + "rStyle")} - known]
        for t in d.iter(WORD + "tbl"):
            grid = len(t.find(WORD + "tblGrid"))
            for row in t.iter(WORD + "tr"):
                cells = row.findall(WORD + "tc")
                wrong += [f"a table row has {len(cells)} cells for {grid} columns"] if len(cells) != grid else []
                wrong += ["a table cell does not end with a paragraph"] if any(list(c)[-1].tag != WORD + "p" for c in cells) else []
        pics = list(d.iter(DRAW + "docPr"))
        wrong += ["two pictures share a number"] if len({p.get("id") for p in pics}) != len(pics) else []
        wrong += [f"picture {p.get('id')} has no text for people who can't see it" for p in pics if not (p.get("descr") or "").strip()]
    r.say(not wrong, "The Word file is built correctly", wrong)
    if "word/document.xml" not in parts:
        return []
    paras = ["".join(t.text or "" for t in p.iter(WORD + "t")) for p in parts["word/document.xml"].iter(WORD + "p")]
    texts = [("Plan", p) for p in paras if p.strip()] + [("Plan, text of a picture", p.get("descr") or "") for p in parts["word/document.xml"].iter(DRAW + "docPr")]
    r.say(not [1 for _, t in texts if t == "Client logo"], "The client's logo is in the plan", ["Put its path in brief.json as \"logo\", or write \"none\"."])
    return texts


# ---------- numbers ----------

def tokens(text):
    """[(as written, value, decimals, scale, rough)] without dates."""
    t = WHEN.sub(" ", text)
    for m in NUMBER.finditer(t):
        s = m.group(1).rstrip(",").replace(",", "")
        yield m.group(0).strip() + "%" * (t[m.end():m.end() + 1] == "%"), float(s), len(s.partition(".")[2]), SCALE.get((m.group(2) or "").lower(), 1), bool(ROUGH.search(t[:m.start()]))


class Known:
    """Every number of the spreadsheet, or of one tab. A rounded one is found too: 45.8% as 46, 2,74,593 as 2.7 lakh."""
    def __init__(self, values):
        self.v = sorted(values)

    def has(self, value, decimals, scale, rough=False):
        half = max(.5 * 10 ** -decimals * scale, value * scale * .05 * rough)
        i = bisect_left(self.v, value * scale - half - 1e-9)
        return i < len(self.v) and self.v[i] <= value * scale + half + 1e-9


def counted(seen):
    """The numbers in the cells, as they are and as a share of 100."""
    v = {abs(float(c.value)) for ws in seen for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float)) and not isinstance(c.value, bool)}
    return v | {x * 100 for x in v if x <= 20}


def own(ws):
    """What an insight can say about its own tab: every number on it, two rows together, the rest of a total or of 100%, and the average of the rows."""
    out, filled = set(), {row[0].row for row in ws.iter_rows() if any(isinstance(c.value, (int, float)) for c in row)}
    for col in ws.iter_cols():
        run = []
        for c in (*col, None):
            v = c.value if c is not None else None
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                run.append(abs(float(v)))
                if "%" in c.number_format:
                    out.add(abs(1 - v))
            elif v != "–" and not (v in (None, "") and c is not None and c.row in filled):  # an empty result does not end a table
                out |= set(run)
                if 2 < len(run) <= 20:
                    *rows, last = run
                    out |= {a + b for i, a in enumerate(rows) for b in rows[:i]} | {abs(last - a) for a in rows}
                    if abs(sum(rows) - last) <= 1e-6 * max(1, last):
                        out.add(last / len(rows))
                run = []
    return out | {x * 100 for x in out if x <= 20}


def in_names(texts, ctx):
    """Numbers inside names that came with the exports, such as "45 to 54" or "Offer 50%". They count only when they are written in the same way."""
    names = {v for e in ctx.exports for d in e.data() for v in d.values() if isinstance(v, str)}
    names |= {ctx.name(v) for v in names & set(ctx.names)}
    return {n for t in texts if t in names for n, *_ in tokens(t)}


def written(texts):
    return {value * scale for t in texts for _, value, _, scale, _ in tokens(t)}


def missing(texts, known, free=(), names=(), elsewhere=None):
    out = {}
    for where, t in texts:
        for text, value, dec, scale, rough in tokens(t):
            if value * scale not in free and text not in names and not known.has(value, dec, scale, rough):
                more = " It stands on another tab." if elsewhere and elsewhere.has(value, dec, scale) else ""
                out.setdefault(f"{text}{'.' if more else ''}{more} in: {t.strip()[:100]}", where)
    return [f"{w}: {t}" for t, w in out.items()]


# ---------- both files ----------

def people(ctx):
    """Who made changes in the accounts. Their names never belong in a client file."""
    out = set()
    for e in ctx.exports:
        if e.kind.endswith("_changes"):
            for i, h in enumerate(e.head):
                if re.match(r"user|changed by|author|actor|activity by|made by|initiated by", str(h or "").strip().lower()):
                    out |= {str(q[i]).strip() for q in e.rows if i < len(q) and str(q[i] or "").strip()}
    return {p for p in out if len(p) > 3 and p.lower() not in ("google", "meta", "system", "facebook", "automatic", "google ads", "auto-apply")}


def forbidden(name, path, texts, never, r):
    bad = [f"{w}: '{n}' in: {t[:90]}" for n in sorted(never) for w, t in texts if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", t, re.I)]
    r.say(not bad, f"{name}: no staff name and nothing from \"never_write\"", bad)
    raw = " ".join(html.unescape(zipfile.ZipFile(path).read(n).decode("utf8", "ignore")) for n in zipfile.ZipFile(path).namelist() if n.endswith((".xml", ".rels")))
    r.say(not (bad := sorted(set(re.findall(r"[A-Z]:\\[^\"<]{3,80}|/(?:Users|home)/[^\"<\s]{3,80}|file:///[^\"<\s]{3,80}", raw)))), f"{name}: no file path of this computer inside", bad)
    who = [w for w in re.findall(r"<(?:dc:creator|cp:lastModifiedBy|Company)>([^<]*)<", raw) if w and w != K.AGENCY]
    r.say(not who, f"{name}: the author is {K.AGENCY or 'empty'}", who)


def slop_checker():
    """The checker of the deslop skill: copied by hand, beside this skill, or installed as a plugin. None when it is not here."""
    home = Path.home() / ".claude"
    plugins = [p for deep in ("*/*", "*/*/*", "*/*/*/*") for p in sorted((home / "plugins").glob(deep + "/skills/deslop/scripts/check.mjs"), reverse=True)]
    return next((p for p in [home / "skills/deslop/scripts/check.mjs", *K.ASSETS.parent.parent.glob("deslop*/scripts/check.mjs"), *plugins] if p.exists()), None)


def second_opinion(path):
    """The deslop skill, when it is installed, reads the finished file as well. Its main counts in one line."""
    exe, js = shutil.which("node"), slop_checker()
    if not exe or not js:
        return None
    got = subprocess.run([exe, str(js), str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    rate = re.search(r"signs per 1,000 words[^:]*: (\d+(?:\.\d+)?)", got.stdout)
    kinds = re.findall(r"^([A-Z][^:\n]{3,60}): (\d+)$", got.stdout, re.M)
    if not rate and not kinds:
        return "nothing found" if got.returncode == 0 else f"it did not run: {got.stderr.strip()[:200]}"
    return (f"{rate.group(1)} signs for every 1,000 words" if rate else "") + (". " if rate and kinds else "") + ", ".join(f"{n} {k[:1].lower() + k[1:]}" for k, n in kinds)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work, r = Path(sys.argv[1]), Result()
    sheet = K.read_json(work / "sheet.json", "sheet.json")
    ctx = T.Context(work, sheet)
    brand = ctx.brief["brand"]
    book, doc = work / f"{brand} - Ads Audit {ctx.year[1].year}.xlsx", work / f"{brand} - Plan of Action.docx"
    if not book.exists():
        sys.exit(f"{book.name} is not there yet. Run build_sheet.py first.")
    plan = K.read_json(work / "plan.json", "plan.json") if (work / "plan.json").exists() else {}
    late = [f.name for f, src in ((book, "sheet.json"), (doc, "plan.json")) if f.exists() and (work / src).exists() and f.stat().st_mtime < (work / src).stat().st_mtime]
    r.say(not late, "The files are newer than what they are made from", [f"{n} is older. Build it again." for n in late])
    out, draw = work / "pages", "--no-pages" not in sys.argv
    if draw and out.exists():
        for f in [*out.glob(f"{brand[:20]}*"), *out.glob("together *.png")]:  # only what an earlier check made
            f.unlink()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(3) as pool:
        again = pool.submit(recalculated, book, tmp)
        pdfs = [(f, pool.submit(P.convert, f, out)) for f in (book, doc) if draw and f.exists()]
        reads = [(f, pool.submit(second_opinion, f)) for f in (book, doc) if f.exists()]
        print(f"\nSPREADSHEET: {book.name}")
        seen, texts = spreadsheet(book, sheet, ctx, again.result(), r)
        never = people(ctx) | {n for n in ctx.brief.get("never_write", []) if str(n).strip()}
        forbidden("Spreadsheet", book, texts, never, r)
        numbers, mine = counted(seen), W.of_sheet(sheet, ctx.say)
        free, table = {100.0, 1.0, 2.0, 3.0}, Known(numbers)
        said, names = [x for x in mine if x[0].endswith(", insight")], in_names([t for _, t in texts], ctx)
        bad = []
        for w, t in said:
            tab = next(q for q in sheet["tabs"] if ctx.say(q["tab"]) == w[:-len(", insight")])
            if any(q.get("from") for q in tab["tables"]):  # it has numbers of its own, so the insight is about these
                typed = written([str(c) for q in tab["tables"] for row in q.get("rows", []) for c in row])
                bad += missing([(w, t)], Known(own(seen[ctx.say(tab["tab"])]) | typed), free, names, table)
            else:
                bad += missing([(w, t)], table, free, names)
        r.say(not bad, "Every number in an insight stands on its own tab", ["Correct it, or make sure that it is worked out rightly from the tables:", *bad], "LOOK")
        typed = [x for x in mine if x not in said]
        r.say(not (bad := missing(typed, table, free, names)), "Every number typed by hand stands in a table", ["Fine for an aim, or for something you saw on a screen. Check the others:", *bad], "LOOK")
        ptexts = []
        if doc.exists():
            print(f"\nPLAN: {doc.name}")
            ptexts = document(doc, r)
            forbidden("Plan", doc, ptexts, never, r)
            brief = [str(v) for v in ctx.brief["focus"] + ctx.brief["year"]] + [str(x) for x in plan.get("inputs", [])]
            known = Known(numbers | written([t for _, t in texts]) | written(brief))
            ours = ptexts + [x for x in W.of_plan(plan) if ", picture " in x[0]]
            r.say(not (bad := missing(ours, known)), "Every number in the plan and its pictures is in the spreadsheet or in \"inputs\"", ["Correct it, or add it to \"inputs\" in plan.json with where it comes from:", *bad])
        else:
            r.say(False, "There is no plan of action yet", level="LOOK")
        print("\nWORDING")
        for name, part in (("Spreadsheet", mine), ("Plan", W.of_plan(plan) if plan else [])):
            if part:
                _, rate, stop = W.report(name, part, 4)
                r.bad += bool(stop)
                r.look += rate > 5
        for f, got in reads:
            if text := got.result():
                print(f"  The deslop skill on {f.name}: {text}")
        if not any(got.result() for _, got in reads):
            print("  The deslop skill is not installed here, so only the skill's own list was used.")
        if draw:
            print("\nPAGES")
            for f, got in pdfs:
                if pdf := got.result():
                    n = len(P.pictures(pdf, out, 1.3))
                    print(f"  {f.name}: {n} pages")
                    if f == doc:
                        r.say(5 <= n <= 11, f"The plan has {n} pages", ["Most plans need 7 to 9. Cut before you polish."], "LOOK")
                else:
                    r.say(False, f"{f.name} could not be drawn. Open it and look at every page", level="LOOK")
            if any(got.result() for _, got in pdfs):
                P.together(sorted(out.glob(f"{brand[:20]}*Ads Audit*.png")), out)
                print(f"  Look at every page in {out}. \"together\" shows six pages of the spreadsheet at a time.")
    print(f"\n{'READY for a last read by you.' if not r.bad else f'NOT READY: {r.bad} things must be put right.'}" + (f" {r.look} more to look at." if r.look else ""))
    sys.exit(1 if r.bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
