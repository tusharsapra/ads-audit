"""Makes up a brand and its exports, for selftest.py and for the example in assets/example. Nothing here is a real client.

    python invent.py WORK [google,meta,ga4,gtm] [shop]

With "shop" every result is a sale of 1,250 rupees, and the files carry its value the way a shop's exports do.
Raagbox teaches music in Jaipur, Kota and Indore. Its result is a booked trial class. On 17 August 2026 the booking form got an extra step.
The files are written the way the platforms write them, with their bad habits: titles above the table, total rows, UTF-16, dashes for
blanks, characters Excel can't read, a search that starts with "total" and a channel that starts with "#".
"""
import csv
import datetime as dt
import io
import json
import random
import sys
import zipfile
from pathlib import Path

BRAND = "Raagbox (invented)"
FOCUS, YEAR = (dt.date(2026, 6, 29), dt.date(2026, 9, 27)), (dt.date(2026, 1, 1), dt.date(2026, 9, 27))
STEP = dt.date(2026, 8, 17)  # the day the form got longer
CORE = ["Rajasthan"], ["Madhya Pradesh"]
PRICE, SHOP = 1250, [False]

# name, type or objective, status, first day, last day, rupees a day, cost of a click, clicks per 100 views, results per 100 clicks before and after the new step
GOOGLE = [("Search_MusicClasses", "Search", "Enabled", dt.date(2026, 4, 1), YEAR[1], 1500, 14, 6.2, 7.6, 3.1), ("Search_Brand", "Search", "Enabled", dt.date(2026, 4, 1), YEAR[1], 180, 4.2, 21, 15, 8),
          ("PMax_TrialClass", "Performance Max", "Enabled", dt.date(2026, 7, 6), YEAR[1], 1100, 3.4, 1.9, .55, .3), ("YT_Awareness", "Video", "Paused", dt.date(2026, 7, 13), dt.date(2026, 8, 16), 700, 9.5, .4, 0, 0)]
META = [("Trial_Leads", "OUTCOME_LEADS", "active", dt.date(2026, 6, 1), YEAR[1], 1400, 6.1, 1.3, [("Parents_Rajasthan", "First song at 6", .42), ("Parents_Rajasthan", "Teacher Meera says hello", .16), ("Broad_India", "Festival offer 50%", .27), ("Broad_India", "Sitar close-up", .15)]),
        ("Traffic_Website", "OUTCOME_TRAFFIC", "active", dt.date(2026, 7, 1), YEAR[1], 600, 1.15, 3.4, [("All_18-65", "Reel: riyaz tips", .7), ("All_18-65", "Studio tour", .3)]),
        ("Instagram post: Riyaz at 6 am", "OUTCOME_ENGAGEMENT", "inactive", dt.date(2026, 7, 20), dt.date(2026, 7, 26), 500, 4, .6, [("Instagram post: Riyaz at 6 am", "Instagram post: Riyaz at 6 am", 1)]),
        ("Post: Teacher's Day concert", "OUTCOME_ENGAGEMENT", "inactive", dt.date(2026, 9, 1), dt.date(2026, 9, 8), 900, 5, .5, [("Post: Teacher's Day concert", "Post: Teacher's Day concert", 1)])]
LIKED = {"First song at 6": 1.5, "Teacher Meera says hello": 1.25, "Festival offer 50%": .7, "Sitar close-up": .85, "Reel: riyaz tips": .55, "Studio tour": .9}  # how much more often parents click
STRONG = {"First song at 6": 1.7, "Teacher Meera says hello": 1.1, "Festival offer 50%": .55, "Sitar close-up": .5}
SITE = "https://www.raagbox.example"


def parts(total, weights, whole=True):
    """Cuts a total by weight so that the parts add up to it exactly."""
    k, s = (1 if whole else 100), sum(weights)
    if not s:
        return [0] * len(weights)
    raw = [total * k * w / s for w in weights]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: out[i] - raw[i])[:round(total * k) - sum(out)]:
        out[i] += 1
    return out if whole else [x / 100 for x in out]


def days(a, b):
    return [a + dt.timedelta(i) for i in range((b - a).days + 1)]


class World:
    def __init__(self, seed=11):
        r = self.r = random.Random(seed)
        self.g, self.m = [], []  # one row per campaign (Google) or ad (Meta) and day
        for name, kind, _, a, b, budget, cpc, ctr, before, after in GOOGLE:
            carry = 0.0
            for d in days(a, b):
                spend = round(budget * r.uniform(.86, 1.1) * (1.12 if d.weekday() > 4 else 1), 2)
                clicks = max(1, round(spend / cpc / r.uniform(.92, 1.08)))
                carry += clicks * (before if d < STEP else after) / 100 * r.uniform(.7, 1.3)
                res, carry = int(carry), carry - int(carry)
                self.g.append(dict(campaign=name, type=kind, day=d, spend=spend, clicks=clicks, views=round(clicks * 100 / ctr * r.uniform(.94, 1.06)), res=res))
        for name, aim, _, a, b, budget, cpc, ctr, ads in META:
            carry = {ad: 0.0 for _, ad, _ in ads}
            for d in days(a, b):
                total = round(budget * r.uniform(.9, 1.08), 2)
                tired = 1 - .0042 * max(0, (d - dt.date(2026, 7, 6)).days)  # the festival offer wears out
                for (group, ad, _), spend in zip(ads, parts(total, [w for *_, w in ads], False)):
                    k, worn = STRONG.get(ad, 1), tired if ad == "Festival offer 50%" else 1
                    clicks = max(1, round(spend / cpc * (.75 + .35 * k) * worn * r.uniform(.92, 1.08))) if aim != "OUTCOME_ENGAGEMENT" else round(spend / cpc)
                    opens = round(clicks * (.78 if aim == "OUTCOME_LEADS" else .46) * r.uniform(.95, 1.04)) if aim != "OUTCOME_ENGAGEMENT" else 0
                    carry[ad] += opens * (.10 * k if aim == "OUTCOME_LEADS" else 0)
                    leads, carry[ad] = int(carry[ad]), carry[ad] - int(carry[ad])
                    self.m.append(dict(campaign=name, aim=aim, group=group, ad=ad, day=d, spend=spend, clicks=clicks, opens=opens, leads=leads, views=round(spend * 1000 / (78 if aim != "OUTCOME_ENGAGEMENT" else 24) * r.uniform(.95, 1.05)), likes=round(clicks * (9 if aim == "OUTCOME_ENGAGEMENT" else .4))))

    def sum(self, rows, key, dates=None):
        """{key: totals} over the dates."""
        out = {}
        for q in rows:
            if dates and not dates[0] <= q["day"] <= dates[1]:
                continue
            t = out.setdefault(tuple(q[k] for k in key), {})
            for m in ("spend", "clicks", "views", "res", "opens", "leads", "likes"):
                if m in q:
                    t[m] = round(t.get(m, 0) + q[m], 2)
        return out


# ---------- how each platform writes a file ----------

def lakh(v):
    s, tail = f"{int(v)}", f"{v:.2f}"[-3:]
    head = s[:-3]
    return (",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1]) + "," if head else "") + s[-3:] + tail


def say(p):
    f = lambda d: f"{d:%B} {d.day}, {d.year}"
    return f"{f(p[0])} - {f(p[1])}"


def as_shop(head, tables, count, name, value, write=lambda v: v):
    """In a shop's export the results are sales, and their value stands beside them."""
    if not SHOP[0] or count not in head:
        return head, tables
    i = head.index(count)
    worth = lambda v: write(float(str(v).replace(",", "")) * PRICE) if str(v if v is not None else "").replace(",", "").replace(".", "").isdigit() else v
    return [*head[:i], name, value, *head[i + 1:]], [[[*r[:i + 1], worth(r[i]), *r[i + 1:]] for r in t] for t in tables]


def google_csv(path, title, period, head, rows, totals=(), utf16=False):
    head, (rows, totals) = as_shop(head, [rows, totals], "Conversions", "Conversions", "Conv. value", lakh)
    f = io.StringIO()
    w = csv.writer(f, delimiter="\t" if utf16 else ",", lineterminator="\n")
    w.writerows([[title], [say(period)], head, *rows, *totals])
    path.write_bytes(f.getvalue().encode("utf-16") if utf16 else f.getvalue().encode("utf-8-sig"))


def meta_xlsx(path, head, rows, total=None, bad=False):
    head, (rows, total) = as_shop(head, [rows, [total] if total else []], "Leads", "Purchases", "Purchases conversion value")
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(head)
    for r in total + rows:
        ws.append(r)
    wb.save(path)
    if bad:  # Meta's settings export holds characters that are not allowed in a file like this
        body = {}
        with zipfile.ZipFile(path) as z:
            body = {n: z.read(n) for n in z.namelist()}
        n = "xl/sharedStrings.xml" if "xl/sharedStrings.xml" in body else "xl/worksheets/sheet1.xml"
        body[n] = body[n].replace(b"Trial class", b"Trial\x0b class", 1)
        with zipfile.ZipFile(path, "w") as z:
            for n, b in body.items():
                z.writestr(n, b)


def ga4_csv(path, title, period, head, rows, series=None):
    head, (rows,) = as_shop(head, [rows], "Key events", "Key events", "Total revenue")
    out = ["# ----------------------------------------", f"# {title}", "# Account: Raagbox", "# Property: raagbox.example", "# ----------------------------------------", "# ", "# All Users", f"# Start date: {period[0]:%Y%m%d}", f"# End date: {period[1]:%Y%m%d}"]
    if series:
        names, by_day = series
        out += ["Nth day," + ",".join(names)] + [f"{i:04d}," + ",".join(str(v) for v in r) for i, r in enumerate(by_day)] + ["", "# ", "# All Users", f"# Start date: {period[0]:%Y%m%d}", f"# End date: {period[1]:%Y%m%d}"]
    f = io.StringIO()
    csv.writer(f, lineterminator="\n").writerows([head, *rows])
    path.write_text("\n".join(out) + "\n" + f.getvalue(), encoding="utf-8")


# ---------- the exports ----------

def google(w, d):
    d.mkdir(parents=True, exist_ok=True)
    P, tot = FOCUS, w.sum(w.g, ["campaign"], FOCUS)
    std = ["Currency code", "Cost", "Impr.", "Clicks", "Conversions"]
    cells = lambda t: ["INR", lakh(t["spend"]), f"{t['views']:,}", f"{t['clicks']:,}", f"{t['res']}.00"]
    whole = {m: round(sum(t[m] for t in tot.values()), 2) for m in ("spend", "views", "clicks", "res")}

    def cut(file, title, col, table, extra=None, utf16=False, only=None):
        """One report by campaign and something else. table: {campaign: {value: (money weight, results weight)}}"""
        rows = []
        for (c,), t in tot.items():
            if only and c not in only:
                continue
            ws = table.get(c, table[""])
            money, res = [x[0] for x in ws.values()], [x[1] for x in ws.values()]
            for v, s, n, k, q in zip(ws, parts(t["spend"], money, False), parts(t["views"], money), parts(t["clicks"], money), parts(t["res"], res)):
                rows.append([v, c, *cells(dict(spend=s, views=n, clicks=k, res=q))])
        google_csv(d / file, title, P, [col, "Campaign", *std], rows, [["Total: Account", " --", *cells(whole)]], utf16)

    daily = [[q["day"].isoformat(), q["campaign"], *cells(q)] for q in sorted(w.g, key=lambda q: q["day"])]
    google_csv(d / "Campaign performance by day.csv", "Campaign performance", YEAR, ["Day", "Campaign", *std], daily, [["Total: Account", " --", *cells({m: round(sum(q[m] for q in w.g), 2) for m in ("spend", "views", "clicks", "res")})]])
    google_csv(d / "Campaign report.csv", "Campaign report", P, ["Campaign state", "Campaign", "Campaign type", "Budget", "Currency code", "Cost", "Impr.", "Clicks", "Conversions"],
               [[s, n, k, f"{b:.2f}", *cells(tot[(n,)])] for n, k, s, _, _, b, *_ in GOOGLE], [["Total: Account", " --", " --", " --", *cells(whole)]])
    S, PM = {"Google Search": (92, 97), "Search partners": (8, 3)}, {"Cross-network": (1, 1)}
    cut("Network (with search partners).csv", "Networks", "Network (with search partners)", {"": S, "PMax_TrialClass": PM, "YT_Awareness": {"YouTube": (1, 1)}})
    cut("Channel performance.csv", "Channel performance", "Channel", {"": {"YouTube": (38, 10), "Google Search": (27, 80), "Google Display Network": (24, 5), "Gmail": (7, 3), "Discover": (4, 2)}}, only=["PMax_TrialClass"])
    cut("Age report.csv", "Demographics: age", "Age", {"": {"18 - 24": (24, 9), "25 - 34": (25, 20), "35 - 44": (21, 41), "45 - 54": (13, 22), "55 - 64": (6, 4), "65 or more": (4, 1), "Unknown": (7, 3)}}, utf16=True, only=["Search_MusicClasses", "Search_Brand", "YT_Awareness"])
    cut("Gender report.csv", "Demographics: gender", "Gender", {"": {"Female": (44, 58), "Male": (48, 37), "Unknown": (8, 5)}}, only=["Search_MusicClasses", "Search_Brand", "YT_Awareness"])
    cut("Household income report.csv", "Demographics: income", "Household income", {"": {"Top 10%": (18, 26), "11 - 20%": (14, 18), "21 - 30%": (12, 15), "31 - 40%": (10, 11), "41 - 50%": (9, 8), "Lower 50%": (21, 12), "Unknown": (16, 10)}}, only=["Search_MusicClasses", "Search_Brand", "YT_Awareness"])
    cut("Region (user location).csv", "User locations", "Region (User location)", {"": {"Rajasthan": (56, 71), "Madhya Pradesh": (22, 23), "Karnataka": (7, 2), "Maharashtra": (6, 1), "Delhi": (5, 2), "Gujarat": (4, 1)}, "PMax_TrialClass": {"Rajasthan": (27, 60), "Madhya Pradesh": (13, 25), "Karnataka": (21, 5), "Maharashtra": (16, 5), "Telangana": (13, 2), "Delhi": (10, 3)}})
    cut("City (user location).csv", "User locations", "City (User location)", {"": {"Jaipur": (34, 46), "Kota": (15, 18), "Indore": (18, 20), "Udaipur": (9, 6), "Bengaluru": (9, 3), "Mumbai": (8, 3), "New Delhi": (7, 4)}})
    HOUR = {str(h): (m, r) for h, m, r in [(0, 2, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0), (4, 1, 0), (5, 2, 1), (6, 3, 2), (7, 4, 3), (8, 4, 4), (9, 5, 5), (10, 6, 6), (11, 6, 6), (12, 6, 5), (13, 6, 4), (14, 5, 4), (15, 5, 4), (16, 5, 5), (17, 6, 7), (18, 7, 9), (19, 7, 11), (20, 6, 11), (21, 5, 8), (22, 4, 4), (23, 2, 1)]}
    cut("Hour of the day.csv", "Hour of the day", "Hour of the day", {"": HOUR})
    cut("Device.csv", "Devices", "Device", {"": {"Mobile phones": (84, 88), "Computers": (11, 10), "Tablets": (5, 2)}, "YT_Awareness": {"TV screens": (45, 1), "Mobile phones": (55, 1)}})
    link = lambda c, p, tag: f"{SITE}/{p}?utm_source={tag}&utm_medium=cpc&utm_campaign={c}"
    cut("Landing page report.csv", "Landing pages", "Landing page", {"": {link("search", "music-classes-jaipur", "google"): (60, 66), link("Search", "music-classes-jaipur", "Google"): (15, 14), f"{SITE}/": (25, 20)}, "PMax_TrialClass": {f"{SITE}/": (70, 40), f"{SITE}/trial-class": (30, 60)}, "YT_Awareness": {f"{SITE}/": (1, 1)}})
    s = tot[("Search_MusicClasses",)]
    words = [("music classes near me", 21, 28, 1), ("guitar classes in jaipur", 14, 22, 1), ("keyboard class for kids", 9, 15, 1), ("singing classes kota", 8, 11, 1), ("music teacher at home", 11, 5, 1), ("free guitar lessons online", 10, 1, 1), ("total music classes fee", 4, 6, 1), ("guitar chords for beginners", 9, 0, 1), ("tabla classes indore", 6, 9, 1), ("music school admission", 8, 3, 1)]
    pm = tot[("PMax_TrialClass",)]
    free = [("free song download", 34, 0), ("ringtone new song", 21, 0), ("karaoke songs hindi", 17, 0), ("raagbox", 6, 60), ("music classes for kids", 9, 30), ("piano app", 13, 10)]
    rows = [[t, "Phrase match", "None", "Search_MusicClasses", "INR", lakh(a), f"{n:,}", str(k), f"{q}.00"] for (t, *_), a, n, k, q in zip(words, parts(round(s["spend"] * .8, 2), [x[1] for x in words], False), parts(round(s["views"] * .8), [x[1] for x in words]), parts(round(s["clicks"] * .8), [x[1] for x in words]), parts(round(s["res"] * .8), [x[2] for x in words]))]
    rows += [[t, " --", "None", "PMax_TrialClass", "INR", lakh(a), f"{n:,}", str(k), f"{q}.00"] for (t, *_), a, n, k, q in zip(free, parts(round(pm["spend"] * .27, 2), [x[1] for x in free], False), parts(round(pm["views"] * .1), [x[1] for x in free]), parts(round(pm["clicks"] * .2), [x[1] for x in free]), parts(round(pm["res"] * .8), [x[2] for x in free]))]
    google_csv(d / "Search terms report.csv", "Search terms report", P, ["Search term", "Match type", "Added/Excluded", "Campaign", *std], rows, [["Total: Search", *[" --"] * 3, *cells(s)]])
    keys = [("music classes near me", "Phrase match", 7, 30, 34), ("guitar classes", "Phrase match", 6, 26, 28), ("keyboard classes for kids", "Exact match", 8, 14, 20), ("music teacher", "Broad match", 4, 20, 9), ("singing classes", "Phrase match", 6, 10, 9)]
    google_csv(d / "Search keyword report.csv", "Search keyword report", P, ["Keyword status", "Search keyword", "Match type", "Campaign", "Quality Score", *std],
               [["Eligible", k, m, "Search_MusicClasses", str(q), "INR", lakh(a), str(n), str(c), f"{e}.00"] for (k, m, q, *_), a, n, c, e in zip(keys, parts(s["spend"], [x[3] for x in keys], False), parts(s["views"], [x[3] for x in keys]), parts(s["clicks"], [x[3] for x in keys]), parts(s["res"], [x[4] for x in keys]))])
    google_csv(d / "Auction insights report.csv", "Auction insights report", P, ["Display URL domain", "Search Impr. share"], [["You", "38.4%"], ["surtaal.example", "31.2%"], ["gharkaguru.example", "22.0%"], ["melodyhub.example", "< 10%"]])
    actions = [("Trial class booked", "Website", 1.0), ("Page view: contact", "Website", 0)]
    google_csv(d / "Conversion actions.csv", "Conversion actions by campaign", P, ["Conversion action", "Conversion source", "Campaign", "Conversions", "All conv."], [[a, src, c, f"{t['res'] if k else 0}.00", f"{t['res'] if k else t['clicks'] // 9}.00"] for (c,), t in tot.items() for a, src, k in actions])
    google_csv(d / "conversion setup from the screen.csv", "Conversion actions, as seen on the screen", (YEAR[1], YEAR[1]), ["Conversion action", "Conversion source", "Status", "Primary or secondary", "Count", "Window"], [["Trial class booked", "Website", "Active", "Primary", "One", "30 days"], ["Page view: contact", "Website", "Active", "Secondary", "Every", "30 days"]])
    google_csv(d / "account settings from the screen.csv", "Account settings, as seen on the screen", (YEAR[1], YEAR[1]), ["Setting", "Value"], [["Auto-tagging", "On"], ["Auto-apply recommendations", "On for 4 kinds"], ["Default goals", "Trial class booked"], ["Linked accounts", "GA4 linked, YouTube not linked"]])
    google_csv(d / "Campaign settings.csv", "Campaign settings", P, ["Campaign state", "Campaign", "Campaign type", "Budget", "Bid strategy type", "Networks", "Location", "Campaign start date"], [[s_, n, k, f"{b:.2f}", {"Search": "Maximize conversions", "Performance Max": "Maximize conversions", "Video": "Target CPV"}[k], {"Search": "Google Search;Search partners", "Performance Max": "Cross-network", "Video": "YouTube"}[k], "India" if k != "Search" else "Jaipur;Kota;Indore", f"{a:%b} {a.day}, {a.year}"] for n, k, s_, a, _, b, *_ in GOOGLE])
    google_csv(d / "Change history report.csv", "Change history report", YEAR, ["Date & time", "User", "Campaign", "Ad group", "Changes"], [
        ["Sep 14, 2026, 11:02:10 AM", "someone@agency.example", "Search_MusicClasses", "Kota", "12 keywords added\nPhrase match: singing classes kota and 11 more"], ["Aug 17, 2026, 6:40:00 PM", "someone@agency.example", "Search_MusicClasses", "Jaipur", "5 Responsive search ads changed\nFinal URL changed from \"https://www.raagbox.example/trial-class\" to \"https://www.raagbox.example/music-classes-jaipur\""],
        ["Aug 16, 2026, 5:12:44 PM", "someone@agency.example", "YT_Awareness", "", "1 campaign paused\nStatus changed from active to paused"], ["Jul 6, 2026, 10:00:00 AM", "someone@agency.example", "PMax_TrialClass", "", "Campaign created\nBudget amount is ₹1,100.00\nLocation is India"], ["Jul 2, 2026, 10:00:00 AM", "someone@agency.example", "", "", "Granted access to \"new.person@agency.example\""]])
    y = tot[("YT_Awareness",)]
    spots = [("#RiyazDaily", "YouTube channel", 30), ("Mobile App: Kids Rhymes TV", "Mobile application", 26), ("Cartoon Masti", "YouTube channel", 24), ("songs-free.example", "Webpage", 20)]
    google_csv(d / "Placements report.csv", "Placements", P, ["Placement (group)", "Placement type (group)", "Campaign", *std], [[p, k, "YT_Awareness", "INR", lakh(a), f"{n:,}", str(c), "0.00"] for (p, k, _), a, n, c in zip(spots, parts(y["spend"], [x[2] for x in spots], False), parts(y["views"], [x[2] for x in spots]), parts(y["clicks"], [x[2] for x in spots]))])
    lines = [("Book a free trial class", "Headline", 78, 82), ("Music classes in Jaipur", "Headline", 61, 74), ("India's No.1 music school", "Headline", 55, 30), ("Learn guitar, keyboard, tabla and singing from patient teachers.", "Description", 90, 95), ("Limited seats. Hurry up!", "Description", 40, 18)]
    google_csv(d / "Asset report.csv", "Assets", P, ["Asset", "Asset type", "Currency code", "Cost", "Impr.", "Conversions"], [[a, k, "INR", lakh(round(s["spend"] * m / 100, 2)), str(round(s["views"] * m / 100)), f"{round(s['res'] * r / 100)}.00"] for a, k, m, r in lines])
    google_csv(d / "Ad report.csv", "Ads", P, ["Ad status", "Ad type", "Campaign", "Ad group", "Headline 1", "Description 1", "Final URL", *std], [["Enabled", "Responsive search ad", n, "Ad group 1", h, "Learn from patient teachers", f"{SITE}/music-classes-jaipur", *cells(tot[(n,)])] for n, h in (("Search_MusicClasses", "Music classes in Jaipur"), ("Search_Brand", "Raagbox official site"))])


def meta(w, d):
    d.mkdir(parents=True, exist_ok=True)
    M = ["Currency", "Amount spent (INR)", "Impressions", "Link clicks", "Landing page views", "Leads"]
    put = lambda t: ["INR", t["spend"], t["views"], t["clicks"], t["opens"] or None, t["leads"] or None]
    add = lambda ts: {m: round(sum(t[m] for t in ts), 2) for m in ("spend", "views", "clicks", "opens", "leads")}
    span = lambda p: [p[0].isoformat(), p[1].isoformat()]
    all_ = w.sum(w.m, ["campaign", "group", "ad"], FOCUS)
    whole = add(all_.values())
    rows = [[q["campaign"], q["group"], q["ad"], q["day"].isoformat(), *put(q), q["day"].isoformat(), q["day"].isoformat()] for q in sorted(w.m, key=lambda q: q["day"])]
    meta_xlsx(d / "Raagbox-Ads-Jan-1-2026-Sep-27-2026.xlsx", ["Campaign name", "Ad set name", "Ad name", "Day", *M, "Reporting starts", "Reporting ends"], rows, [None, None, None, None, *put(add(w.m)), *span(YEAR)])

    def cut(file, heads, table):
        out = []
        for (c, g, a), t in all_.items():
            ws = table.get(c, table[""])
            m, q = [x[1] for x in ws], [x[2] * (LIKED.get(a, 1) if x[0][0] in ("35-44", "45-54") else 1) for x in ws]
            for (v, *_), s, n, k, o, l in zip(ws, parts(t["spend"], m, False), parts(t["views"], m), parts(t["clicks"], q), parts(t["opens"], q), parts(t["leads"], q)):
                out.append([c, g, a, *v, *put(dict(spend=s, views=n, clicks=k, opens=o, leads=l)), *span(FOCUS)])
        meta_xlsx(d / file, ["Campaign name", "Ad set name", "Ad name", *heads, *M, "Reporting starts", "Reporting ends"], out, [None, None, None, *[None] * len(heads), *put(whole), *span(FOCUS)])

    ages = [("18-24", 27, 23), ("25-34", 24, 20), ("35-44", 20, 27), ("45-54", 14, 18), ("55-64", 9, 8), ("65+", 6, 4)]
    cut("Age and gender.xlsx", ["Age", "Gender"], {"": [((a, g), m * (45 if g == "female" else 55), k * (56 if g == "female" else 44)) for a, m, k in ages for g in ("female", "male")]})
    cut("Placement.xlsx", ["Platform", "Placement"], {"": [(("instagram", "Instagram Reels"), 34, 26), (("facebook", "Feed"), 26, 31), (("instagram", "Feed"), 20, 24), (("facebook", "Facebook Reels"), 12, 11), (("instagram", "Instagram Stories"), 8, 8)],
                                                          "Traffic_Website": [(("audience_network", "Audience Network native, banner and interstitial"), 45, 63), (("facebook", "Feed"), 30, 25), (("instagram", "Instagram Reels"), 25, 12)]})
    cut("Region.xlsx", ["Region"], {"": [(("Rajasthan",), 58, 63), (("Madhya Pradesh",), 20, 21), (("Karnataka",), 9, 6), (("Delhi",), 7, 5), (("Maharashtra (state)",), 6, 5)], "Traffic_Website": [(("Rajasthan",), 18, 16), (("Madhya Pradesh",), 10, 10), (("Karnataka",), 30, 31), (("Telangana",), 26, 27), (("Delhi",), 16, 16)]})
    camp = w.sum(w.m, ["campaign", "aim"], FOCUS)
    meta_xlsx(d / "Campaigns-table.xlsx", ["Campaign name", "Campaign delivery", "Objective", "Campaign budget", "Result indicator", "Results", "Amount spent (INR)", "Impressions", "Link clicks", "Landing page views", "Leads", "Reporting starts", "Reporting ends"],
              [[n, s, aim, b, {"OUTCOME_LEADS": "actions:onsite_web_lead", "OUTCOME_TRAFFIC": "actions:landing_page_view", "OUTCOME_ENGAGEMENT": "actions:post_engagement"}[aim], {"OUTCOME_LEADS": t["leads"], "OUTCOME_TRAFFIC": t["opens"], "OUTCOME_ENGAGEMENT": t["likes"]}[aim], t["spend"], t["views"], t["clicks"], t["opens"] or None, t["leads"] or None, *span(FOCUS)] for n, aim, s, _, _, b, *_ in META for t in [camp[(n, aim)]]],
              [None, None, "MULTIPLE", None, None, None, whole["spend"], whole["views"], whole["clicks"], whole["opens"], whole["leads"], *span(FOCUS)])
    meta_xlsx(d / "Ad links.xlsx", ["Ad name", "Campaign name", "Website URL", "URL parameters", "Amount spent (INR)", "Link clicks", "Reporting starts", "Reporting ends"], [[a, c, f"{SITE}/trial-class" if c == "Trial_Leads" else f"{SITE}/", "utm_source=fb&utm_medium=paid" if a == "First song at 6" else None, t["spend"], t["clicks"], *span(FOCUS)] for (c, _, a), t in all_.items()])
    meta_xlsx(d / "Settings export.xlsx", ["Campaign ID", "Campaign Name", "Campaign Status", "Objective", "Ad Set Name", "Optimization Goal", "Ad Name", "Title", "Body", "Link"], [[f"c:{120000000000000 + i}", c, "ACTIVE", next(a for n, a, *_ in META if n == c), g, "LEAD_GENERATION" if c == "Trial_Leads" else "LINK_CLICKS", a, "Book a free trial class", "Trial class for ages 5 and above", f"{SITE}/trial-class"] for i, (c, g, a) in enumerate(all_)], bad=True)
    meta_xlsx(d / "Ad set audiences.xlsx", ["Ad set name", "Included custom audiences", "Amount spent (INR)", "Link clicks", "Reporting starts", "Reporting ends"], [[g, "120000000000777:Website visitors 30 days" if g == "Parents_Rajasthan" else None, t["spend"], t["clicks"], *span(FOCUS)] for (g,), t in w.sum(w.m, ["group"], FOCUS).items()])
    (d / "Activity history.csv").write_text('"Activity","Activity details","Item changed","Changed by","Date and Time"\n"Campaign created","₹600.00 Per day","Traffic_Website | Campaign ID: 120000000000001","Some One","1 Jul at 11:20"\n'
                                                '"Ad created","—","Reel: riyaz tips | Ad ID: 120000000000002","Some One","1 Jul at 11:42"\n"Ad set targeting updated","Location from Rajasthan to India","Broad_India | Ad set ID: 120000000000003","Some One","13 Jul at 09:05"\n"Ad approved","—","Reel: riyaz tips | Ad ID: 120000000000002","Meta","1 Jul at 12:42"\n', encoding="utf-8")
    google_csv(d / "audiences from the screen.csv", "Audiences, as seen on the screen", (YEAR[1], YEAR[1]), ["Audience", "Type", "Size", "Made on", "Used in"], [["Website visitors 30 days", "Website", "2,300 to 2,700", "3 Jun 2026", "Parents_Rajasthan"], ["Lookalike 1% of bookings", "Lookalike", "Too small", "3 Jun 2026", "Nothing"]])
    google_csv(d / "events from the screen.csv", "Events Manager, as seen on the screen", (YEAR[1], YEAR[1]), ["Source", "Check", "What we saw"], [["Pixel", "Last event", "Today"], ["Pixel", "Lead", "Fires when the form opens, not when a trial is booked"], ["Conversions API", "Events", "None"], ["Custom conversions", "Trial page", "No event for 60 days"]])
    google_csv(d / "creatives from the screen.csv", "Creatives, as seen on the screen", (YEAR[1], YEAR[1]), ["Creative", "Idea", "Format", "Seconds", "Headline", "Text", "Ads that use it"], [
        ["Girl with sitar", "A girl plays her first song", "Video", "18", "Book a free trial class", "First song in six weeks", "First song at 6"], ["Offer poster", "50% off, no person in it", "Picture", "", "Festival offer", "Only this week", "Festival offer 50%; Old offer"],
        ["Meera film", "A teacher speaks to parents", "Video", "31", "Meet the teacher", "Your child in small groups", "Teacher Meera says hello"], ["Sitar photo", "Hands on the strings", "Picture", "", "Learn the sitar", "Classes near you", "Sitar close-up"]])


def ga4(w, d):
    d.mkdir(parents=True, exist_ok=True)
    g, m = w.sum(w.g, ["campaign"], FOCUS), w.sum(w.m, ["campaign"], FOCUS)
    G, ML = {k[0]: v for k, v in g.items()}, {k[0]: v for k, v in m.items()}
    booked = {c: round(t["res"] * .94) for c, t in G.items()}
    lead = max(1, round(ML["Trial_Leads"]["leads"] * .13))
    src = [("google / cpc", sum(t["clicks"] for c, t in G.items() if c != "YT_Awareness") * .9, .52, sum(booked.values())), ("facebook / paid", ML["Trial_Leads"]["opens"] * .55, .22, round(lead * .6)), ("ig / paid_social", ML["Trial_Leads"]["opens"] * .33, .2, lead - round(lead * .6)),
           ("(direct) / (none)", 2650, .41, 84), ("google / organic", 1840, .58, 71), ("instagram.com / referral", 690, .3, 6), ("listing.example / referral", 310, .49, 12)]
    extra = ML["Traffic_Website"]["opens"] * .8
    src[1] = (src[1][0], src[1][1] + extra, .12, src[1][3])
    rows = [[s, round(n), round(n * k), f"{n * k * .8:.2f}", r] for s, n, k, r in src]
    head = ["Session source / medium", "Sessions", "Engaged sessions", "Average engagement time per session", "Key events"]
    ga4_csv(d / "Traffic_acquisition_source_medium.csv", "Traffic acquisition: Session source / medium", FOCUS, head, rows)
    ga4_csv(d / "Traffic_acquisition_campaign.csv", "Traffic acquisition: Session campaign", FOCUS, ["Session campaign", "Sessions", "Engaged sessions", "Key events"], [[c, round(t["clicks"] * .9), round(t["clicks"] * .5), booked[c]] for c, t in G.items()] + [["Trial_Leads", round(ML["Trial_Leads"]["opens"] * .88), round(ML["Trial_Leads"]["opens"] * .2), lead], ["Traffic_Website", round(extra), round(extra * .08), 0], ["(not set)", 1210, 480, 12]])
    total = sum(r[-1] for r in rows)
    seen = sum(r[1] for r in rows)
    pages = [("/music-classes-jaipur", .24, .38), ("/", .46, .27), ("/trial-class", .24, .33), ("/teachers", .06, .02)]
    ga4_csv(d / "Landing_page.csv", "Landing page", FOCUS, ["Landing page + query string", "Sessions", "Active users", "Key events"], [[p, n, round(n * .84), r] for (p, *_), n, r in zip(pages, parts(seen, [x[1] for x in pages]), parts(total, [x[2] for x in pages]))])
    by_day = [0] * 91
    weight = [(1.0 if FOCUS[0] + dt.timedelta(i) < STEP else .45) * w.r.uniform(.72, 1.28) for i in range(91)]
    by_day = parts(total, weight)
    ga4_csv(d / "Events.csv", "Events: Event name", FOCUS, ["Event name", "Event count", "Total users"], [["page_view", seen * 2, round(seen * .8)], ["form_start", 3900, 3420], ["trial_booked", total, total]], (["page_view", "trial_booked"], [[a, b] for a, b in zip(parts(seen * 2, [1] * 91), by_day)]))
    late = sum(by_day[(STEP - FOCUS[0]).days:])
    steps = lambda *n: [[p, round(k * 1.12), k] for p, k in zip(("/book/instrument", "/book/slot", "/book/school-and-parent", "/book/phone", "/book/done"), n) if k]
    ga4_csv(d / "Pages_and_screens.csv", "Pages and screens", FOCUS, ["Page path and screen class", "Views", "Active users"], [["/", 14210, 9100], ["/teachers", 3120, 2480], *steps(5210, 3140, late * 3, 1890, total)])
    ga4_csv(d / "Pages_and_screens_since_17_August.csv", "Pages and screens", (STEP, FOCUS[1]), ["Page path and screen class", "Views", "Active users"], [["/", 6480, 4150], ["/teachers", 1390, 1120], *steps(2380, 1430, late * 3, round(late * 1.3), late)])
    ga4_csv(d / "Demographic_details_region.csv", "Demographic details: Region", FOCUS, ["Region", "Active users", "Sessions", "Key events"], [[a, round(seen * k * .8), round(seen * k), q] for (a, k, _), q in zip([("Rajasthan", .47, 70), ("Madhya Pradesh", .17, 24), ("Karnataka", .15, 2), ("Telangana", .11, 1), ("Delhi", .10, 3)], parts(total, [70, 24, 2, 1, 3]))])
    google_csv(d / "settings from the screen.csv", "GA4 settings, as seen on the screen", (YEAR[1], YEAR[1]), ["Setting", "Value"], [["Key events", "trial_booked, form_start, scroll"], ["How long details are kept", "2 months"], ["Google Ads", "Linked"], ["Own team's visits", "Not filtered"]])


def gtm(w, d):
    d.mkdir(parents=True, exist_ok=True)
    v = {"exportFormatVersion": 2, "containerVersion": {"trigger": [{"triggerId": "11", "name": "Form opened"}, {"triggerId": "12", "name": "Trial booked"}],
         "tag": [{"name": "GA4 tag", "type": "googtag", "firingTriggerId": ["2147479553"], "parameter": [{"value": "G-ABCDE12345"}]}, {"name": "GA4 trial_booked", "type": "gaawe", "firingTriggerId": ["12"], "parameter": [{"value": "trial_booked"}]},
                 {"name": "Meta pixel", "type": "html", "firingTriggerId": ["2147479553"], "parameter": [{"value": "fbq('init', '123456789012345')"}]}, {"name": "Meta Lead", "type": "html", "firingTriggerId": ["11"], "parameter": [{"value": "fbq('track', 'Lead')"}]}, {"name": "Old chat box", "type": "html", "paused": True, "firingTriggerId": ["2147479553"]}]}}
    (d / "GTM-INVENTED_workspace.json").write_text(json.dumps(v, indent=1), encoding="utf-8")
    google_csv(d / "versions from the screen.csv", "Versions, as seen on the screen", (YEAR[1], YEAR[1]), ["Version", "Date", "Note"], [["7", "17 Aug 2026", "New form steps"], ["Waiting", "", "3 changes not published"]])


def brief(have, access="exports"):
    shop = {"result": ["sale", "sales"], "count": {"google": "results", "meta": "purchases", "ga4": "results"}, "count_name": {}} if SHOP[0] else {}
    return {"brand": BRAND, "logo": "none", "have": have, "access": access, "currency": "INR", "focus": [d.isoformat() for d in FOCUS], "year": [d.isoformat() for d in YEAR], "plan_months": ["October 2026", "November 2026", "December 2026"],
            "result": ["booking", "bookings"], "count": {"google": "results", "meta": "leads", "ga4": "results"}, "count_name": {"meta": ["opened form", "opened forms"]}, "ga4_event": "trial_booked", "core_markets": {"primary": CORE[0], "secondary": CORE[1], "names": {}},
            "priority": {"name": "Parents", "field": "age", "values": ["35 to 44", "45 to 54"], "others": "Everyone else"}, "reader": "The two founders. They teach music and do not know ad words", "never_write": ["Some One", "someone@agency.example"], "files": {}, **shop}


def make(work, have, seed=11, shop=False):
    """Writes a whole work folder and returns the world behind it."""
    work, w, SHOP[0] = Path(work), World(seed), shop
    for s, f in (("google", google), ("meta", meta), ("ga4", ga4), ("gtm", gtm)):
        if s in have:
            f(w, work / "exports" / s)
    (work / "brief.json").write_text(json.dumps(brief(have), ensure_ascii=False, indent=1), encoding="utf-8")
    return w


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    make(sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "google,meta,ga4,gtm,website").split(","), shop="shop" in sys.argv[3:])
    print(f"Made up {BRAND} in {sys.argv[1]}")
