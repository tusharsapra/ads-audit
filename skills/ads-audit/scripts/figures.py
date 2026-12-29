"""Draws the pictures of the plan: charts, steps, people, phone screens and ad sketches. One browser run draws all of them.

    python figures.py WORK           draws every picture in plan.json into WORK/pictures/plan
    python figures.py WORK NAME      draws only that one

Numbers can come straight from a tab of the audit, so that nobody types them twice:
    "rows": {"tab": "Platforms", "table": "Last three months", "column": "Cost per booking"}
The kinds, and what each one needs, are in references/plan.md. Needs Chrome, Edge or Chromium.
"""
import base64
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import book as B
import kit as K
import tables as T

WIDE = 657  # as wide as the text on an A4 page
C = {"main": K.MAIN, "second": K.SECOND, "pale": K.EDGE, "soft": K.SOFT, "dark": K.INK, "grey": K.GREY, "accent": K.HIGHLIGHT}
ORDER = ["main", "second", "pale", "grey", "dark"]
CSS = f"""*{{box-sizing:border-box;margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
@page{{size:{WIDE}px 1500px;margin:0}}
body{{width:{WIDE}px;background:#fff;font-family:Arial,'Liberation Sans','Nirmala UI','Noto Sans Devanagari','Noto Sans',sans-serif;color:#{K.TEXT};font-size:12px;line-height:1.35}}
section{{width:{WIDE}px;break-after:page;overflow:hidden}} section:last-child{{break-after:auto}}
h3{{font-size:13px;color:#{K.INK};font-weight:700;margin-bottom:9px}} .m{{color:#{K.MUTED};font-size:11px}} .n{{margin-top:9px}} .row{{display:flex}} svg{{display:block}}
text{{font-family:Arial,'Liberation Sans',sans-serif}} .c{{text-align:center}} b{{font-weight:700}}"""


class Stop(Exception):
    pass


def esc(s):
    return html.escape(str(s), quote=False)


def wide(s, px=12, bold=False):
    return K.width(s, bold, px * .75) * 1.03


def paint(name):
    """A colour by its name in the brand (main, second, pale, soft, dark, grey, accent) or as six digits."""
    return "#" + C.get(name, str(name).lstrip("#"))


def once(shown, side):
    """"₹35" typed beside a bar of 35 is the same number in better writing, so only that is shown."""
    digits = lambda t: re.sub(r"[^\d.]", "", str(t)).strip(".")
    return (side, "") if digits(side) and digits(side) == digits(shown) else (shown, side)


def ink(fill):
    return "#" + K.on(fill)


def icon(kind, h, fill):
    """A simple figure of a person. Shapes only, so nobody real is shown."""
    man = '<circle cx="8" cy="5" r="4.4"/><path d="M0.8 24v-6.2a7.2 7.2 0 0 1 14.4 0V24z"/>'
    woman = '<path d="M8 0.2c-3 0-5 2.1-5 5v4.6h10V5.200c0-2.900-2-5-5-5z" opacity=".55"/><circle cx="8" cy="5.400" r="3.700"/><path d="M8 10.200c-2.700 0-4 1.600-4.700 3.900L0.400 24h15.200l-2.900-9.900c-.7-2.300-2-3.900-4.700-3.900z"/>'
    one = lambda k, x, y, s, c: f'<g transform="translate({x},{y}) scale({s})" fill="{c}">{woman if k == "woman" else man}</g>'
    if kind == "family":
        w, body = 46, one("man", 0, 0, 1, paint("dark")) + one("woman", 17, 0, 1, fill) + one("man", 34, 9, .62, paint("second"))
    elif kind == "couple":
        w, body = 34, one("woman", 0, 0, 1, fill) + one("man", 18, 0, 1, paint("dark"))
    elif kind == "child":
        w, body = 16, one("man", 2.500, 7, .7, fill)
    else:
        w, body = 16, one(kind, 0, 0, 1, fill)
    return f'<svg width="{w * h / 24:.1f}" height="{h}" viewBox="0 0 {w} 24">{body}</svg>'


class Maker:
    def __init__(self, work, ctx=None, sheet=None, accent=None):
        self.work = Path(work)
        self.sheet = sheet if sheet is not None else (K.read_json(self.work / "sheet.json", "sheet.json") if (self.work / "sheet.json").exists() else {})
        self.ctx = ctx or T.Context(work, self.sheet)
        self.n, self.done = self.ctx.n, {}
        if accent:
            C["accent"] = accent.lstrip("#")

    # ---------- where the numbers come from ----------

    def table(self, tab, title=None):
        """A finished table of the audit."""
        key = (tab, title)
        if key not in self.done:
            t = next((t for t in self.sheet.get("tabs", []) if self.ctx.say(t["tab"]).lower() == tab.lower() or t["tab"].lower() == tab.lower()), None)
            if not t:
                raise Stop(f"no tab called '{tab}' in sheet.json")
            pick = [q for q in t["tables"] if title is None or self.ctx.say(q.get("title") or "").lower() == str(title).lower()]
            if not pick:
                raise Stop(f"no table called '{title}' on the tab '{tab}'. Tables: {', '.join(repr(self.ctx.say(q.get('title') or '')) for q in t['tables'])}")
            self.done[key] = T.resolve(pick[0], self.ctx)
        return self.done[key]

    def data(self, rows):
        """[(name, value, text beside it, format)] from typed rows, or from a tab of the audit."""
        if isinstance(rows, list):
            return [(r[0], r[1], r[2] if len(r) > 2 else "", None) for r in rows]
        t = self.table(rows["tab"], rows.get("table"))
        name = t.cols[1 if t.pics else 0].head
        for c in (rows["column"], rows.get("side")):
            if c and c not in [q.head for q in t.cols]:
                raise Stop(f"the table has no column '{c}'. Columns: {', '.join(q.head for q in t.cols)}")
        kind = {c.head: c.fmt for c in t.cols}
        out = [(str(d[name]), d.get(rows["column"]), self.n.say(d.get(rows["side"]), kind[rows["side"]]) if rows.get("side") else "", kind[rows["column"]]) for d in t.values]
        if rows.get("only"):
            have = {q[0]: q for q in out}
            gone = [x for x in rows["only"] if x not in have]
            if gone:
                raise Stop(f"no row called '{gone[0]}'. Rows: {', '.join(have)}")
            out = [have[x] for x in rows["only"]]
        out = [(rows.get("names", {}).get(a, a), b if B.is_num(b) else None, (rows["words"].replace("{}", s) if rows.get("words") else s) if s else "", f) for a, b, s, f in out]
        return out

    def image(self, path):
        p = Path(path) if Path(path).is_absolute() else self.work / path
        if not p.exists():
            raise Stop(f"picture not found: {path}")
        kind = {".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}.get(p.suffix.lower(), "png")
        return f"data:image/{kind};base64," + base64.b64encode(p.read_bytes()).decode()

    # ---------- charts ----------

    def frame(self, s, body):
        head, note = s.get("title"), s.get("note")
        return (f"<h3>{esc(head)}</h3>" if head else "") + body + (f'<p class="m n">{esc(note)}</p>' if note else "")

    def bars(self, s, w):
        """Bars lying down. steps: true writes how many of 100 are left after each step."""
        rows = [r for r in self.data(s["rows"]) if r[1] is not None]
        if not rows:
            raise Stop("no numbers to draw")
        fmt, top, hot = s.get("fmt") or rows[0][3] or "num", s.get("max") or max(r[1] for r in rows), s.get("highlight") or []
        if s.get("steps"):
            rows = [(a, v, f"{100 * v / rows[0][1]:.0f} of 100" if i else "", f) for i, (a, v, _, f) in enumerate(rows)]
        rows = [(a, v, *once(self.n.say(v, fmt), side)) for a, v, side, _ in rows]
        lab = min(w * .4, max(wide(r[0], 12, r[0] in hot) for r in rows) + 2)
        end = max(wide(r[2], 12, True) + (wide(r[3], 11) + 8 if r[3] else 0) for r in rows)
        room, out = w - lab - end - 24, ""
        if room < 60:
            raise Stop("the texts beside the bars are too long")
        for a, v, shown, side in rows:
            fill = paint((s.get("colours") or {}).get(a) or ("main" if not hot or a in hot else "second"))
            out += (f'<div class="row" style="align-items:center;min-height:{s.get("row", 25)}px"><span style="flex:none;width:{lab:.0f}px;text-align:right;padding:2px 0;line-height:1.2{";font-weight:700" if a in hot else ""}">{esc(a)}</span>'
                    f'<span style="flex:none;margin:0 8px;width:{max(1.5, room * v / top):.1f}px;height:18px;border-radius:2px;background:{fill}"></span><b>{esc(shown)}</b><span class="m" style="margin-left:8px;white-space:nowrap">{esc(side)}</span></div>')
        return self.frame(s, out)

    def columns(self, s, w):
        """Bars standing up. The third cell of a row is a small line under its name."""
        rows = self.data(s["rows"])
        seen = [r[1] for r in rows if r[1] is not None]
        if not seen:
            raise Stop("no numbers to draw")
        fmt, top, tall, hot = s.get("fmt") or rows[0][3] or "num", s.get("max") or max(seen), s.get("height", 116), s.get("highlight") or []
        each, out, under = w / len(rows), "", ""
        for a, v, side, _ in rows:
            fill = paint((s.get("colours") or {}).get(a) or ("main" if not hot or a in hot else "second"))
            bar = f'<b class="c" style="display:block;margin-bottom:3px">{esc(self.n.say(v, fmt))}</b><div style="height:{max(1.5, tall * v / top):.1f}px;width:{min(54, each * .68):.0f}px;margin:0 auto;border-radius:2px 2px 0 0;background:{fill}"></div>' if v is not None else f'<p class="m c">{esc(s.get("blank", "not counted"))}</p>'
            out += f'<div style="flex:1">{bar}</div>'
            under += f'<div class="c" style="flex:1;padding:5px 3px 0"><p>{esc(a)}</p><p class="m" style="font-size:10.5px">{esc(side)}</p></div>'
        band = "".join(f'<div class="c" style="flex:{b["columns"]};margin-right:8px;border-radius:4px;padding:4px 2px;font-weight:700;background:{paint(b.get("colour", "soft"))};color:{ink(paint(b.get("colour", "soft")))}">{esc(b["text"])}</div>' if b.get("text") else f'<div style="flex:{b["columns"]}"></div>' for b in s.get("bands", []))
        return self.frame(s, (f'<div class="row" style="margin-bottom:12px">{band}</div>' if band else "") + f'<div class="row" style="align-items:flex-end;border-bottom:1px solid #C8C8D0">{out}</div><div class="row">{under}</div>')

    def hundred(self, s, w):
        """Where every 100 goes. Any numbers will do: each row is turned into parts of 100. A row can also come from a tab of the audit."""
        names, left, unit, out = s["parts"], 0 if w < 460 else max(wide(r[0]) for r in s["rows"]) + 14, s.get("unit", self.n.symbol), ""
        keys = [(s.get("colours") or {}).get(n) or ORDER[i % 5] for i, n in enumerate(names)]
        rounded = False
        for lab, vals in s["rows"]:
            if isinstance(vals, dict):
                got = {q[0]: q[1] for q in self.data(vals)}
                gone = [n for n in names if n not in got]
                if gone:
                    raise Stop(f"'{vals['tab']}' has no row called '{gone[0]}'. Rows: {', '.join(got)}")
                vals = [got[n] or 0 for n in names]
            if len(vals) != len(names):
                raise Stop(f"'{lab}' has {len(vals)} numbers for {len(names)} parts")
            part = [round(100 * v / sum(vals)) for v in vals]
            rounded |= sum(part) != 100
            bar = ""
            for k, v in zip(keys, part):
                if v:
                    px, f = (w - left) * v / 100, paint(k)
                    small = px < 26
                    bar += f'<div class="c" style="position:relative;width:{px:.1f}px;height:27px;border-right:2px solid #fff;background:{f};color:{ink(f)};line-height:27px;font-weight:700">' + (f'<span style="position:absolute;left:-8px;right:-8px;top:-21px;color:#{K.TEXT};font-size:11px">{v}</span>' if small else f"{unit}{v}") + "</div>"
            tight = any(0 < (w - left) * v / 100 < 26 for v in part)
            name = f'<span style="flex:none;width:{left:.0f}px">{esc(lab)}</span>' if left else ""
            out += ("" if left else f'<p style="margin:8px 0 {15 if tight else 4}px">{esc(lab)}</p>') + f'<div class="row" style="align-items:center;margin-bottom:8px{";margin-top:14px" if tight and left else ""}">{name}{bar}</div>'
        key = "".join(f'<span class="m" style="margin-right:16px;white-space:nowrap"><i style="display:inline-block;width:11px;height:11px;border-radius:2px;background:{paint(k)};margin-right:5px;vertical-align:-1px"></i>{esc(n)}</span>' for n, k in zip(names, keys))
        if rounded:
            s = {**s, "note": " ".join(x for x in (s.get("note"), "Rounded, so a row may add up to 99 or 101.") if x)}
        return self.frame(s, out + f'<div style="margin:4px 0 0 {left:.0f}px;line-height:1.7">{key}</div>')

    def people(self, s, w):
        """What the same money brought, one figure for each person."""
        rows, out = self.data(s["rows"]), ""
        lab = max(max(wide(r[0], 13, True), wide(r[2], 11)) for r in rows) + 16
        room = w - lab - max(wide(f"{r[1]:.0f} {s.get('word', '')}", 14, True) for r in rows) - 14
        if max(r[1] for r in rows) * 13 > room:
            raise Stop("too many people to draw. Use a smaller amount of money")
        h = min(27, room / max(r[1] for r in rows) / 16 * 24 * .82)
        for i, (a, v, side, _) in enumerate(rows):
            fill = paint((s.get("colours") or {}).get(a) or ("main" if i == 0 else "second"))
            if round(v) < 1:
                raise Stop(f"'{a}' has less than one person. Use a larger amount of money")
            out += f'<div class="row" style="align-items:center;margin-bottom:14px"><div style="flex:none;width:{lab:.0f}px"><b style="font-size:13px">{esc(a)}</b><p class="m">{esc(side)}</p></div>' + "".join(f'<span style="margin-right:{h * .15:.1f}px">{icon(s.get("icon", "man"), h, fill)}</span>' for _ in range(round(v))) + f'<b style="font-size:14px;color:#{K.INK};margin-left:8px;white-space:nowrap">{round(v)} {esc(s.get("word", ""))}</b></div>'
        return self.frame(s, out)

    def one_in(self, s, w):
        """1 in 12: a small crowd with some of them in colour."""
        on, of, line = s["on"], s["of"], s.get("line") or (6 if s["of"] > 5 else s["of"])
        h = min(46, (w / line - 9) / 16 * 24)
        crowd = "".join(f'<span style="width:{100 / line:.2f}%;margin-bottom:12px">{icon(s.get("icon_on", "man") if i < on else s.get("icon", "man"), h, paint("accent" if i < on else "second"))}</span>' for i in range(of))
        return self.frame(s, f'<div class="row" style="flex-wrap:wrap;width:{min(w, line * (h * 16 / 24 + 9)):.0f}px">{crowd}</div>' + (f"<p>{esc(s['text'])}</p>" if s.get("text") else ""))

    def trend(self, s, w):
        """One or two lines over time, under each other, with the days that changed something."""
        panels, scales, left = [(p, self.data(p["values"])) for p in s["panels"]], [], 30
        for p, rows in panels:
            seen = [r[1] for r in rows if r[1] is not None]
            if not seen or max(seen) <= 0:
                raise Stop(f"'{p['title']}' has no numbers to draw")
            jump, n, fmt = B.step(max(seen) * 1.06), 1, p.get("fmt") or rows[0][3] or "num"
            while n * jump < max(seen) * 1.06:
                n += 1
            scales.append((seen, jump, n, fmt))
            left = max([left] + [wide(self.n.say(i * jump, fmt), 11) + 9 for i in range(n + 1)])
        top, out, right = 0, "", w - 14
        names = [r[0] for r in panels[0][1]]
        slot = (right - left) / len(names)
        mid = lambda i: left + slot * (i + .5)
        text = lambda x, y, t, size=11, fill="#" + K.MUTED, at="start", bold=False: f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{at}"{" font-weight=\"700\"" if bold else ""}>{esc(t)}</text>'
        events, ends = [], []
        for e in s.get("events", []):
            if e["at"] not in names:
                raise Stop(f"the event '{e['text']}' is at '{e['at']}', which is not on the chart. Use one of: {', '.join(names)}")
            x = left + slot * (names.index(e["at"]) + e.get("shift", 0))
            size, flip = wide(e["text"], 11), x + wide(e["text"], 11) + 6 > right
            a, b = (x - 5 - size, x) if flip else (x, x + 5 + size)
            level = next(k for k in range(9) if all(b < p or a > q or k != l for p, q, l in ends))
            ends.append((a, b, level))
            events.append((x, e["text"], flip, level))
        lift = 15 * (max((e[3] for e in events), default=-1) + 1)
        for k, (p, rows) in enumerate(panels):
            if [r[0] for r in rows] != names:
                raise Stop("all lines need the same weeks or months")
            (seen, jump, n, fmt), tall, up = scales[k], p.get("height", 150 if k == 0 else 78), lift if k == 0 else 0
            most = n * jump
            base = top + 26 + up + tall
            y = lambda v: base - tall * v / most
            out += text(0, top + 12, p["title"], 13, "#" + K.INK, bold=True)
            for i in range(n + 1):
                out += f'<line x1="{left:.1f}" y1="{y(i * jump):.1f}" x2="{right}" y2="{y(i * jump):.1f}" stroke="{"#C8C8D0" if i == 0 else "#" + K.HAIR}"/>' + text(left - 6, y(i * jump) + 4, self.n.say(i * jump, fmt), at="end")
            for x, t, flip, level in events:
                out += f'<line x1="{x:.1f}" y1="{top + 22 + (level * 15 if k == 0 else 0):.1f}" x2="{x:.1f}" y2="{base:.1f}" stroke="#9AA0AE" stroke-dasharray="3 3"/>' + (text(x - 5 if flip else x + 5, top + 31 + level * 15, t, at="end" if flip else "start") if k == 0 else "")
            color, run = paint(p.get("colour", "main" if k == 0 else "second")), []
            for i, r in enumerate([*rows, (None, None)]):
                if r[1] is not None:
                    run.append((mid(i), y(r[1])))
                elif run:
                    out += f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in run)}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round"/>' + "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.6" fill="{color}" stroke="#fff" stroke-width="1.4"/>' for a, b in run)
                    run = []
            last = max(i for i, r in enumerate(rows) if r[1] is not None)
            for i, r in enumerate(rows):
                if r[1] is not None and (r[0] in p["mark"] if "mark" in p else r[1] == max(seen) or i == last):
                    near = [q[1] for q in rows[max(0, i - 1):i + 2] if q[1] is not None and q is not r]
                    low = near and max(near) - r[1] > most * .12 and y(r[1]) + 20 < base  # in a dip the number goes under the point
                    out += text(mid(i), y(r[1]) + (19 if low else -9), self.n.say(r[1], fmt), 12, "#" + K.TEXT, "middle", True)
            top = base + (30 if k < len(panels) - 1 else 0)
        each = max(1, round(max(wide(n, 11) for n in names) / slot + .55))
        out += "".join(text(mid(i), top + 17, n, at="middle") for i, n in enumerate(names) if i % each == 0)
        return self.frame(s, f'<svg width="{w}" height="{top + 22:.0f}" viewBox="0 0 {w} {top + 22:.0f}">{out}</svg>')

    def pair(self, s, w):
        """Two small pictures side by side."""
        a = round((w - 44) * s.get("split", .5))
        one = lambda q, k: getattr(self, self.kind(q))(q, k)
        return f'<div class="row"><div style="width:{a}px">{one(s["left"], a)}</div><div style="width:44px;position:relative"><i style="position:absolute;left:21px;top:2px;bottom:2px;border-left:1px solid #{K.LINE}"></i></div><div style="width:{w - 44 - a}px">{one(s["right"], w - 44 - a)}</div></div>'

    # ---------- steps and time ----------

    def arrows(self, w, items, fills, tall, tip=14, gap=7):
        """Arrows in a row, each pointing at the next. items: the HTML inside each one."""
        n = len(items)
        each, out = (w - gap * (n - 1)) / n, ""
        for i, (body, fill) in enumerate(zip(items, fills)):
            x = i * (each + gap)
            notch = f"L{x + tip:.1f} {tall / 2}" if i else ""
            out += (f'<svg style="position:absolute;left:0;top:0" width="{w}" height="{tall}"><path d="M{x:.1f} 0H{x + each - tip:.1f}L{x + each:.1f} {tall / 2}L{x + each - tip:.1f} {tall}H{x:.1f}{notch}Z" fill="{fill}"/></svg>'
                    f'<div class="c" style="position:absolute;left:{x + (tip + 5 if i else 7):.1f}px;top:0;width:{each - tip - (tip + 7 if i else 9):.1f}px;height:{tall}px;display:flex;flex-direction:column;justify-content:center;line-height:1.25;color:{ink(fill)}">{body}</div>')
        return f'<div style="position:relative;height:{tall}px">{out}</div>', each, gap

    def order(self, s, w):
        """Work that has to be done one step after the other. steps: [what, when]"""
        steps = s["steps"]
        if not 2 <= len(steps) <= 6:
            raise Stop("an order needs 2 to 6 steps")
        fills = [paint("dark" if i == len(steps) - 1 else "soft") for i in range(len(steps))]
        size = 12 if len(steps) < 5 else 11
        each = (w - 7 * (len(steps) - 1)) / len(steps) - 37
        tall = 30 + 14 * max(len(K.fold(a, each, False, size * .75)) for a, *_ in steps) + 8
        body, each, gap = self.arrows(w, [f'<b style="font-size:13px">{i}</b><span style="font-size:{size}px">{esc(a)}</span>' for i, (a, *_) in enumerate(steps, 1)], fills, tall)
        when = "".join(f'<div class="m c" style="width:{each:.1f}px;margin-right:{gap}px">{esc(q[1]) if len(q) > 1 else ""}</div>' for q in steps)
        return self.frame(s, body + f'<div class="row" style="margin-top:6px;width:{w + gap}px">{when}</div>')

    def road(self, s, w):
        """The months of the plan. gates: what must be true before the next month starts."""
        months, gates, n = s["months"], s.get("gates", []), len(s["months"])
        fills = [paint(k) for k in (["soft", "pale", "dark"] if n == 3 else ["soft"] * (n - 1) + ["dark"])]
        body, each, gap = self.arrows(w, [f'<b style="font-size:14px">{esc(a)}</b><span>{esc(b)}</span>' for a, b in months], fills, 62, 18)
        out = ""
        if gates:
            if len(gates) != n - 1:
                raise Stop(f"{n} months need {n - 1} gates")
            for i, g in enumerate(gates):
                x = (i + 1) * (each + gap) - gap / 2 - 5
                half = min(each / 2 - 4, x, w - x)
                out += f'<i style="position:absolute;left:{x:.1f}px;top:3px;height:14px;border-left:1px solid #9AA0AE"></i><i style="position:absolute;left:{x - 3.5:.1f}px;top:15px;width:8px;height:8px;border-radius:4px;background:{paint("main")}"></i><p class="c" style="position:absolute;left:{x - half:.1f}px;width:{2 * half:.1f}px;top:28px;font-size:11px">{esc(g)}</p>'
            out = f'<div style="position:relative;height:{34 + 15 * max(len(K.fold(g, each - 14, False, 8.25)) for g in gates)}px">{out}</div>'
        return self.frame(s, body + out)

    # ---------- people, pages and ads ----------

    def personas(self, s, w):
        """Who we speak to. people: [{who, sub, icon, rows: [[what, answer]], say}]"""
        out = ""
        for p in s["people"]:
            rows = "".join(f'<p style="margin-top:8px"><span class="m" style="display:block">{esc(a)}</span>{esc(b)}</p>' for a, b in p["rows"])
            say = f'<p style="margin-top:auto;padding-top:11px"><span style="display:block;background:{paint("soft")};border-radius:6px;padding:8px 10px;color:#{K.INK};font-weight:700;font-size:13px">{esc(p["say"])}</span></p>' if p.get("say") else ""
            out += f'<div style="flex:{p.get("width", 1)};border:1px solid {paint("pale")};border-radius:8px;padding:13px 14px;display:flex;flex-direction:column"><div class="row" style="gap:11px;align-items:center">{icon(p.get("icon", "man"), 36, paint(p.get("colour", "main")))}<div><h3 style="margin:0">{esc(p["who"])}</h3><p class="m">{esc(p.get("sub", ""))}</p></div></div>{rows}{say}</div>'
        return self.frame(s, f'<div class="row" style="gap:12px;align-items:stretch">{out}</div>')

    def screen(self, blocks, color, wide_px):
        """A sketch of a page, built from simple blocks. A block with "pin" gets that number beside it."""
        out, side = "", f"padding:0 10px"
        for b in blocks:
            pin = f'<span style="position:absolute;right:3px;top:0;{PIN};background:{color}">{b["pin"]}</span>' if b.get("pin") else ""
            (kind, v), = [(k, x) for k, x in b.items() if k != "pin"]
            if kind == "logo":
                body = f'<img src="{self.image(v)}" style="max-width:84px;max-height:30px;display:block">' if Path(str(v)).suffix else f'<b style="font-size:13px;color:#{K.INK}">{esc(v)}</b>'
            elif kind == "picture":
                body = f'<img src="{self.image(v)}" style="width:{wide_px}px;margin:0 -10px;display:block">'
            elif kind == "title":
                body = f'<b style="display:block;font-size:15px;line-height:1.28;color:#{K.INK};padding-right:18px">{esc(v)}</b>'
            elif kind == "ask":
                body = f'<b style="display:block">{esc(v)}</b>'
            elif kind == "choices":
                body = '<div style="display:flex;flex-wrap:wrap;gap:4px;padding-right:14px">' + "".join(f'<span style="border:1px solid {paint("accent")};border-radius:12px;padding:2px 8px;font-size:10.5px;{"background:" + paint("accent") + ";color:#fff" if i == 0 else "color:" + paint("accent")}">{esc(x)}</span>' for i, x in enumerate(v)) + "</div>"
            elif kind == "field":
                body = f'<div style="border:1px solid #{K.GREY};border-radius:6px;padding:6px 8px;font-size:11px;color:#{K.MUTED}">{esc(v)}</div>'
            elif kind == "button":
                body = f'<div class="c" style="background:{paint("accent")};color:#fff;border-radius:6px;padding:7px {20 if pin else 4}px 7px 4px;font-weight:700">{esc(v)}</div>'
            elif kind == "three":
                body = f'<div class="row c" style="justify-content:space-between;gap:6px;font-size:9.5px;color:#{K.INK};border-top:1px solid #{K.LINE};padding:{"20px 0 0" if pin else "8px 0 0"}">' + "".join(f'<span style="flex:1">{esc(x)}</span>' for x in v) + "</div>"
            elif kind == "text":
                body = f'<p style="font-size:10.5px;padding-right:14px">{esc(v)}</p>'
            else:
                raise Stop(f"unknown block '{kind}' on a page sketch. Use logo, picture, title, text, ask, choices, field, button, three")
            out += f'<div style="position:relative;{side};margin-top:9px">{body}{pin}</div>'
        return out

    def phones(self, s, w):
        """The page today beside the page we suggest. Each side: title, shot (a picture) or screen (blocks), notes with numbers."""
        sides, half = [s["left"], s["right"]], (w - 18) / 2
        wide_px, tall = 166, s.get("height", 332 if any(q.get("shot") for q in sides) else 236)  # a picture of a page needs the height, a sketch brings its own
        out = ""
        for q, color in zip(sides, (paint("dark"), paint("accent"))):
            if q.get("shot"):
                view = f'<div style="position:absolute;inset:0;overflow:hidden"><img src="{self.image(q["shot"])}" style="width:{wide_px}px;display:block"></div>' + "".join(f'<span style="position:absolute;left:{x * wide_px / 100:.0f}px;top:{y * tall / 100:.0f}px;{PIN};background:{color}">{i}</span>' for i, (x, y) in enumerate(q.get("pins", []), 1))
            else:
                view = self.screen(q["screen"], color, wide_px)
            notes = "".join(f'<div class="row" style="gap:7px;margin-top:12px"><span style="flex:none;{PIN};box-shadow:none;background:{color}">{i}</span><p>{esc(t)}</p></div>' for i, t in enumerate(q["notes"], 1))
            phone = f"position:relative;flex:none;width:{wide_px + 10}px;min-height:{tall + 10}px;padding-bottom:12px;border:5px solid #{K.INK};border-radius:20px;overflow:hidden;background:#fff"  # both phones grow with the longer sketch
            out += f'<div style="width:{half:.0f}px;display:flex;flex-direction:column"><h3>{esc(q["title"])}</h3><div class="row" style="gap:10px;flex:1;align-items:stretch"><div style="{phone}">{view}</div><div style="flex:1;padding-top:26px">{notes}</div></div></div>'
        return self.frame(s, f'<div class="row" style="gap:18px;align-items:stretch">{out}</div>')

    def ads(self, s, w):
        """Sketches of new ads. cards: [{who, line, button, means, hint, icon or picture}]"""
        out, under = "", ""
        for q in s["cards"]:
            art = f'<img src="{self.image(q["picture"])}" style="width:100%;height:100%;object-fit:cover">' if q.get("picture") else icon(q.get("icon", "man"), 66, paint(q.get("colour", "main")))
            out += (f'<div style="border:1px solid #{K.LINE};border-radius:8px;overflow:hidden;flex:1 1 0;display:flex;flex-direction:column"><div style="height:{s.get("art", 84)}px;background:{paint("soft")};display:flex;align-items:flex-end;justify-content:center;overflow:hidden">{art}</div>'
                    f'<div style="padding:10px 11px 11px;flex:1;display:flex;flex-direction:column"><p style="font-weight:700;font-size:14.5px;line-height:1.36;color:#{K.INK};flex:1">{esc(q["line"])}</p><div class="c" style="background:{paint("accent")};color:#fff;border-radius:5px;padding:6px 4px;margin-top:9px;font-size:11.5px;font-weight:700">{esc(q["button"])}</div></div></div>')
            under += f'<div style="flex:1 1 0"><p style="margin-top:8px;font-weight:700;color:#{K.INK}">{esc(q["who"])}</p>' + (f'<p>{esc(q["means"])}</p>' if q.get("means") else "") + (f'<p class="m" style="margin-top:2px">{esc(q["hint"])}</p>' if q.get("hint") else "") + "</div>"
        return self.frame(s, f'<div class="row" style="gap:14px;align-items:stretch">{out}</div><div class="row" style="gap:14px">{under}</div>')

    def link(self, s, w):
        """How a name tag on a link is read. words: [[word, what it says]]"""
        words, out = s["words"], ""
        joint = 14
        each = (w - joint * (len(words) - 1)) / len(words)
        for i, (a, b) in enumerate(words):
            fill = paint("main" if i % 2 == 0 else "dark")
            size = min(15, 15 * (each - 10) / max(1, wide(a, 15, True)))
            out += (f'<b class="c m" style="width:{joint}px;font-size:15px;line-height:34px">_</b>' if i else "") + f'<div class="c" style="width:{each:.1f}px"><div style="background:{fill};color:#fff;border-radius:5px;height:34px;line-height:34px;font-weight:700;font-size:{size:.1f}px">{esc(a)}</div><p class="m" style="margin-top:6px">{esc(b)}</p></div>'
        return self.frame(s, f'<p style="color:#{K.MUTED};margin-bottom:12px;overflow-wrap:anywhere">{esc(s["start"])}</p><div class="row">{out}</div>' + (f'<p style="margin-top:12px;font-size:12.5px">{esc(s["means"])}</p>' if s.get("means") else ""))

    def html(self, s, w):
        """Your own drawing, for a picture none of the kinds above can show."""
        return self.frame(s, s["html"])

    # ---------- all pictures in one go ----------

    KINDS = ("bars", "columns", "hundred", "people", "one_in", "trend", "pair", "order", "road", "personas", "phones", "ads", "link", "html")

    def kind(self, s):
        if s.get("kind") not in self.KINDS:
            raise Stop(f"unknown kind '{s.get('kind')}'. Use one of: {', '.join(self.KINDS)}")
        return s["kind"]

    def draw(self, specs, out):
        """{name: (file, width, height)}. Sizes are in pixels at 96 to the inch."""
        import pypdfium2 as pdfium
        from PIL import ImageChops, Image
        exe, body = browser(), ""
        if not exe:
            sys.exit("No Chrome, Edge or Chromium found, and one of them is needed to draw the pictures. Install one, or set the BROWSER_PATH variable to it.")
        for s in specs:
            try:
                body += f"<section>{getattr(self, self.kind(s))(s, WIDE)}</section>"
            except (Stop, T.Missing) as e:
                sys.exit(f"Picture '{s.get('name')}': {e}.")
            except (KeyError, TypeError, ValueError, IndexError) as e:
                sys.exit(f"Picture '{s.get('name')}' ({s.get('kind')}): something is missing or in the wrong place ({type(e).__name__}: {e}). See references/plan.md.")
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        made = {}
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            page, pdf = Path(tmp) / "pictures.html", Path(tmp) / "pictures.pdf"
            page.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>', encoding="utf-8")
            alone = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
            r = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", *alone, f"--user-data-dir={Path(tmp) / 'profile'}", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.as_uri()], capture_output=True, timeout=120)
            if not pdf.exists():
                sys.exit(f"The browser did not draw the pictures: {r.stderr.decode('utf-8', 'replace')[-400:]}")
            doc = pdfium.PdfDocument(str(pdf))
            if len(doc) != len(specs):
                doc.close()
                sys.exit(f"{len(specs)} pictures came out as {len(doc)} pages, so one of them is taller than 1500 pixels. Split it.")
            for i, s in enumerate(specs):
                im = doc[i].render(scale=4).to_pil().convert("RGB")
                low = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
                if not low:
                    sys.exit(f"Picture '{s['name']}' came out empty.")
                im = im.crop((0, 0, im.width, min(im.height, low[3] + 6)))
                f = out / f"{s['name']}.png"
                im.quantize(200, dither=Image.Dither.NONE).save(f, optimize=True) if s["kind"] not in ("phones", "ads", "html") else im.save(f, optimize=True)
                made[s["name"]] = (f, WIDE, round(im.height * WIDE / im.width))
            doc.close()
        return made


PIN = "width:18px;height:18px;border-radius:9px;color:#fff;font-size:11px;font-weight:700;text-align:center;line-height:18px;box-shadow:0 0 0 2px #fff"


def browser():
    names = ("chrome", "google-chrome", "google-chrome-stable", "msedge", "microsoft-edge", "chromium", "chromium-browser")
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    places = [os.environ.get("BROWSER_PATH"), *[f"{r}\\{p}" for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe") for r in roots if r],
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", *[shutil.which(n) for n in names],
              *map(str, Path.home().glob(".cache/ms-playwright/chromium-*/chrome-linux*/chrome")), *map(str, Path("/opt/pw-browsers").glob("chromium-*/chrome-linux*/chrome"))]
    return next((p for p in places if p and Path(p).exists()), None)


def specs_of(plan):
    """The pictures of a plan, in order."""
    out = [b["fig"] for b in plan["blocks"] if "fig" in b]
    names = [s.get("name") for s in out]
    twice = {n for n in names if names.count(n) > 1 or not n}
    if twice:
        sys.exit(f"Every picture needs a name of its own: {', '.join(map(str, twice))}")
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work = Path(sys.argv[1])
    plan = K.read_json(work / "plan.json", "plan.json")
    specs = [s for s in specs_of(plan) if len(sys.argv) < 3 or s["name"] in sys.argv[2:]]
    if not specs:
        sys.exit("No picture with that name in plan.json.")
    made = Maker(work, accent=plan.get("accent")).draw(specs, work / "pictures" / "plan")
    for n, (f, w, h) in made.items():
        print(f"  {n}: {w} x {h}")
    print(f"{len(made)} pictures in {work / 'pictures' / 'plan'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
