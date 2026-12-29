"""Writes the first draft of the audit: every tab this use case can fill, with its tables described and its insight left blank.

    python draft.py WORK                  writes WORK/sheet.json (never overwrites it) and WORK/tables.txt
    python draft.py WORK --print          writes tables.txt again after a change in sheet.json
    python draft.py WORK --add "Tab"      puts back a tab you deleted, as the draft had it

sheet.json is yours to edit: write the insights, fill in the typed tables, rename groups, delete what has nothing to say.
"""
import json
import re
import sys
from pathlib import Path

import catalog as C
import exports as X
import kit as K
import tables as T

NAMES = {"Cross-network": "Performance Max, all places", "Google Display Network": "Display, ads in apps and on websites", "Audience Network native, banner and interstitial": "Audience Network, ads inside other apps",
         "Audience Network rewarded video": "Audience Network, videos for a reward", "Search partners": "Search partner websites"}
KINDS = ("google_networks", "meta_placements", "google_campaigns", "google_channels")
HOURS = {name: [str(h) for h in range(a, b)] for name, a, b in (("Midnight to 6 am", 0, 6), ("6 am to 10 am", 6, 10), ("10 am to 2 pm", 10, 14), ("2 pm to 6 pm", 14, 18), ("6 pm to 9 pm", 18, 21), ("9 pm to midnight", 21, 24))}
FORM = r"register|registr|sign-?up|signup|cart|checkout|book|enquir|inquir|quote|apply|form|otp|verify|payment|thank|success|confirm|complete"

CHECKS = [  # source, what, where, what to look for (printed on screen only)
    ("google", "What Google Ads counts as a result", "Google Ads", "main actions only, no page view or button click among them, nothing counted twice"),
    ("google", "Main and secondary actions", "Google Ads", "one main action per goal, the rest secondary"),
    ("google", "Goals used by each campaign", "Google Ads", "account default or its own, and whether that fits the campaign"),
    ("google", "Auto-tagging and the Google click ID", "Google Ads", "on, and still in the link when the page has loaded"),
    ("google", "Enhanced conversions and offline sales", "Google Ads", "on, or sales sent back to Google"),
    ("google", "Consent signals", "Google Ads", "arriving, where the law asks for them"),
    ("meta", "Pixel on the website", "Meta Events Manager", "active, with the same ID that is on the page"),
    ("meta", "Events Meta receives", "Meta Events Manager", "the real result among them, last time received, no doubles"),
    ("meta", "Conversions API", "Meta Events Manager", "sending, with an event ID so that nothing counts twice"),
    ("meta", "Custom conversions", "Meta Events Manager", "each one still receives data, and what it counts"),
    ("meta", "What the ad sets are asked to bring", "Meta Ads Manager", "the event behind each ad set, against the real result"),
    ("ga4", "Key events", "GA4", "only real results, not scrolls or visits"),
    ("ga4", "How long GA4 keeps details", "GA4", "2 or 14 months"),
    ("ga4", "Links to Google Ads, Search Console and Play", "GA4", "linked"),
    ("ga4", "Own team's visits and test traffic", "GA4", "filtered out"),
    ("ga4", "Payment and login sites in the sources", "GA4", "left out as sources, one visit kept across domains"),
    ("gtm", "Live tags and their IDs", "Tag Manager", "each ID belongs to this brand, nothing fires twice"),
    ("gtm", "When the result tag fires", "Tag Manager", "after the result is real, not on the button"),
    ("gtm", "Changes not yet published", "Tag Manager", "how many, since when"),
    ("website", "Tags on the live page", "Website", "seen in the public tag file and with a test click ID"),
    ("website", "Ad source kept with the lead or order", "Website", "UTMs and click IDs saved with each one"),
    ("stores", "Installs and actions in the app", "App", "sent to Google and Meta, with the names the app really uses"),
]
PAGE = [("First words on the screen", "what it is, for whom, where"), ("What the page asks first", "a reason before the phone number"), ("Price", "seen before the form or not"), ("Proof", "reviews, numbers, faces that are real"),
        ("Local feel", "language, places, people"), ("Claims", "each one can be proved, and is the same as in the ads"), ("Buttons and pop-ups", "nothing covers the form"), ("Speed", "on a slow phone"), ("After the form", "what happens next, and how soon")]
STORE = [("Stars and reviews", "against the others in the market"), ("Replies to reviews", "how many, how fast"), ("First two pictures", "say what the app gives"), ("Listing text", "names the places and the people it is for"), ("Data safety note", "agrees with what the app really asks for")]


def plain(name):
    """An ad's name without spaces and signs, so that a file name can match it."""
    return re.sub(r"[^\w]+", "", str(name).lower())


class Draft:
    def __init__(self, ctx):
        self.c, self.b, self.have = ctx, ctx.brief, set(ctx.brief["have"])
        self.src = [s for s in ("google", "meta") if s in self.have and any(e.source == s and e.rows for e in ctx.exports)]
        self.ga4 = "ga4" in self.have and any(e.source == "ga4" and e.rows for e in ctx.exports)
        self.year = ctx.year[1].year
        core = self.b.get("core_markets") or {}
        self.first, self.second = core.get("primary") or [], core.get("secondary") or []
        self.markets = {**{m: [m] for m in self.first + self.second}, **(core.get("names") or {})}
        self.ads = [n for n in ("Google Ads", "Meta Ads") if n.split()[0].lower() in self.src]

    # ---------- what the exports hold ----------

    def fields(self, kind):
        return set().union(*(e.fields() for e in self.c.exports if e.kind == kind), set())

    def real(self, src, metric="results"):
        return self.c.count.get(src, "results") if metric == "results" else metric

    def find(self, src, by, metrics=("spend",), dates="focus", prefer=()):
        """The kind of report that holds these fields, best dates first."""
        when, got = self.c.dates(dates), []
        for e in self.c.exports:
            if e.source == src and e.kind and e.rows and set(by) | {self.real(src, m) for m in metrics} <= e.fields():
                fit = X.usable(e, self.b, when)
                got.append((fit >= 2, prefer.index(e.kind) if e.kind in prefer else 99, fit, -(e.total("spend") or 0), e.kind))
        return min(got)[-1] if got else None

    def main(self, src, by, metrics=("spend",), dates="focus"):
        return self.find(src, by, metrics, dates, [f"{src}_{k}" for k in ("daily", "campaigns", "adsets", "groups", "ads", "networks")])

    def about(self, src, field):
        """Where to read a campaign's status, type or goal: the report that knows most campaigns."""
        order = [f"{src}_campaigns", f"{src}_settings", f"{src}_ads", f"{src}_adsets", f"{src}_daily"]
        if field != "status":
            return self.find(src, ["campaign", field], (), "year", []) if not self.find(src, ["campaign", field], ("spend",), "year") else self.find(src, ["campaign", field], ("spend",), "year")
        return self.find(src, ["campaign", field], ("spend",), "year", order) or self.find(src, ["campaign", field], (), "year", order)

    def counted(self, src):
        """Can this platform's results be added up? Meta mixes link clicks, installs and leads in one column."""
        m = self.real(src)
        es = [e for e in self.c.exports if e.source == src and m in e.cols and any(d.get(m) for d in e.data())]
        if src == "meta" and m == "results":
            kinds = {d.get("asks_for") for e in es for d in e.data() if d.get("asks_for")}
            return bool(es) and len(kinds) == 1
        return bool(es)

    def holds(self, kind, metric):
        return any(e.kind == kind and (e.total(metric) or 0) > 0 for e in self.c.exports)

    def cols(self, src, kind, share=True):
        """The columns worth showing for one platform's report."""
        f, out = self.fields(kind), ["spend", "share"] if share else ["spend"]
        res = self.counted(src) and self.real(src) in f
        if self.holds(kind, "clicks"):
            out += ["clicks", "cpc"]
        if src == "meta" and self.holds(kind, "page_opens"):
            out += ["page_opens"] + ([] if res else ["page_open_rate"]) + ["cost_per_page_open"]
        if res:
            out += ["results", "cost_per_result"]
        if "value" in f and self.holds(kind, "value"):
            out += ["value", "roas"]
        return out

    def seen(self, src, field, dates="focus", kind=None, where=None):
        """[(name, spend)] of a field, most spend first."""
        kind = kind or self.main(src, [field], dates=dates)
        if not kind:
            return []
        out = {}
        try:
            for d in self.c.rows(kind, [field], ["spend"], self.c.dates(dates), "", where):
                if d[field] not in ("", None):
                    out[d[field]] = out.get(d[field], 0) + (d.get("spend") or 0)
        except T.Missing:
            return []
        return sorted(out.items(), key=lambda q: -q[1])

    def table(self, src, by, title, kind=None, **more):
        kind = kind or self.main(src, [by])
        if not kind:
            return None
        cols = more.pop("columns", None) or self.cols(src, kind)
        res = "results" in cols
        second = ("{Results} by " if res else "Clicks by ") + more.pop("what", "row")
        t = {"title": title, "from": kind, "by": by, "columns": more.pop("before", []) + cols}
        chart = more.pop("chart", "hbar")
        if chart:
            t["charts"] = [{"kind": chart, "title": f"Spend by {second.split(' by ')[1]}", "series": "spend"}] + ([{"kind": chart, "title": second, "series": "results" if res else "clicks"}] if res or "clicks" in cols else [])
        return {**t, **more}

    def neutral(self, by):
        """The real result day by day, as GA4 counts it, when brief.json names the event. A month needs the whole year, or two days would look like a bad month."""
        ev, when = self.b.get("ga4_event"), self.c.year if by == "month" else self.c.focus
        if self.ga4 and ev and any(e.kind == "ga4_daily" and {by, "event"} <= e.fields() and X.usable(e, self.b, when) < 2 and any(d["event"] == ev for d in e.data()) for e in self.c.exports):
            return [{"metric": "events", "from": "ga4_daily", "where": {"event": ev}, "head": "{Results}, counted by GA4"}]
        return []

    def split(self, metric="spend", total="Both"):
        both = len(self.ads) > 1
        return {"metric": metric, "split": "ad_platform", "order": self.ads, **({"add": total} if both else {}), **({} if both else {"head": "Spend" if metric == "spend" else "{}"})}

    # ---------- tabs ----------

    def summary(self):
        lines = []
        for s in self.src:
            if k := self.main(s, [], ["spend"], "year"):
                lines.append({"name": f"Spend on {'Google' if s == 'google' else 'Meta'} Ads", "metric": "spend", "from": k})
        if len(lines) == 2:
            lines.append({"name": "Spend on both", "metric": "spend", "from": [q["from"] for q in lines]})
        for s in self.src:
            if self.counted(s) and (k := self.main(s, [], ["results"], "year")):
                lines.append({"name": f"{{Results}}, as {'Google Ads' if s == 'google' else 'Meta'} counts them", "metric": "results", "from": k})
            if (k := self.main(s, [], ["value"], "year")) and self.holds(k, "value"):
                lines.append({"name": f"Sales value, as {'Google Ads' if s == 'google' else 'Meta'} counts it", "metric": "value", "from": k})
        if self.ga4 and (k := self.find("ga4", ["source"], ["results"])):
            lines.append({"name": "{Results} from every source, counted by GA4", "metric": "results", "from": k})
        g, m = "google" in self.src, "meta" in self.src
        q = [("Which platform is working?", "Platforms", g and m), ("Which inventory is working?", "Inventory", True), ("What was working?", "What worked", True), ("What was not working?", "What did not work", True),
             ("What does Google Ads show?", "The Google tabs", g), ("What does Meta show?", "The Meta tabs", m), ("What do GA4 and Tag Manager show?" if "gtm" in self.have else "What does GA4 show?", "Results by source, Tracking", self.ga4 or "gtm" in self.have),
             ("What are the gaps?", "Gaps", True), ("What should we do?", "Recommendations", True), ("What should we test?", "A-B tests", True)]
        rows = [[f"{i}. {a}", "", b] for i, (a, b) in enumerate([(a, b) for a, b, ok in q if ok], 1)]
        names = [n.split()[0] for n in self.ads] + (["GA4"] if "ga4" in self.have else []) + (["Tag Manager"] if "gtm" in self.have else [])
        return dict(tab="Summary", title=f"Ads audit {self.year}: " + (", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]), question="What do the accounts tell us, in one page?",
                    look="Write this tab last. The insight is the whole story in one or two sentences: what brings the result, what broke, what it cost.",
                    tables=[{"title": "The numbers", "totals": lines, "note": ""}, {"title": "Short answers", "columns": [{"head": "Question", "w": 40}, {"head": "Short answer", "w": 78}, {"head": "Tab to open", "w": 28}], "rows": rows, "answer": 1}])

    def platforms(self):
        if len(self.src) < 2:
            return None
        k = [self.main(s, []) for s in self.src]
        cols = ["spend", "share", "clicks", "cpc"]
        if self.ga4 and self.find("ga4", ["source"], ["results"]):
            src = self.find("ga4", ["source"], ["results", "sessions"]) or "ga4_sources"
            cols += [{"metric": "sessions", "from": src, "head": "Visits, counted by GA4", "where": {}}, {"metric": "results", "from": src, "head": "{Results}, counted by GA4", "where": {}}, "cost_per_result", "per_visit"]
            if self.holds(src, "value"):
                cols += [{"metric": "value", "from": src, "head": "Sales value, counted by GA4", "where": {}}, "roas"]
            charts = [{"kind": "bar", "title": "Share of spend", "series": "share"}, {"kind": "bar", "title": "{Results}, counted by GA4", "series": "results"}]
            note = "Visits and {results} are counted by GA4, one rule for both platforms."
        else:
            if any(self.counted(s) for s in self.src):
                cols += [{"metric": "results", "head": "{Results}, as each platform counts them"}]
                if any(self.holds(q, "value") for q in k):
                    cols += [{"metric": "value", "head": "Sales value, as each platform counts it"}, "roas"]
            cols += [{"head": "How it counts", "w": 44, "text": {n: "" for n in self.ads}}]
            charts = [{"kind": "bar", "title": "Spend", "series": "spend"}, {"kind": "bar", "title": "Cost per click", "series": "cpc"}]
            note = "Each platform counts in its own way, and both can count the same person, so the two numbers are not added up."
        year = {"title": f"Whole of {self.year}", "from": [self.main(s, [], dates="year") for s in self.src], "by": "ad_platform", "dates": "year", "columns": ["spend", "share"] + ([{"count": "first", "head": "First ad"}, {"count": "days"}] if all("date" in self.fields(self.main(s, [], dates="year")) for s in self.src) else []) + [{"head": "What took the most money", "w": 60, "text": {n: "" for n in self.ads}}]}
        return dict(tab="Platforms", title="Google and Meta side by side", question="Which platform is working?", look="Same dates and one neutral count for both. With GA4, judge on GA4. Without it, say what each platform counts and ask the client for real {results} by source. Say how many have no ad name at all.",
                    tables=[{"title": "Last three months", "from": k, "by": "ad_platform", "columns": cols, "note": note, "charts": charts, **({} if self.ga4 else {"total": ""})}, year])

    def months(self):
        k = [q for s in self.src if (q := self.main(s, ["month"], dates="year"))]
        if not k:
            return None
        cols = [self.split()] + self.neutral("month")
        for s in self.src:
            if self.counted(s) and (r := self.main(s, ["month"], ["results"], "year")):
                cols.append({"metric": "results", "from": r, "head": "{Results}, as " + ("Google counts" if s == "google" else "Meta counts"), "where": {}})
        cols.append({"head": "What was going on", "w": 56, "text": {}})
        two = [{"kind": "stack" if len(self.ads) > 1 else "bar", "title": "Ad spend by month", "series": self.ads if len(self.ads) > 1 else "spend", "labels": len(self.ads) == 1}]
        res = [self.c.say(c["head"], c["from"].split("_")[0]) for c in cols if c.get("metric") in ("results", "events")]
        if res:
            two.append({"kind": "bar", "title": "{Results} by month", "series": res})
        return dict(tab=f"{self.year} by month", title="The year month by month", question=f"How did {self.year} go?", look="When did each platform start and stop, and when did counting start? A month before counting began cannot be compared.",
                    tables=[{"title": "", "from": k, "by": "month", "dates": "year", "columns": cols, "charts": two}])

    def weeks(self):
        k = [q for s in self.src if (q := self.find(s, ["week"], prefer=[f"{s}_daily"]))]
        if not k:
            return None
        cols = [self.split()] + self.neutral("week")
        for s in self.src:
            if self.counted(s) and (r := self.find(s, ["week"], ["results"], prefer=[f"{s}_daily"])):
                cols.append({"metric": "results", "from": r, "head": "{Results}, as " + ("Google counts" if s == "google" else "Meta counts"), "where": {}})
        res = [self.c.say(c["head"], c["from"].split("_")[0]) for c in cols if c.get("metric") in ("results", "events")]
        cols.append({"head": "What happened", "w": 70, "text": {}})
        charts = [{"kind": "line", "title": "{Results} per week", "series": res}] if res else []
        charts.append({"kind": "stack" if len(self.ads) > 1 else "bar", "title": "Ad spend per week", "series": self.ads if len(self.ads) > 1 else "spend", "labels": len(self.ads) == 1, "rows": 14})
        return dict(tab="Week by week", title="The last three months week by week", question="What happened, and what changed it?", look="Put the change history beside the weeks. Which change came right before a rise or a fall? Check season, sales and stock before you name a cause.",
                    tables=[{"title": "", "from": k, "by": "week", "columns": cols, "charts": charts},
                            {"title": "The main changes, in date order", "columns": [{"head": "Date", "w": 13}, {"head": "Platform", "w": 14}, {"head": "What was changed", "w": 66}, {"head": "What followed", "w": 62}], "rows": []}])

    def inventory(self):
        out = []
        if "google" in self.src and (k := self.find("google", ["network"], prefer=["google_networks"])):
            out.append(self.table("google", "network", "Google", k, what="place", top=8))
        if "google" in self.src and (k := self.find("google", ["channel"])):
            out.append(self.table("google", "channel", "Google: inside Performance Max and Demand Gen", k, what="channel", chart=None, top=8))
        if "meta" in self.src and (k := self.find("meta", ["place"], prefer=["meta_placements"])):
            out.append(self.table("meta", "place", "Meta", k, what="place", top=8))
        return dict(tab="Inventory", title="Where the ads were shown", question="Which inventory is working?", look="Which places give the real result at a fair cost, and which only give cheap clicks? Check clicks against page opens before you praise a cheap place.", tables=out)

    def goals(self):
        ask = {}
        for s in self.src:
            f = "objective" if s == "meta" else "campaign_type"
            for e in self.c.exports:
                if e.source == s and {"campaign", f} <= e.fields():
                    for d in e.data():
                        if d["campaign"] and d[f]:
                            name = d[f] if s == "meta" else {"App": "App installs", "Search": "Searches on Google", "Shopping": "{Results}", "Performance Max": "{Results}", "Video": "Video views"}.get(d[f], f"{d[f]} ads")
                            name = self.c.words["Results"] if name in ("{Results}", "Sales or sign-ups") else name
                            ask.setdefault(name, []).append(d["campaign"]) if d["campaign"] not in ask.get(name, []) else None
        k = [q for s in self.src if (q := self.main(s, ["campaign"]))]
        if not ask or not k:
            return None
        cols = [{"head": "What it means", "w": 44, "text": {}}, self.split(), "share", {"head": "What came of it", "w": 50, "text": {}}]
        return dict(tab="Ad goals", title="What the ads were asked to bring", question="How was the money split by goal?", look="The platform finds people who do what the ad set asks for. Is the goal the real result, or only a click? Correct the groups first: they are guessed from each campaign's type and objective.",
                    tables=[{"title": "", "from": k, "by": "campaign", "head": "Goal", "groups": ask, "columns": cols, "charts": [{"kind": "hstack" if len(self.ads) > 1 else "hbar", "title": "Ad spend by goal", "series": self.ads if len(self.ads) > 1 else "spend", "labels": len(self.ads) == 1}]}])

    def core(self):
        if not self.markets:
            return None
        k = [q for s in self.src if (q := self.find(s, ["region"], prefer=[f"{s}_regions"]))]
        if not k:
            return None
        cols = [self.split(), "share"]
        note = ""
        if len(self.src) == 1 and self.counted(self.src[0]) and self.real(self.src[0]) in self.fields(k[0]):
            cols += ["results", "results_share", "cost_per_result"]
        elif self.ga4 and (q := self.find("ga4", ["region"], ["results"])):  # GA4 counts people from every source here, so a cost per result would look too low
            cols += [{"metric": "results", "from": q, "where": {}, "head": "All {results}, counted by GA4"}, "results_share"]
            note = "These are all {results} in GA4, from ads and from everywhere else."
        names = self.first + self.second
        what = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
        series = ["share", "results_share"] if "results_share" in cols else ["share"]
        ask = self.c.say("Did the money and the {results} stay in the core markets?", self.src[0] if len(self.src) == 1 and "results" in cols else None)
        return dict(tab="Core markets", title=what, question=ask, look="How much was spent outside, and what came of it? A small share outside is normal. Google often does not know the region, so check how much has no name.",
                    tables=[{"title": "", "from": k, "by": "region", "groups": self.markets, "other": "Other places", "columns": cols, "note": note, "charts": [{"kind": "bar", "title": "Share of spend and share of {results}" if len(series) > 1 else "Share of spend", "series": series}]}])

    def priority(self):
        p = self.c.priority
        if not p:
            return None
        k = [q for s in self.src if (q := self.find(s, ["priority", "campaign"]))]
        if not k:
            return None
        a, b = p["name"], p.get("others", "Everyone else")
        out = [{"title": "Who saw the ads", "from": k, "by": "campaign", "columns": [{"field": "ad_platform", "head": "Platform", "w": 14}, {"metric": "spend", "split": "priority", "order": [a, b], "add": "Both"}, {"head": f"Share that reached {a.lower()}", "fmt": "pct", "ratio": [a, "Both"]}], "sort": a, "top": 12,
                "charts": [{"kind": "hbar", "title": f"Share of the money that reached {a.lower()}", "series": [f"Share that reached {a.lower()}"]}], "note": "Money shown to people whose group the platform does not know is left out."}]
        for s in self.src:
            if self.counted(s) and (q := self.find(s, ["priority"], ["spend", "results"])):
                out.append(self.table(s, "priority", f"{'Google' if s == 'google' else 'Meta'}: {{results}} by who saw the ad", q, chart=None, columns=["spend", "share", "clicks", "results", "cost_per_result", "result_rate"]))
        name = f"{a} and {b[:1].lower() + b[1:]}"
        return dict(tab=name if len(name) <= 31 else a[:31], title=name, question=f"How much of the money reaches {a.lower()}?", look="Who saw the ad is not always who the product is for, because a family member may act for them. Give this group priority without building the whole plan around it.", tables=out)

    def typed(self, tab, title, question, look, heads, rows=(), **more):
        return dict(tab=tab, title=title, question=question, look=look, tables=[{"title": "", "columns": [{"head": h, "w": w, **({"fmt": "num"} if h == "No." else {})} for h, w in heads], "rows": list(rows), **more}])

    def worked(self):
        return self.typed("What worked", "What worked", "What should stay and grow?", "Include what the account did right, big or small. Each line needs a number and a way to use it from now on.", [("What", 40), ("Platform", 14), ("What we saw", 58), ("How we will use it", 50)])

    def failed(self):
        return self.typed("What did not work", "What did not work", "Where did the money bring little?", "Spend without the real result, creatives that cost and gave nothing, tests that were stopped too early. Say what happened, never who did it.", [("What", 40), ("Platform", 14), ("What we saw", 58), ("What to do", 50)])

    def running(self):
        rows, idle = [], 0
        for s in self.src:
            got = {}
            for e in self.c.exports:
                if e.source == s and {"campaign", "status"} <= e.fields() and "date" not in e.cols and not ({"group", "ad"} & set(e.cols) and e.kind.endswith(("_ads", "_adsets", "_groups"))):
                    for d in e.data():
                        if d["campaign"]:
                            q = got.setdefault(d["campaign"], {})
                            for f in ("status", "objective", "campaign_type", "budget", "asks_for"):
                                if d.get(f) not in (None, ""):
                                    q.setdefault(f, d[f])
            on, aim = [c for c, q in got.items() if q.get("status") == "Running"], {}
            for e in self.c.exports:  # the goal may only be written in another report
                if e.source == s and {"campaign", "objective" if s == "meta" else "campaign_type"} <= e.fields():
                    for d in e.data():
                        if d["campaign"] and (v := d["objective" if s == "meta" else "campaign_type"]):
                            aim.setdefault(d["campaign"], v)
            if k := self.find(s, ["campaign", "date"], prefer=[f"{s}_daily"]):  # switched on is not the same as running
                week = [(self.c.focus[1] - X.dt.timedelta(6)).isoformat(), self.c.focus[1].isoformat()]
                live = {d["campaign"] for d in self.c.rows(k, ["campaign"], ["spend"], self.c.dates(week)) if (d.get("spend") or 0) > 0}
                idle += len([c for c in on if c not in live])
                on = [c for c in on if c in live]
            rows += [[c, "Google Ads" if s == "google" else "Meta Ads", got[c].get("objective") or got[c].get("campaign_type") or aim.get(c, ""), got[c].get("budget"), "", "", ""] for c in on]
        t = self.typed("Running today", "What is running today", "What would we change?", "Is the goal the real result? Is the place, the audience and the page right? Is the budget enough for about 50 results a week, or split too thin?", [("Campaign", 34), ("Platform", 13), ("What it asks for", 27), ("Budget a day", 12), ("Who can see it", 30), ("Places", 26), ("What we would change", 46)], rows)
        t["tables"][0]["columns"][3]["fmt"] = "money"
        if idle:
            t["look"] += f" Another {idle} campaigns are switched on but spent nothing in the last seven days, so they are not listed: their ads or ad sets are off, ended or rejected."
        return t if rows else None

    def google_campaigns(self):
        k = self.main("google", ["campaign"])
        if not k:
            return None
        year = self.main("google", ["campaign"], dates="year")
        before = [{"field": f, "head": h, "w": w, "from": q, "dates": "year"} for f, h, w in (("campaign_type", "Type", 19), ("status", "Status", 11)) if (q := self.about("google", f))]
        cols = self.cols("google", k) + ([{"head": "What is counted", "w": 24, "text": {}}] if self.counted("google") else []) + [{"metric": "spend", "from": year, "dates": "year", "head": f"Spend, whole of {self.year}"}]
        out = [self.table("google", "campaign", "Last three months", k, what="campaign", columns=cols, before=before, top=12)]
        out.append({"title": "How each one was set up", "columns": [{"head": "Campaign", "w": 34}, {"head": "Goal", "w": 28}, {"head": "Places", "w": 26}, {"head": "Who could see it", "w": 40}, {"head": "Where the click went", "w": 40}], "rows": [[c, "", "", "", ""] for c, _ in self.seen("google", "campaign")[:10]]})
        return dict(tab="Google campaigns", title="Google Ads campaigns", question="What did each campaign bring?", look="Compare campaigns only when they count the same thing. Look at names, structure, goals (account default or own), bidding, and campaigns that ended in these three months.", tables=out)

    def google_top(self):
        if not self.counted("google") or not (k := self.find("google", ["campaign", "week"], ["spend", "results"], prefer=["google_daily"])):
            return None
        got = {}
        for d in self.c.rows(k, ["campaign"], ["results"], self.c.focus):
            got[d["campaign"]] = got.get(d["campaign"], 0) + (self.c.val(d, "results") or 0)
        if not got or max(got.values()) < 20:
            return None
        best = max(got, key=got.get)
        return dict(tab="Google top campaign", title=f"{best}, week by week", question="What made the best campaign better or worse?", look="Match each turn with the change history: budget, goal, link, bid, audience.",
                    tables=[{"title": "", "from": k, "by": "week", "where": {"campaign": best}, "columns": ["spend", "clicks", "results", "cost_per_result", {"head": "What was happening", "w": 62, "text": {}}],
                             "charts": [{"kind": "line", "title": "{Results} per week", "series": "results"}, {"kind": "line", "title": "Cost per {result}", "series": "cost_per_result"}]}])

    def google_app(self):
        names = [d["campaign"] for e in self.c.exports if e.source == "google" and {"campaign", "campaign_type"} <= e.fields() for d in e.data() if str(d["campaign_type"]).lower().startswith("app")]
        k = self.main("google", ["campaign"])
        names = [c for c, _ in self.seen("google", "campaign", "year") if c in names]
        if not names or not k:
            return None
        out = [self.table("google", "campaign", "Last three months", k, where={"campaign": names}, what="app campaign")]
        if q := self.main("google", ["campaign", "month"], dates="year"):
            out.append(self.table("google", "month", "All app campaigns, month by month", q, where={"campaign": names}, dates="year", chart=None))
        if q := self.find("google", ["campaign", "network"]):
            out.append(self.table("google", "network", "By place", q, where={"campaign": names}, chart=None))
        return dict(tab="Google app ads", title="App campaigns on Google", question="What did the app ads bring?", look="An install is not a customer. Set the cost of an install beside the cost of the real result in the app, and see how many remove the app.", tables=out)

    def google_search(self):
        out = []
        if k := self.find("google", ["term"], prefer=["google_terms"]):
            brand = self.b["brand"].split()[0].lower()
            out.append(self.table("google", "term", "Kinds of search", k, match={"Brand name": [brand]}, other="Everything else", head="Kind of search", what="kind of search"))
            out.append(self.table("google", "term", "Searches with the most spend", k, top=15, chart=None, rest=False, columns=self.cols("google", k, share=False)))
        if k := self.find("google", ["keyword"]):
            f = self.fields(k)
            out.append(self.table("google", "keyword", "Keywords", k, top=15, chart=None, before=[{"field": "match_type"}] if "match_type" in f else [], columns=self.cols("google", k) + (["quality"] if "quality" in f else [])))
        if k := self.find("google", ["domain"], ["impression_share"]):
            out.append({"title": "Who else is seen in these searches", "from": k, "by": "domain", "columns": ["impression_share"], "sort": "impression_share", "top": 8, "rest": False, "total": ""})
        if not out:
            return None
        out.append({"title": "Word groups for the next Search campaign", "columns": [{"head": "Group", "w": 26}, {"head": "Example searches", "w": 48}, {"head": "Who is likely searching", "w": 40}, {"head": "What the ad should say", "w": 48}], "rows": []})
        return dict(tab="Google Search", title="Google Search", question="Are we there when people search?", look="Sort the searches into themes: brand, competitor, category, problem, place, and words that never fit. Fill the themes into \"match\", then judge money by theme. Is there a Search campaign, or does Performance Max pick the searches?", tables=out)

    def google_products(self):
        if not (k := self.find("google", ["product"])):
            return None
        return dict(tab="Google products", title="Products in Google Ads", question="Which products earn their money back?", look="A few products usually take most of the money. Which of them sell, and which sell without being given money?", tables=[self.table("google", "product", "", k, top=15, what="product")])

    def google_people(self):
        out = []
        for f, title in (("age", "By age"), ("income", "By income"), ("gender", "By gender"), ("parent", "Parents and others")):
            if k := self.find("google", [f], prefer=[f"google_{f}"]):
                out.append(self.table("google", f, title, k, chart="bar" if f == "age" else None, what=f))
        return dict(tab="Google age and income", title="Age, income and gender on Google", question="Who could see the ads, and who answered?", look="Was a group shut out that the client needs, such as parents or lower incomes? Say which campaign types this report leaves out.", tables=out)

    def google_time(self):
        out = []
        if k := self.find("google", ["hour"], prefer=["google_hour"]):
            out.append(self.table("google", "hour", "By time of day", k, groups=HOURS, chart="bar", what="time of day"))
        if k := self.find("google", ["weekday"], prefer=["google_weekday", "google_daily"]):
            out.append(self.table("google", "weekday", "By day of the week", k, chart="bar", what="day"))
        return dict(tab="Google day and time", title="Day and time on Google", question="When do people answer?", look="Is the money spent at the hours when people answer? About 100 results are needed before one hour can be called better than another.", tables=out)

    def places(self, s):
        """Core markets against the rest, by campaign, and the largest places outside."""
        label, out = "Google" if s == "google" else "Meta", []
        k = self.find(s, ["region", "campaign"], prefer=[f"{s}_regions"]) if self.markets else None
        if k:
            order = [*self.markets, "Other places"]
            out.append({"title": "Spend by place", "from": k, "by": "campaign", "columns": [{"metric": "spend", "split": "region", "groups": self.markets, "other": "Other places", "order": order, "add": "Total spend"}, {"head": "Outside the core markets", "fmt": "pct", "ratio": ["Other places", "Total spend"]}], "sort": "Total spend", "top": 12,
                        "charts": [{"kind": "hbar", "title": "Share of the money outside the core markets", "series": ["Outside the core markets"]}]})
            if q := self.find(s, ["region", "month"]):
                out.append({"title": "By month", "from": q, "by": "month", "dates": "year", "columns": [{"metric": "spend", "split": "region", "groups": self.markets, "other": "Other places", "order": order, "add": "Total spend"}, {"head": "Outside the core markets", "fmt": "pct", "ratio": ["Other places", "Total spend"]}]})
        for f, title in (("region", "Places with the most spend"), ("city", "Cities with the most spend")):
            if q := self.find(s, [f], prefer=[f"{s}_regions" if f == "region" else f"{s}_cities"]):
                out.append(self.table(s, f, title, q, top=12, chart="hbar" if not out else None, what="place"))
        return dict(tab=f"{label} locations", title=f"States and cities that saw the {label} ads", question="Did the money stay in the core markets?" if self.markets else "Where did the money go?", look="Read the location setting too: people IN the place, or people who only show interest in it.", tables=out)

    def google_locations(self):
        return self.places("google")

    def meta_locations(self):
        return self.places("meta")

    def google_placements(self):
        if not (k := self.find("google", ["placement"], prefer=["google_placements"])):
            return None
        out, f = [], self.fields(k)
        if "placement_type" in f:
            out.append(self.table("google", "placement_type", "By kind of place", k, what="kind of place"))
        out.append(self.table("google", "placement", "Apps, websites and channels with the most spend", k, top=15, chart=None))
        if self.counted("google") and self.real("google") in f:
            out.append({"title": "Most spend with no {result}", "from": k, "by": "placement", "columns": ["spend", "clicks", "results"], "having": {"results": [0, 0]}, "top": 12, "rest": False})
        return dict(tab="Google placements", title="Apps, websites and channels that showed the ads", question="Which ones brought {results}?", look="Children's apps, games and tap-by-mistake apps give cheap clicks. Group them by kind before you suggest what to block.", tables=out)

    def google_ads(self):
        out = []
        if k := self.find("google", ["asset"], prefer=["google_assets"]):
            f = self.fields(k)
            out.append(self.table("google", "asset", "Lines, pictures and videos with the most spend", k, top=15, rest=False, total="", chart=None, before=[{"field": "asset_type"}] if "asset_type" in f else [], columns=[c for c in self.cols("google", k, share=False)]))
        if k := self.find("google", ["ad"], prefer=["google_ads"]):
            out.append(self.table("google", "ad", "Ads", k, top=12, chart=None, before=[{"field": "campaign", "head": "Campaign", "w": 28}] if "campaign" in self.fields(k) else []))
        if not out:
            return None
        out.append({"title": "Wording to correct", "columns": [{"head": "Where", "w": 34}, {"head": "Now", "w": 62}, {"head": "Change to", "w": 62}], "rows": []})
        return dict(tab="Google ads", title="What the Google ads said", question="Did the message fit the people?", look="One asset can sit in many ads, so asset numbers are never added up. Whom does each line speak to? Does any line promise what the page cannot prove?", tables=out)

    def meta_campaigns(self):
        k = self.main("meta", ["campaign"])
        if not k:
            return None
        before = [{"field": f, "head": h, "w": w, "from": q, "dates": "year"} for f, h, w in (("objective", "What it asked for", 29), ("status", "Status", 11)) if (q := self.about("meta", f))]
        out = [self.table("meta", "campaign", "Last three months", k, what="campaign", before=before, top=14)]
        year = self.find("meta", ["objective"], dates="year")
        if year and any(e.kind == year and X.usable(e, self.b, self.c.year) < 2 for e in self.c.exports):
            out.append({"title": f"What the campaigns asked Meta for, whole of {self.year}", "from": year, "by": "objective", "dates": "year", "columns": ["spend", "share", "clicks", "cpc"]})
        return dict(tab="Meta campaigns", title="Meta campaigns", question="What did each campaign bring?", look="Goals, names, structure, ad sets that compete with each other, and campaigns that ended in these three months. A result means something else in each kind of campaign.", tables=out)

    def meta_placements(self):
        if not (k := self.find("meta", ["place"], prefer=["meta_placements"])):
            return None
        return dict(tab="Meta placements", title="Where Meta showed the ads", question="Which places bring a real page visit?", look="Many clicks and few page opens mean taps by mistake. Audience Network often looks cheap for that reason.", tables=[self.table("meta", "place", "", k, what="place", top=10)])

    def shots(self, names):
        """Pictures saved as WORK/pictures/ads/<ad name>.png are found by name."""
        d = self.c.work / "pictures" / "ads"
        files = {plain(p.stem): f"pictures/ads/{p.name}" for p in d.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")} if d.exists() else {}
        return {n: files[plain(n)] for n in names if plain(n) in files}

    def known(self):
        """{ad: (idea, format)} from the list of creatives that was read on the screen."""
        return {plain(ad): (d.get("idea", ""), d.get("format", "")) for e in self.c.exports if e.kind == "meta_creatives" for d in e.data() for ad in [d["creative"], *d.get("used_in", "").split(";")] if ad.strip()}

    def meta_creatives(self):
        if not (k := self.main("meta", ["ad"])):
            return None
        names, seen = [a for a, _ in self.seen("meta", "ad", kind=k)[:12]], self.known()
        text = lambda i: {n: seen[key][i] for n in names if (key := plain(n)) in seen}
        cols = [{"head": "What it shows", "w": 34, "text": text(0)}, {"head": "Format", "w": 14, "text": text(1)}, "spend", "share"] + (["impressions"] if "impressions" in self.fields(k) else []) + ["clicks"] + (["ctr"] if "impressions" in self.fields(k) else []) + ["cpc"] + (["results", "cost_per_result"] if self.counted("meta") else []) + (["value", "roas"] if self.holds(k, "value") else [])
        t = {"title": "", "from": k, "by": "ad", "top": 12, "columns": cols}
        if s := self.shots(names):
            t["pictures"] = s
        return dict(tab="Meta creatives", title="Pictures and videos on Meta", question="Which ideas took the money, and what came of it?", look="Look at every ad with real spend before you write. Judge the idea and not the file: the same idea in two sizes is one idea. Which ones took money and gave nothing?", tables=[t])

    def meta_answer(self):
        p = self.c.priority
        if not p or not (k := self.find("meta", ["ad", "priority"], ["spend", "clicks", "impressions"])):
            return None
        a, b = p["name"], p.get("others", "Everyone else")
        t = {"title": f"Ads {a.lower()} answer more often", "from": k, "by": "ad", "top": 10, "rest": False, "total": "",
             "columns": ["spend", {"rate": ["clicks", "impressions", 100], "where": {"priority": a}, "head": f"{a}: clicks per 100 views"}, {"rate": ["clicks", "impressions", 100], "where": {"priority": b}, "head": f"{b}: clicks per 100 views"}, {"head": f"{a} against {b[:1].lower() + b[1:]}", "fmt": "dec", "ratio": [f"{a}: clicks per 100 views", f"{b}: clicks per 100 views"]}]}
        if s := self.shots([n for n, _ in self.seen("meta", "ad", kind=k)[:10]]):
            t["pictures"] = s
        return dict(tab=f"Ads {a.lower()} answer"[:31], title=f"Which ads {a.lower()} answer", question=f"When both groups saw the same ad, did {a.lower()} click more?", look="Above 1.0 means this group clicked more often. Look for what those ads have in common: face, words, colour, promise.", tables=[t])

    def meta_formats(self):
        k = self.main("meta", ["ad"])
        if not k:
            return None
        text = " ".join(a.lower() for a, _ in self.seen("meta", "ad", kind=k))
        kinds = {n: w for n, w in {"Videos": ["video", "reel"], "Several pictures": ["carousel", "collection"], "Pictures": ["image", "static", "picture", "photo", "poster"]}.items() if any(x in text for x in w)}
        if len(kinds) < 2:
            return None
        return dict(tab="Meta formats", title="Pictures and videos compared", question="Which format brings results?", look="The groups are guessed from ad names. Correct them with what you saw, then compare.", tables=[self.table("meta", "ad", "", k, match=kinds, other="Not clear from the name", head="Format", what="format")])

    def meta_tired(self):
        if not (k := self.find("meta", ["ad", "week"], ["spend", "clicks", "impressions"], prefer=["meta_daily"])):
            return None
        out = []
        for ad, _ in self.seen("meta", "ad", kind=k)[:6]:
            weeks = {d["week"] for d in self.c.rows(k, ["ad"], [], self.c.focus, "", {"ad": ad}) if (d.get("spend") or 0) > 0}
            if len(weeks) >= 4 and len(out) < 3:
                out.append({"title": f"Ad: {ad}"[:90], "from": k, "by": "week", "where": {"ad": ad}, "columns": ["spend", "impressions", "clicks", "ctr", "cpc"] + (["page_opens", "cost_per_page_open"] if self.holds(k, "page_opens") else []), "charts": [{"kind": "line", "title": "Clicks per 100 views", "series": "ctr"}]})
        return dict(tab="Meta creative fatigue", title="Creative fatigue", question="Are people getting tired of the main ads?", look="Fewer clicks per 100 views while the cost rises, week after week. A new audience or place can cause the same picture, so check what else changed.", tables=out)

    def meta_age(self):
        out = []
        for f, title in (("age", "By age"), ("gender", "By gender")):
            if k := self.find("meta", [f], prefer=["meta_age_gender"]):
                out.append(self.table("meta", f, title, k, chart="bar" if f == "age" else None, what=f))
        if k := self.find("meta", ["age", "campaign"], prefer=["meta_age_gender"]):
            ages = [a for a, _ in self.seen("meta", "age", kind=k)]
            old = [a for a in ages if a[:2].isdigit() and int(a[:2]) >= 45]
            if old:
                out.append({"title": "People of 45 and above, by campaign", "from": k, "by": "campaign", "columns": [{"metric": "spend", "where": {"age": old}, "head": "Spend on 45 and above"}, {"metric": "spend", "where": {}, "head": "Spend, all ages"}, {"head": "Share", "fmt": "pct", "ratio": ["Spend on 45 and above", "Spend, all ages"]}], "top": 12})
        return dict(tab="Meta age", title="Age on Meta", question="Did the ads reach the people we want?", look="Older people click more on cheap placements. Compare who clicks with who becomes a customer.", tables=out)

    def meta_audiences(self):
        out = []
        if k := self.find("meta", ["audience", "group"], prefer=["meta_audiences"]):
            out.append(self.table("meta", "audience", "Audiences used by ad sets", k, what="audience", top=10))
        elif k := self.main("meta", ["group"]):
            out.append(self.table("meta", "group", "Ad sets", k, what="ad set", top=12))
        rows = [[d["audience"], d.get("kind_name", ""), d.get("size", ""), d.get("used_in", ""), ""] for e in self.c.exports if e.kind == "meta_audience_list" for d in e.data()]
        out.append({"title": "Audiences in the account", "columns": [{"head": "Audience", "w": 40}, {"head": "Kind", "w": 22}, {"head": "Size", "w": 20}, {"head": "Where it is used", "w": 40}, {"head": "What to do", "w": 38}], "rows": rows[:20]})
        return dict(tab="Meta audiences", title="Audiences on Meta", question="Which audience brings the right people?", look="Which saved audiences are used, which are not, how large are they, and is anyone reminding past visitors? A cheap click from the wrong place is dear: work out the cost of a click from the core markets.", tables=out)

    def by_source(self):
        if not self.ga4 or not (k := self.find("ga4", ["source"], ["sessions"])):
            return None
        f = self.fields(k)
        cols = ["sessions", "visits_share"] + (["engaged", "stayed"] if "engaged" in f else []) + (["results", "results_share", "per_visit"] if self.real("ga4") in f else [])
        chart = [{"kind": "hbar", "title": "Visits by source", "series": "sessions"}] + ([{"kind": "hbar", "title": "{Results} by source", "series": "results"}] if "results" in cols else [])
        out = [{"title": "By source", "from": k, "by": "came_from", "columns": cols, "charts": chart}, {"title": "In more detail", "from": k, "by": "source", "columns": cols, "top": 12}]
        if q := self.find("ga4", ["campaign"], ["sessions"]):
            out.append({"title": "By campaign", "from": q, "by": "campaign", "columns": [c for c in cols if c not in ("engaged", "stayed") or "engaged" in self.fields(q)], "top": 12})
        return dict(tab="{Results} by source", title="Where {results} came from", question="Which source brings {results}?", look="How many have no ad name? They may belong to the ads too, so say so. Paid visits written in several ways are one source: check the detail table.", tables=out)

    def steps(self):
        if not self.ga4 or not (k := self.find("ga4", ["page"], ["people"]) or self.find("ga4", ["page"], ["views"])):
            return None
        m = "people" if "people" in self.fields(k) else "views"
        got = {}
        for d in self.c.rows(k, ["page"], [m], self.c.focus):
            if re.search(FORM, str(d["page"]).lower()):
                got[d["page"]] = got.get(d["page"], 0) + (d.get(m) or 0)
        top = sorted(got, key=lambda q: -got[q])[:10]
        if len(top) < 2:
            return None
        head = "People" if m == "people" else "Page views"
        steps = {f"{i}. {p}": [p] for i, p in enumerate(top, 1)}
        return dict(tab="Steps to the {result}", title="Steps on the way to a {result}", question="Where do people stop?", look="The steps are guessed from page names and sorted by size. Put them in the real order, name them in plain words, and join pages that are the same step.",
                    tables=[{"title": "", "from": k, "by": "page", "head": "Step", "groups": steps, "other": "", "order": list(steps), "columns": [{"metric": m, "head": head}, {"head": "Kept from the step before", "fmt": "pct", "prev": head}], "total": "", "charts": [{"kind": "hbar", "title": f"{head} at each step", "series": [head]}, {"kind": "hbar", "title": "Kept from the step before", "series": ["Kept from the step before"], "skip": 1}]}])

    def pages(self):
        out = []
        if self.ga4 and (k := self.find("ga4", ["landing"], ["sessions"])):
            cols = ["sessions", "visits_share"] + (["results", "per_visit"] if self.real("ga4") in self.fields(k) else [])
            out.append({"title": "Visits and {results} by first page", "from": k, "by": "landing", "columns": cols, "top": 8, "charts": [{"kind": "hbar", "title": "Visits by first page", "series": "sessions"}] + ([{"kind": "hbar", "title": "{Results} by first page", "series": "results"}] if "results" in cols else [])})
        for s, title in (("google", "Pages the Google ads open"), ("meta", "Pages the Meta ads open")):
            if s in self.src and (k := self.find(s, ["page"], ["clicks"])):
                out.append(self.table(s, "page", title, k, top=8, chart="hbar" if not out else None, what="page"))
        if "website" in self.have:
            out.append({"title": "What we saw on a phone", "columns": [{"head": "What", "w": 34}, {"head": "Today", "w": 62}, {"head": "What to change", "w": 60}], "rows": [[a, "", ""] for a, _ in PAGE], "page_break": bool(out)})
        return dict(tab="Landing pages", title="Pages the ads open", question="Which page brings {results}, and what do the pages miss?", look="Open each page on a phone. " + "; ".join(f"{a}: {b}" for a, b in PAGE) + ". Stop before sending any form.", tables=out)

    def app(self):
        if "stores" not in self.have:
            return None
        return dict(tab="App after install", title="After the app is installed", question="Do people stay with the app?", look="From first open to the real result to removal, then what a new visitor reads in the store. " + "; ".join(f"{a}: {b}" for a, b in STORE) + ". Never suggest a reward for a review.",
                    tables=[{"title": "From first open to removal", "columns": [{"head": "What", "w": 34}, {"head": "People", "w": 14, "fmt": "num"}, {"head": "Of 100 who opened it", "w": 14, "fmt": "num"}], "rows": []},
                            {"title": "Stars and reviews", "columns": [{"head": "App", "w": 34}, {"head": "Stars", "w": 14, "fmt": "dec"}, {"head": "Reviews", "w": 14, "fmt": "num"}, {"head": "Downloads", "w": 16}], "rows": [], "charts": [{"kind": "hbar", "title": "Stars in the store", "series": ["Stars"]}]},
                            {"title": "What we saw on the store page", "columns": [{"head": "What", "w": 34}, {"head": "Today", "w": 62}, {"head": "What to do", "w": 60}], "rows": [[a, "", ""] for a, _ in STORE]}])

    def tracking(self):
        rows = [[a, b, "", "", ""] for s, a, b, _ in CHECKS if s in self.have]
        out = [{"title": "Checks", "columns": [{"head": "What", "w": 36}, {"head": "Where", "w": 20}, {"head": "Status", "w": 14}, {"head": "What we saw", "w": 58}, {"head": "What to do", "w": 50}], "rows": rows, "answer": 3}]
        if k := self.find("google", ["action"], ["results"]) if "google" in self.src else None:
            out.append({"title": "What Google counted in these months", "from": k, "by": "action", "columns": ["results"] + (["all_results"] if "all_results" in self.fields(k) else []), "top": 12})
        a = self.main("google", ["campaign"], ["results"]) if "google" in self.src and self.counted("google") else None
        b = self.find("ga4", ["campaign"], ["results"]) if self.ga4 else None
        if a and b:
            out.append({"title": "Do Google Ads and GA4 agree?", "from": a, "by": "campaign", "columns": [{"metric": "results", "head": "Google Ads"}, {"metric": "results", "from": b, "head": "GA4", "where": {}}, {"head": "GA4 against Google Ads", "fmt": "pct", "ratio": ["GA4", "Google Ads"]}], "having": {"results": [20, 10 ** 12]}, "note": "A small gap is normal."})
        if "gtm" in self.have:
            tags = [[d.get("tag", ""), *[str(r[i]) if i < len(r) and r[i] is not None else "" for i in (1, 2, 3)], ""] for e in self.c.exports if e.kind == "gtm_tags" for d, r in zip(e.data(), e.rows)]
            out.append({"title": "Tags in Tag Manager", "columns": [{"head": "Tag", "w": 34}, {"head": "Kind", "w": 18}, {"head": "When it fires", "w": 34}, {"head": "ID in it", "w": 28}, {"head": "What to do", "w": 50}], "rows": tags})
        return dict(tab="Tracking", title="Tracking check", question="Can each platform see a {result}?", look="Status is one of: Working, Needs care, Not working, Not set up. " + "; ".join(f"{a}: {c}" for s, a, _, c in CHECKS if s in self.have) + ". A count of 0 can mean nothing happened or nothing is counted: find out which.", tables=out)

    def links(self):
        paste = []
        if "google" in self.have:
            paste.append(["Google Ads, Final URL suffix", "utm_source=google&utm_medium=cpc&utm_campaign=PLACE_WHO_GOAL_TYPE_MONTH&utm_content={creative}&utm_term={keyword}", "Write each campaign's own name. Keep auto-tagging on"])
        if "meta" in self.have:
            paste.append(["Meta, URL parameters", "utm_source={{site_source_name}}&utm_medium=paid_social&utm_campaign={{campaign.name}}&utm_content={{ad.name}}&utm_term={{adset.name}}", "Name the campaign right before its first ad goes live, because Meta keeps the first name"])
        paste += [["Message on WhatsApp or SMS", "utm_source=whatsapp&utm_medium=message&utm_campaign=PLACE_WHO_GOAL_share_MONTH", "One for each message"], ["Poster or event with a QR code", "utm_source=event&utm_medium=qr&utm_campaign=PLACE_WHO_GOAL_event_MONTH", "One QR code for each event"]]
        if "stores" in self.have:
            paste.append(["Link to Google Play", "https://play.google.com/store/apps/details?id=APP_ID&referrer=utm_source%3Dwhatsapp%26utm_medium%3Dmessage%26utm_campaign%3DNAME", "The tag sits inside \"referrer\""])
        now = [[n, "", ""] for n in self.ads] + ([["App download link", "", ""]] if "stores" in self.have else [])
        return dict(tab="Links and UTMs", title="Name tags on links (UTMs)", question="Can we tell which ad a person came from?", look="Read the links of all ads with spend. Which share of the money has tags, and are they written in one way? Replace the words in capitals with this brand's own before you build.",
                    tables=[{"title": "What we have today", "columns": [{"head": "Platform", "w": 30}, {"head": "What we saw", "w": 78}, {"head": "What it means", "w": 50}], "rows": now},
                            {"title": "One rule for every link", "columns": [{"head": "Part", "w": 29}, {"head": "What it tells us", "w": 34}, {"head": "What to write", "w": 55}, {"head": "Example", "w": 42}],
                             "rows": [["utm_source", "Which platform", "google. On Meta it is filled in by Meta: fb, ig, an", "google"], ["utm_medium", "What kind of link", "cpc, paid_social, message, email, influencer, qr", "cpc"], ["utm_campaign", "Place, who, goal, type and month", "place_who_goal_type_month, small letters only", "PLACE_WHO_GOAL_search_MONTH"],
                                      ["utm_content", "Which ad idea", "Short name of the idea and its version", "IDEA_v1"], ["utm_term", "The search word or the audience", "Filled in by Google or Meta", "KEYWORD"]]},
                            {"title": "Words to use in the campaign name", "columns": [{"head": "Place in the name", "w": 26}, {"head": "Words", "w": 86}], "rows": [["Place", ""], ["Who", ""], ["Goal", ""], ["Type", "search, pmax, display, demandgen, video, app, meta"], ["Month", ""]]},
                            {"title": "Ready to paste", "columns": [{"head": "Where", "w": 28}, {"head": "What to paste", "w": 98}, {"head": "Note", "w": 36}], "rows": paste}])

    def gaps(self):
        return self.typed("Gaps", "Gaps", "What is missing, and what does it cost us?", "Tracking, campaigns, creatives, audiences, page, app, overall. Largest cost first. Write what is missing, never whose mistake it was. Every gap needs a line in Recommendations.", [("No.", 6), ("Area", 14), ("Gap", 44), ("What we saw", 60), ("What it leads to", 56)], number=True)

    def recommendations(self):
        return self.typed("Recommendations", "Recommendations", "What should we do, and in what order?", "In the order of work: counting first, then what already works, then the page, then new money. Each line closes a gap and says how we will know.", [("No.", 6), ("What", 36), ("Closes", 12), ("How", 72), ("Who", 24), ("When", 14), ("How we will know", 40)], number=True)

    def tests(self):
        rows = [[1, "Does Search work better on its own?", "Google picks the searches, inside Performance Max", "Our own Search campaign, with our words and blocked words", "Google, same page and same money", "Cost of a {result}", ""]] if "google" in self.src else []
        return self.typed("A-B tests", "A/B tests", "What should we test, and in what order?", "One question each, one thing changed, both sides at the same time. About 100 results a side show a difference of a third. If the volume is too low, say so and test an earlier step.", [("No.", 6), ("What we want to know", 42), ("Version A", 40), ("Version B", 40), ("Where", 26), ("What decides it", 32), ("When", 18)], rows, number=True, answer=6)

    ORDER = ["summary", "platforms", "months", "weeks", "inventory", "goals", "core", "priority", "worked", "failed", "running", "google_campaigns", "google_top", "google_app", "google_search", "google_products", "google_people", "google_time", "google_locations", "google_placements", "google_ads",
             "meta_campaigns", "meta_placements", "meta_creatives", "meta_answer", "meta_formats", "meta_tired", "meta_age", "meta_locations", "meta_audiences", "by_source", "steps", "pages", "app", "tracking", "links", "gaps", "recommendations", "tests"]

    def tabs(self):
        out = []
        for name in self.ORDER:
            if (name.startswith("google_") and "google" not in self.src) or (name.startswith("meta_") and "meta" not in self.src):
                continue
            t = getattr(self, name)()
            if not t:
                continue
            keep = []
            for q in t["tables"]:
                if not q:
                    continue
                if "from" in q or "totals" in q:
                    q = json.loads(json.dumps(q))  # an own copy, so that it can be filled in below
                    try:
                        got = T.resolve(q, self.c)
                    except T.Missing:
                        continue
                    if not got.rows:
                        continue
                    lead = 1 if got.pics is not None else 0
                    names = [str(r[lead]) for r in got.rows if not str(r[lead]).startswith("All others (")]
                    for c in q.get("columns", []):
                        if isinstance(c, dict) and "text" in c:
                            c["text"] = {n: c["text"].get(n, "") for n in names}
                keep.append(q)
            counted = [q for q in keep if "from" in q or "totals" in q]
            typed_only = t["tab"] in ("Tracking", "Links and UTMs", "Gaps", "Recommendations", "A-B tests", "What worked", "What did not work", "Running today", "App after install", "Landing pages", "Meta audiences")
            if keep and (counted or typed_only):
                out.append({"tab": self.c.say(t["tab"])[:31], "title": self.c.say(t["title"]), "question": self.c.say(t["question"]), "insight": "", "look": self.c.say(t["look"]), "tables": keep})
        return out


def pretty(v, pad=0, room=190):
    """JSON a person can edit: short things on one line, long things broken up."""
    one = json.dumps(v, ensure_ascii=False)
    if len(one) + pad <= room or not isinstance(v, (dict, list)) or not v:
        return one
    sp = " " * (pad + 1)
    if isinstance(v, dict):
        return "{\n" + ",\n".join(f"{sp}{json.dumps(k, ensure_ascii=False)}: {pretty(x, pad + 1, room)}" for k, x in v.items()) + "\n" + " " * pad + "}"
    return "[\n" + ",\n".join(sp + pretty(x, pad + 1, room) for x in v) + "\n" + " " * pad + "]"


WORDS = r"budget|bid|goal|conversion|paus|enabl|turned|status|link|url|audience|location|keyword|added|removed|creat|publish"


def tags(ctx):
    """How much of the money went through links that carry a name tag, and how the tags are written."""
    out = []
    for e in ctx.exports:
        if e.kind not in ("google_pages", "meta_links"):
            continue
        spent, tagged, words = 0, 0, {}
        for d in e.data():
            text, v = f"{d.get('link', '')} {d.get('params', '')}", d.get("spend") or 0
            spent += v
            found = re.findall(r"(utm_\w+)=([^&\s]*)", text)
            tagged += v if found else 0
            for k, w in found:
                words.setdefault(k, {}).setdefault(w[:40], 0)
                words[k][w[:40]] += v
        out.append(f"\nNAME TAGS ON {'GOOGLE' if e.source == 'google' else 'META'} LINKS: {ctx.n.say(tagged, 'money')} of {ctx.n.say(spent, 'money')} went through links with a utm tag ({e.path.name})")
        for k, w in words.items():
            out.append(f"  {k}: {len(w)} spellings. " + ", ".join(sorted(w, key=lambda q: -w[q])[:6]))
    return out


SKIP = r"access|invitation|security|identity|billing|payment|review|pending|not approved|asset created call"


def changes(ctx, most=60):
    """The change history as short lines, without the people who made the changes and without access and billing."""
    out = []
    for e in ctx.exports:
        if not e.kind.endswith("_changes"):
            continue
        at = {q: next((j for j, h in enumerate(e.head) if re.search(p, X.norm(h))), None) for q, p in (("day", r"^date"), ("what", r"^changes$|^activity$"), ("more", r"details"), ("item", r"^campaign|item changed|object"))}
        days = {}
        for r in e.rows:
            get = lambda q: str(r[at[q]] or "") if at[q] is not None and at[q] < len(r) else ""
            day, text = X.day_of(get("day"), ctx.year[1]), re.sub(r"\s+", " ", f"{get('what')} {get('more')}").strip()
            if day and ctx.year[0] <= day <= ctx.year[1] and "@" not in text and not re.search(SKIP, text.lower()) and re.search(WORDS, text.lower()):
                days.setdefault(day, []).append((get("item").split(" | ")[0].strip(), text))
        out.append(f"\nCHANGES ON {'GOOGLE' if e.source == 'google' else 'META'} that can move results: {sum(map(len, days.values()))} on {len(days)} days ({e.path.name}). Open the file for the full text of a day")
        for day in sorted(sorted(days, key=lambda q: (q < ctx.focus[0], -len(days[q])))[:most]):
            seen = {}
            for a, q in days[day]:
                seen.setdefault(q[:110], []).append(a[:40] or "account")
            top = sorted(seen, key=lambda q: -len(seen[q]))[:4]
            out.append(f"  {X.say_date(day, True)}, {len(days[day])}. " + " / ".join(f"{', '.join(dict.fromkeys(seen[q][:2]))}{f' and {len(seen[q]) - 2} more' if len(seen[q]) > 2 else ''}: {q}" for q in top))
    return out


def on_screen(ctx):
    """The lists that were read on a screen and stand in no table: what is counted, settings, events, versions."""
    out = []
    for e in ctx.exports:
        if e.kind in C.SCREEN and e.kind not in ("meta_audience_list", "meta_creatives", "gtm_tags"):
            out.append(f"\n{C.BY_KEY[e.kind]['tab'].upper()} ({e.path.name}): {' | '.join(e.head)}")
            out += ["  " + " | ".join(str(c if c is not None else "").strip()[:160] for c in r) for r in e.rows[:40]]
    return out


def silent(d):
    """Platforms whose tables show money and clicks and no result."""
    return [s for s in d.src if not d.counted(s)]


def digest(work, sheet, ctx):
    """Every tab as text, with what to look for. This is what the analysis reads."""
    out, b, ctx.draft, d = [], ctx.brief, True, Draft(ctx)
    out.append(f"{b['brand']}. Last three months: {X.say_period(ctx.focus)}. Whole year: {X.say_period(ctx.year)}. A result is a {ctx.words['result']}." + "".join(f" {n} counts {ctx.own.get(s, ctx.words)['results']}, in its column \"{ctx.count[s]}\"." for s, n in (("google", "Google Ads"), ("meta", "Meta")) if s in d.src and s not in silent(d)))
    for t in sheet["tabs"]:
        ctx.notes, ctx.used = [], []
        out.append(f"\n{'=' * 100}\n{t['tab']} | {ctx.say(t['question'])}\nLOOK FOR: {t.get('look', '')}" + (f"\nINSIGHT: {t['insight']}" if t.get("insight") else ""))
        for q in t["tables"]:
            try:
                got = T.resolve(q, ctx)
                out.append(T.show(got, ctx.n, 20) if got.rows else f"  {q.get('title') or '(table)'}: to be filled in. Columns: {', '.join(c.head for c in got.cols)}")
            except T.Missing as e:
                out.append(f"  {q.get('title') or '(table)'}: {e}")
        out += [f"  NOTE: {n}" for n in ctx.notes if "no answer yet" not in n and "is empty, so" not in n]
    out += tags(ctx) + on_screen(ctx) + changes(ctx)
    (work / "tables.txt").write_text("\n".join(out), encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work = Path(sys.argv[1])
    f, new = work / "sheet.json", None
    if f.exists() and "--print" not in sys.argv and "--add" not in sys.argv:
        sys.exit("sheet.json is already there, and your edits in it are kept. Use --print for the tables, or --add \"Tab\" to put one tab back.")
    old = K.read_json(f, "sheet.json. Run draft.py first") if f.exists() else {"names": NAMES}
    ctx = T.Context(work, old)
    if not ctx.exports:
        sys.exit(f"No exports in {work / 'exports'} yet.")
    if "--print" in sys.argv:
        digest(work, old, ctx)
        print(f"Written: {work / 'tables.txt'}")
        return
    tabs = Draft(ctx).tabs()
    if "--add" in sys.argv:
        want = sys.argv[sys.argv.index("--add") + 1].lower()
        new = next((t for t in tabs if t["tab"].lower() == want), None)
        if not new:
            sys.exit(f"No tab called '{want}' for this use case. There are: {', '.join(t['tab'] for t in tabs)}")
        if any(t["tab"].lower() == want for t in old["tabs"]):
            sys.exit(f"'{new['tab']}' is still in sheet.json, and what you wrote there is kept. Delete it there first if you want the draft's version.")
        before = {t["tab"].lower() for t in tabs[:tabs.index(new)]}
        old["tabs"].insert(max((i + 1 for i, t in enumerate(old["tabs"]) if t["tab"].lower() in before), default=0), new)
        f.write_text(pretty(old), encoding="utf-8")
        print(f"'{new['tab']}' is back in its place, with an empty insight.")
        return
    sheet = {"names": {k: v for k, v in NAMES.items() if any(k in map(str, d.values()) for e in ctx.exports if e.kind in KINDS for d in e.data())}, "colours": {}, "tabs": tabs}
    f.write_text(pretty(sheet), encoding="utf-8")
    digest(work, sheet, ctx)
    print(f"{len(tabs)} tabs drafted: {', '.join(t['tab'] for t in tabs)}.")
    for s in silent(Draft(ctx)):
        print(f"NO {ctx.words['result'].upper()} IN THE {s.upper()} TABLES: brief.json counts \"{ctx.count[s]}\" there, and no table can use it. exports.py says under \"What each one counts\" which column to take. Correct \"count\", delete sheet.json and run this again. If the platform counts nothing at all, that is the first gap.")
    print(f"Read {work / 'tables.txt'} for the numbers, then edit {f}. A tab with no insight is left out of the file.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
