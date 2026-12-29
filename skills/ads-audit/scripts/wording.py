"""Finds words that make a client file look machine-made, unfinished or hard to read, and quotes them.

    python wording.py WORK          the words you wrote in sheet.json and plan.json
    python wording.py FILE.txt      any other text

A finding is a question, not an order. Rules, examples and the order of work are in references/deslop.md.
"""
import json
import re
import sys
from pathlib import Path


def any_of(words):
    return re.compile(rf"\b(?:{words})\b", re.I)


LEFT = "Left over from a template or a chat"
# level, name, what to do, patterns. "sign": counted per 1,000 words. "cut": a line the client may not need. "stop": never in a client file.
FAMILIES = [
    ("stop", LEFT, "Fill it in or delete it.", [
        any_of(r"I hope this helps|as an AI|as a language model|feel free to|let me know if you|here(?:'s|’s| is) (?:a|an|the|your) (?:revised|updated|draft|polished|rewritten)"), any_of(r"lorem ipsum|to be filled in"),
        re.compile(r"\b(?:TODO|TBD|XX+|PLACE_WHO_GOAL\w*|IDEA_v1|APP_ID|KEYWORD)\b"), re.compile(r"\[(?:your|insert|client|brand|company|name|date|link|add|enter|x+)\b[^\]\n(]{0,40}\](?!\()", re.I), re.compile(r"\{(?:result|results|Result|Results|one)\}")]),
    ("stop", "Blame", "Say what is missing, not whose fault it was.", [any_of(r"(?:previous|old|last|former|earlier|other) (?:agency|team|vendor|partner)|mistakes?|blam\w+|careless\w*|incompeten\w+|negligen\w+|poorly managed|badly managed|messed up")]),
    ("stop", "Words about the tool that wrote it", "The client reads this as the agency's own work.", [any_of(r"Claude|ChatGPT|GPT-\d|Gemini says|evidence grade|confidence (?:level|score)|this skill")]),
    ("sign", "Dash as a connector", "Full stop, comma, colon or brackets.", [re.compile(r"—|(?<=\w) (?:–|--) (?=\w)")]),
    ("sign", "Exclamation mark or emoji", "Take it out.", [re.compile(r"!(?!=)|[\U0001F300-\U0001FAFF\u2600-\u27BF]")]),
    ("sign", "Stock word", "Use the plain word, or say what really happens.", [any_of(
        r"delv\w+|tapestry|pivotal|leverag\w+|seamless\w*|robust|foster(?:s|ed|ing)?|underscor\w+|showcas\w+|elevat\w+|empower\w*|streamlin\w+|landscape|realm|intricate|vibrant|multifaceted|nuanced?|holistic\w*|transformative|comprehensive\w*|crucial\w*|enhanc\w+|profound\w*|resonat\w+|embark\w*|"
        r"meticulous\w*|synerg\w+|compelling|innovative|unparalleled|actionable|curated|bespoke|supercharg\w+|spearhead\w*|bolster\w*|invaluable|facilitat\w+|utili[sz]\w+|optimi[sz]\w+|groundbreaking|revolutioni[sz]\w+|effortless\w*|game[- ]chang\w+|cutting[- ]edge|state[- ]of[- ]the[- ]art|world[- ]class|best[- ]in[- ]class|"
        r"data[- ]driven|low[- ]hanging fruit|move the needle|deep dive|double down|paradigm|ecosystem|scalable|impactful|key takeaways?|significant(?:ly)?")]),
    ("sign", "Stock phrase", "Cut it. Keep the rest of the sentence if it still says something.", [any_of(
        r"in today(?:'s|’s) \w+|when it comes to|at the end of the day|plays? an? (?:\w+ )?(?:crucial|vital|key|important|critical) role|testament to|(?:to|at) the next level|unlock\w* (?:the |your |new |full |more )*(?:power|potential|value|growth|opportunit\w+)|pav\w+ the way|sets? the stage|stay\w* ahead of|"
        r"a wide (?:range|variety|array) of|a (?:myriad|plethora) of|peace of mind|one[- ]stop|in order to|due to the fact that|it(?:'s|’s| is) (?:important|worth|essential) (?:to note|noting|to remember)|with regards? to|on a (?:daily|weekly|monthly|regular) basis|serves? as an?|boasts?|whether you(?:'re|’re| are)")]),
    ("sign", "\"Not X, but Y\"", "Say Y. Mention X only if somebody believes it.", [re.compile(r"\bnot (?:just|only|merely|simply)\b[^.?!\n]{1,90}?\b(?:but|it's|it’s|it is)\b", re.I), re.compile(r"\b(?:isn't|isn’t|aren't|aren’t|is not|it's not|it’s not) (?:just |only |merely )?about [^.?!\n]{1,70}[,;.] (?:it's|it’s|it is|they're|but)\b", re.I)]),
    ("sign", "A half sentence with -ing at the end", "Cut it, or make it a sentence with a fact in it.", [re.compile(r", (?:thus |thereby |ultimately |further |while )?(?:\w+ly )?(?:ensuring|enabling|allowing|making|helping|leading|driving|creating|resulting|reducing|increasing|improving|highlighting|reflecting|indicating|suggesting|providing|causing|boosting|maximi[sz]ing|positioning|reinforcing|strengthening)\b[^.?!\n]{0,60}", re.I)]),
    ("sign", "Signpost at the start", "Delete the opener.", [re.compile(r"(?:^|(?<=[.!?:] ))(?:Moreover|Furthermore|Additionally|In addition|In conclusion|In summary|To summari[sz]e|Ultimately|Overall|Importantly|Notably|Consequently|That said|That being said|With that in mind),", re.M)]),
    ("sign", "Staged hook", "State the point without the set-up.", [any_of(r"here(?:'s|’s| is) (?:the thing|why (?:it|this|that) matters|what (?:most|nobody))|let that sink in|let(?:'s|’s) (?:dive|explore|face it|unpack|break it down)|ready to (?:transform|unlock|elevate|scale)|say goodbye to|gone are the days"), re.compile(r"\b(?:the|and the) (?:result|catch|best part|bottom line|problem|good news)\?", re.I)]),
    ("sign", "Nobody named", "Name the source or drop the claim.", [any_of(r"(?:experts?|analysts?|marketers) (?:say|agree|suggest|believe)|(?:studies|research|reports|surveys) (?:show|suggest|indicate|reveal)s?|it is widely|industry (?:standards?|best practices?|benchmarks?)")]),
    ("cut", "Doubt or a gap in the data", "Cut it, unless it changes how a number is read. Then say it once, beside the number.", [any_of(
        r"(?:not|never) (?:yet |been |fully )*(?:verified|supplied|provided|confirmed|proven|available|established)|unverified|unconfirmed|unavailable|to be confirmed|(?:can't|can’t|cannot|could not|does not|doesn't|did not) (?:\w+ )?(?:prove|confirm|verify|be verified|be confirmed)|subject to|where available|assuming that|it is possible that|appears? to|seems? to|we (?:assume|think|believe|suspect)|may or may not")]),
    ("cut", "Notes on how the work was done", "The client needs the finding, not the file it came from.", [re.compile(r"[\w()-]+\.(?:csv|xlsx?|json|tsv)\b", re.I), any_of(r"exports?|exported|screenshots?|scraped|reconcil\w+|dedup\w+|data (?:pull|extract)\w*|sanity check|as supplied|view[- ]only|our (?:own )?(?:checks?|method|methodology)|part(?:ial)? day")]),
    ("cut", "Ad words this reader may not know", "Use plain words, or explain the word once.", [re.compile(r"\b(?:CTR|CPC|CPM|CPA|CPL|CPI|CVR|ROAS|ROI|CAC|LTV|KPIs?|CRO|TOFU|MOFU|BOFU|CAPI|SKAN|MMP|ABO|CBO|ASC|SEM|ToFu|BoFu)\b"), any_of(r"lookalikes?|look[- ]alikes?|retarget\w*|remarketing|funnel|impressions?|attribution|conversion rate|bounce rate|learning phase|value[- ]based|bid strategy|ad groups?|incremental\w*|cannibali[sz]\w+|segment(?:s|ed|ation)?|touchpoints?")]),
]
SPELL = re.compile(r"(?<![#@/.\w])(?:(?:organi|reali|recogni|prioriti|customi|speciali|summari|minimi|maximi|standardi|personali|categori|finali|moneti|emphasi)z(?:e|es|ed|ing|ation)|analyz(?:e|es|ed|ing)|(?:color|favor|behavior|labor|honor|neighbor|center|theater|catalog|enroll|fulfill|traveler|traveling|modeling|labeled|canceled)s?)\b", re.I)
LONG = 28


def words(text):
    return re.findall(r"[^\W_][\w'’-]*", text)


def bare(text):
    """Without quoted lines, which are the client's own words, without links and without the name of a Google feature."""
    return re.sub(r"(?i:enhanced conversions)|\"[^\"\n]{2,200}\"|“[^”\n]{2,200}”|https?://\S+|\S*utm_\S+", " ~ ", text)


def find(texts):
    """[(level, name, advice, where, quote)] for [(where, text)]."""
    out = []
    for where, text in texts:
        plain = bare(text)
        for level, name, advice, patterns in FAMILIES:
            src = text if name == LEFT else plain  # a placeholder can sit inside a link
            for p in patterns:
                for m in p.finditer(src):
                    a, b = max(0, m.start() - 34), m.end() + 34
                    out.append((level, name, advice, where, f"{'...' if a else ''}{src[a:b].strip()}{'...' if b < len(src) else ''}".replace("\n", " ")))
        for m in SPELL.finditer(plain):
            out.append(("cut", "US spelling", "Indian and UK spelling, except in names.", where, m.group()))
        for s in re.split(r"(?<=[.?!])\s+|\n+", plain):
            if len(words(s)) > LONG:
                out.append(("cut", f"Sentence of more than {LONG} words", "Make it two.", where, s.strip()[:110]))
    return out


# ---------- the words a person wrote ----------

def of_sheet(sheet, say=lambda t: t):
    """Titles, insights, notes and typed cells. Names that come from the platforms are not ours to correct."""
    out = []
    for t in sheet.get("tabs", []):
        if not str(t.get("insight") or "").strip():
            continue
        tab = say(t["tab"])
        out += [(f"{tab}, {k}", say(str(t[k]))) for k in ("title", "question", "insight") if t.get(k)]
        for q in t["tables"]:
            name = f"{tab}, {say(q.get('title') or 'table')}"
            out += [(f"{name}, {k}", say(q[k])) for k in ("title", "note") if q.get(k)]
            heads = [c.get("head", "") if isinstance(c, dict) else c for c in q.get("columns", [])]
            for i, r in enumerate(q.get("rows") or [], 1) if "rows" in q and "from" not in q else []:
                out += [(f"{name}, row {i}", say(v)) for h, v in zip(heads, r) if isinstance(v, str) and v.strip() and h != "Now"]  # "Now" holds the client's own wording
            for c in q.get("columns", []):
                if isinstance(c, dict) and "text" in c:
                    out += [(f"{name}, {k}", say(v)) for k, v in c["text"].items() if str(v).strip()]
            out += [(f"{name}, chart", say(c["title"])) for c in q.get("charts") or [] if c.get("title")]
    return out


LAYOUT = {"name", "kind", "icon", "icon_on", "colour", "colours", "fmt", "tab", "table", "column", "side", "picture", "shot", "logo", "highlight", "only", "names", "html", "size"}


def inside(v):
    """Every text inside a picture's description, without the settings."""
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for x in v:
            yield from inside(x)
    elif isinstance(v, dict):
        for k, x in v.items():
            if k not in LAYOUT:
                yield from inside(x)


def of_plan(plan):
    out, part = [("title", str(plan.get("title", ""))), ("subtitle", str(plan.get("subtitle", "")))], "start"
    unmark = lambda t: re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", str(t).replace("**", ""))
    for b in plan.get("blocks", []):
        for k in ("h1", "h2", "p", "note"):
            if k in b:
                part = unmark(b[k])[:40] if k in ("h1", "h2") else part
                out.append((part, unmark(b[k])))
        out += [(part, unmark(x)) for x in b.get("bullets", [])]
        if "table" in b:
            out += [(f"{part}, table", unmark(x)) for r in [b["table"]["header"], *b["table"]["rows"]] for x in r if str(x).strip()]
        if "fig" in b:
            out += [(f"{part}, picture {b['fig'].get('name', '')}", x) for x in inside(b["fig"]) if x.strip()]
    return out


def report(name, texts, most=6):
    """Prints the findings and returns (words, signs per 1,000 words, findings that must go)."""
    got, n = find(texts), sum(len(words(t)) for _, t in texts)
    signs = [g for g in got if g[0] == "sign"]
    rate = 1000 * len(signs) / max(1, n)
    print(f"{name}: {n:,} words, {len(signs)} signs of machine writing, {rate:.1f} for every 1,000 words (5 or fewer is fine)")
    for fam in dict.fromkeys(g[1] for g in got):
        part = [g for g in got if g[1] == fam]
        print(f"  {'FAIL' if part[0][0] == 'stop' else 'LOOK'}  {fam} ({len(part)}). {part[0][2]}")
        for g in part[:most]:
            print(f"        {g[3]}: {g[4]}")
        if len(part) > most:
            print(f"        and {len(part) - most} more")
    return n, rate, [g for g in got if g[0] == "stop"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    p = Path(sys.argv[1])
    if p.is_file():
        bad = report(p.name, [(f"line {i}", t) for i, t in enumerate(p.read_text(encoding="utf-8-sig").split("\n"), 1) if t.strip()], 40)[2]
    else:
        import kit as K
        import tables as T
        bad, sheet = [], K.read_json(p / "sheet.json", "sheet.json") if (p / "sheet.json").exists() else {}
        if sheet:
            bad += report("Spreadsheet", of_sheet(sheet, T.Context(p, sheet).say), 40)[2]
        if (p / "plan.json").exists():
            bad += report("Plan", of_plan(json.loads((p / "plan.json").read_text(encoding="utf-8-sig"))), 40)[2]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
