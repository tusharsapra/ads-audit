"""Draws the spreadsheet: plain tables with live formulas, real charts and pictures. One tab never depends on another."""
import math
import sys

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference, Series
from openpyxl.chart.label import DataLabel, DataLabelList
from openpyxl.chart.marker import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Font as DFont, ParagraphProperties
from openpyxl.styles import Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.utils.units import pixels_to_EMU
from openpyxl.worksheet.pagebreak import Break

import kit as K

A = K.A
DASH = "–"
UNDER, ABOVE = Border(bottom=Side(style="thin", color=K.HAIR)), Border(top=Side(style="thin", color=K.SECOND))
KINDS = ("bar", "hbar", "stack", "hstack", "line")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Col:
    """One column. A worked-out column is one of: share of a column, ratio [top, bottom, times], add [columns], prev column."""
    def __init__(self, head, w=None, fmt=None, share=None, ratio=None, add=None, prev=None, total="sum", align=None, bold=False):
        self.head, self.w, self.share, self.ratio, self.add, self.prev = head, w, share, ratio, add, prev
        self.calc = bool(share or ratio or add or prev)
        self.fmt = fmt or ("pct" if share or prev else "dec" if ratio else None if add else "text")
        self.total, self.align, self.bold = total, align, bold

    def parts(self):
        return [self.share] if self.share else list(self.ratio[:2]) if self.ratio else list(self.add) if self.add else [self.prev] if self.prev else []


class Table:
    def __init__(self, title, cols, rows, total=None, note=None, charts=(), pics=None, pic_h=84, page_break=False):
        self.title, self.cols, self.rows, self.total, self.note, self.charts = title, cols, rows, total, note, list(charts)
        self.pics, self.pic_h, self.page_break = pics, pic_h, page_break
        heads = [c.head for c in cols]
        twice = {h for h in heads if heads.count(h) > 1}
        if twice:
            self.stop(f"two columns are called {', '.join(sorted(twice))}")
        for c in cols:
            gone = [p for p in c.parts() if p not in heads]
            if gone:
                self.stop(f"'{c.head}' is worked out from '{gone[0]}', which is not a column here. Columns: {', '.join(heads)}")
            if c.add and not c.fmt:
                c.fmt = next(k.fmt for k in cols if k.head == c.add[0])
        self.inputs = [c for c in cols if not c.calc]
        for i, r in enumerate(rows, 1):
            if len(r) != len(self.inputs):
                self.stop(f"row {i} ({r[0]}) has {len(r)} cells and needs {len(self.inputs)}: {', '.join(c.head for c in self.inputs)}")
        self.values, self.fmts, self.sums = self.compute()
        self.widths()

    def stop(self, why):
        sys.exit(f"Table '{self.title or '(no title)'}': {why}")

    def one(self, c, d, before=None):
        """The value of a worked-out column on one row."""
        g = lambda h: d.get(h) if is_num(d.get(h)) else None
        if c.add:
            v = [g(h) for h in c.add]
            return sum(x or 0 for x in v)
        if c.prev:
            a, b = g(c.prev), (before or {}).get(c.prev)
            return a / b if a is not None and is_num(b) and b else ""
        if c.share:
            a, b = g(c.share), self._sums.get(c.share)
            return a / b if a is not None and b else ""
        t, b, *k = c.ratio
        a, b = g(t), g(b)
        return "" if a is None or b is None else a * (k[0] if k else 1) / b if b else DASH

    def compute(self):
        rows, fmts, self._sums = [], [], {}
        for r in self.rows:
            d, f = {}, {}
            for c, v in zip(self.inputs, r):
                if isinstance(v, dict):
                    v, f[c.head] = v.get("v"), v.get("f", c.fmt)
                d[c.head] = v
            rows.append(d)
            fmts.append(f)
        for c in self.inputs:
            if c.fmt != "text":
                self._sums[c.head] = sum(d[c.head] for d in rows if is_num(d[c.head]))
        order = [c for c in self.cols if c.add] + [c for c in self.cols if c.calc and not c.add]
        for c in order:
            if c.add:
                self._sums[c.head] = sum(self._sums.get(h, 0) for h in c.add)
            for i, d in enumerate(rows):
                d[c.head] = self.one(c, d, rows[i - 1] if i else None)
        sums = {}
        if self.total:
            sums = {c.head: self._sums[c.head] for c in self.cols if c.head in self._sums and c.total == "sum"}
            for c in self.cols:
                if c.calc and not c.add and not c.prev and c.total != "none":
                    sums[c.head] = self.one(c, {**sums, **{h: self._sums.get(h) for h in c.parts()}})
        return rows, fmts, sums

    def widths(self):
        """A width in characters for every column that has none. Long text gets the room that is left on the page."""
        long = []
        for j, c in enumerate(self.cols):
            if c.w:
                if c.fmt == "text":  # a text that is almost on one line gets the little room it lacks
                    need = max((K.width(p, c.bold) for d in self.values for p in str(d.get(c.head) or "").split("\n")), default=0) * 1.04 / 7 + (1.8 if j else .5)
                    c.w = need if c.w < need <= c.w * 1.25 else c.w
                continue
            word = max((len(w) for w in c.head.split()), default=4)
            if c.fmt != "text":
                c.w = max(10.5, word + 3, min(15, len(c.head) / 2 + 3))
                continue
            n = max([len(p) for d in self.values for p in str(d.get(c.head) or "").split("\n")] + [min(len(c.head), 16)])
            c.w = max(11, word + 3, n + 3 if n <= 28 else min(62, 28 + (n - 28) ** 0.6 * 1.6))
            if n > 40:
                long.append(c)
        room = K.PAGE - sum(c.w for c in self.cols)
        if long and room > 0:
            share = room / sum(c.w for c in long)
            for c in long:
                c.w += c.w * share


def step(biggest):
    """A round distance between grid lines, for about four of them."""
    raw = biggest / 4
    p = 10 ** math.floor(math.log10(raw))
    return next(k * p for k in (1, 2, 2.5, 5, 10) if k * p >= raw * .999)


def side(v, k):
    """Where the number of point k stands, so that the line does not run through it."""
    big = max(v) or 1
    a, b = ((v[j] - v[k]) / big if 0 <= j < len(v) else 0 for j in (k - 1, k + 1))
    if a > .04 and b < -.04:
        return "r"
    if a < -.04 and b > .04:
        return "l"
    return "b" if max(a, b) > .04 and v[k] > .15 * big else "t"


def chart(kind, title, cat, series, fmt="num", rows=None, skip=0, labels=True, h=235, wide=False, marks=None):
    """marks: for a line, the points (counted from 0) that carry a number. Left out, the chart picks them."""
    if kind not in KINDS:
        sys.exit(f"Chart '{title}': unknown kind '{kind}'. Use {', '.join(KINDS)}.")
    return dict(kind=kind, title=title, cat=cat, series=series if isinstance(series, list) else [series], fmt=fmt, rows=rows, skip=skip, labels=labels, h=h, wide=wide, marks=marks)


class Tab:
    def __init__(self, name, title, question, period, source, insight, tables, pictures=None):
        self.name, self.title, self.question, self.period, self.source, self.insight, self.tables, self.pictures = name, title, question, period, source, insight, tables, pictures


class Book:
    def __init__(self, client, logo, numbers, colours=None):
        self.wb, self.client, self.logo, self.n, self.results, self.left = Workbook(), client, logo, numbers, {}, []
        self.colours = {"Google Ads": K.MAIN, "Google": K.MAIN, "Meta Ads": K.SECOND, "Meta": K.SECOND, **(colours or {})}
        self.wb.remove(self.wb.active)

    def add(self, t):
        if len(t.name) > 31 or any(x in t.name for x in "[]:*?/\\"):
            sys.exit(f"Tab name '{t.name}' can't be used. Up to 31 characters, without [ ] : * ? / \\")
        ws = self.wb.create_sheet(t.name)
        self.ws, self.tab = ws, t
        first = [c.w for c in t.tables[0].cols]
        spare = max(0, math.ceil((K.PAGE - sum(first)) / 11))
        base, own = t.tables[0], True
        if max(len(x.cols) for x in t.tables) > len(first) + spare:  # a later table is wider, so it sets the columns
            base, own = max(t.tables, key=lambda x: len(x.cols)), False
        grid = {A + i: c.w for i, c in enumerate(base.cols)}
        meta = "   |   ".join(x for x in (f"Client: {self.client}", f"Period: {t.period}", f"Source: {t.source}" if t.source else "") if x)
        r, self.last = K.top(ws, t.title, t.question, meta, t.insight, grid, self.logo)
        self.px = {c: K.pixels(ws, c) for c in range(A, self.last + 1)}
        self.page = sum(self.px.values())
        r += 1
        blocks = []
        for n, tb in enumerate(t.tables):
            top, r = r, self.table(r, tb, tb is base and (own or n == 0)) + 1
            blocks.append((top, r - 1, tb.page_break))
        if t.pictures:
            top, r = r, self.strip(r, t.pictures["title"], t.pictures["items"], t.pictures.get("height", 300)) + 1
            blocks.append((top, r - 1, False))
        self.paper(ws, blocks)
        ws.sheet_view.zoomScale = 100
        return ws

    def paper(self, ws, blocks):
        """How the tab prints on A4: a short one on one page, a long one on several, and no table torn away from its chart."""
        tall = lambda a, b: sum(ws.row_dimensions[k].height or 15 for k in range(a, b + 1))
        wide = (self.page + K.pixels(ws, 1)) * .75
        scale = min(1, (11.69 - .8) * 72 / wide * .95)
        blocks = [(1, *blocks[0][1:]), *blocks[1:]]  # the first table stays with the heading
        room, whole, longest = (8.27 - 1) * 72 / scale, tall(1, blocks[-1][1]), max(tall(a, b) for a, b, _ in blocks)
        if room < longest <= room * 1.4:  # a table a little longer than a page gets smaller print
            scale, room = scale * room / longest * .99, longest * 1.01
        ws.print_area = f"A1:{L(self.last)}{blocks[-1][1]}"
        ws.page_margins.left = ws.page_margins.right = .4
        if whole <= room * 1.35 and not any(b[2] for b in blocks):
            ws.page_setup.fitToHeight = 1
            return
        ws.sheet_properties.pageSetUpPr.fitToPage, ws.page_setup.scale = False, max(10, int(scale * 100))  # Excel ignores breaks when it fits pages itself
        start = 1
        for top, end, forced in blocks:
            if top > start and (forced or tall(start, end) > room) and (forced or tall(start, top - 1) > room * .3):
                ws.row_breaks.append(Break(id=top - 1))
                start = top
            while tall(start, end) > room:  # a table longer than a page runs on
                k = start
                while tall(start, k) <= room:
                    k += 1
                start = k

    # ---------- a table ----------

    def spans(self, cols, own):
        """Which sheet columns each table column covers. A second table on a tab joins columns to get the room it needs."""
        room = lambda a, b: sum(self.px[k] for k in range(a, b)) - 7
        if own:
            return [(A + i, A + i, room(A + i, A + i + 1)) for i in range(len(cols))]
        g = [self.px[c] for c in range(A, self.last + 1)]
        n, m, inf = len(g), len(cols), float("inf")
        want = [c.w * 7 + 5 for c in cols]
        k = min(1, sum(g) / sum(want))
        want = [w * k for w in want]
        best, back = [[inf] * (n + 1) for _ in range(m + 1)], [[0] * (n + 1) for _ in range(m + 1)]
        best[0][0] = 0
        for i in range(m):
            for s in range(n):
                if best[i][s] == inf:
                    continue
                got = 0
                for e in range(s + 1, n - (m - i - 1) + 1):
                    got += g[e - 1]
                    d = got - want[i]
                    cost = best[i][s] + d * d * (6 if d < 0 else 1)
                    if cost < best[i + 1][e]:
                        best[i + 1][e], back[i + 1][e] = cost, s
        e = min(range(m, n + 1), key=lambda q: best[m][q])
        out = []
        for i in range(m, 0, -1):
            s = back[i][e]
            out.append((A + s, A + e - 1, room(A + s, A + e)))
            e = s
        return out[::-1]

    def cell(self, r, span, v, fnt, fmt, h, fill=None, border=None, wrap=False, indent=0):
        a, b, _ = span
        for k in range(a, b + 1):
            K.put(self.ws, r, k, None, fnt, fmt, h, fill, wrap, border)
        x = K.put(self.ws, r, a, v, fnt, fmt, h, fill, wrap, border)
        if isinstance(v, str) and not v.startswith("=SUM(") and not v.startswith("=IF(") and v.startswith("="):
            x.data_type = "s"  # a name that starts with = is text
        if indent:
            x.alignment = Alignment(horizontal=h, vertical="center", wrap_text=wrap, indent=indent)
        if b > a:
            self.ws.merge_cells(start_row=r, start_column=a, end_row=r, end_column=b)
        return x

    def formula(self, c, at, r, top, tot):
        """The live formula of a worked-out column on sheet row r."""
        if c.add:
            k = [at[h] for h in c.add]
            run = all(len(x) == 1 for x in k) and all(ord(b) - ord(a) == 1 for a, b in zip(k, k[1:]))
            return f"=SUM({k[0]}{r}:{k[-1]}{r})" if run else f"=SUM({','.join(x + str(r) for x in k)})"
        if c.prev:
            k = at[c.prev]
            return None if r == top or r == tot else f'=IF(COUNT({k}{r - 1},{k}{r})<2,"",IFERROR({k}{r}/{k}{r - 1},""))'
        if c.share:
            k = at[c.share]
            return f'=IF(COUNT({k}{r})=0,"",IFERROR({k}{r}/{k}${tot},""))'
        t, b, *x = c.ratio
        return f'=IF(COUNT({at[t]}{r},{at[b]}{r})<2,"",IFERROR({at[t]}{r}{f"*{x[0]}" if x else ""}/{at[b]}{r},"{DASH}"))'

    def table(self, r, tb, own):
        ws, cols = self.ws, tb.cols
        if any(c.share for c in cols) and not tb.total:
            tb.stop('a share column needs a total row, so add "total": "Total"')
        if tb.title:
            K.line(ws, r, tb.title, K.font(11, True, color=K.INK), 20, self.last)
            r += 1
        sp = self.spans(cols, own)
        at = {c.head: L(s[0]) for c, s in zip(cols, sp)}
        for c, s in zip(cols, sp):
            self.cell(r, s, "\n".join(K.fold(c.head, s[2], True)), K.font(bold=True, color=K.INK), "General", "center", K.HEAD, None, True)
        ws.row_dimensions[r].height = 8 + 13 * max(K.lines(c.head, s[2], True) for c, s in zip(cols, sp))
        start, end = r + 1, r + len(tb.rows)
        tot = end + 1 if tb.total else None
        big = {c.head: max([abs(d[c.head]) for d in tb.values if is_num(d.get(c.head))] + [abs(tb.sums.get(c.head) or 0) if is_num(tb.sums.get(c.head)) else 0, 0]) for c in cols}

        def draw(rr, d, f, last=False):
            tall = 1
            for j, (c, s) in enumerate(zip(cols, sp)):
                kind, v = f.get(c.head, c.fmt), d.get(c.head)
                calc = self.formula(c, at, rr, start, tot) if c.calc and not (last and (c.total == "none" or c.prev)) else None
                isnum = kind != "text"
                word = isnum and isinstance(v, str) and v not in ("", DASH) and not calc  # "Not counted" in a number column
                if last and not c.calc and isnum and c.total == "sum":
                    calc = f"=SUM({at[c.head]}{start}:{at[c.head]}{end})"
                bold = last or c.bold
                fnt = K.font(9 if word else 10, bold=bold, color=K.INK if last else K.MUTED if word else K.TEXT)
                x = self.cell(rr, s, calc or v, fnt, self.n.excel(kind, big[c.head]), c.align or ("right" if isnum else "left"), K.TOTAL if last else None, ABOVE if last else UNDER, not isnum or word, 1 if j and not isnum else 0)
                if calc:
                    self.results[(self.tab.name, x.coordinate)] = "" if v is None else v
                if v and (not isnum or word):
                    tall = max(tall, K.lines(v, s[2] - (9 if j and not isnum else 0), bold))
            return tall

        for i, d in enumerate(tb.values):
            ws.row_dimensions[start + i].height = 4 + 13 * draw(start + i, d, tb.fmts[i])
        for i, p in enumerate(tb.pics or []):
            if p:
                ws.row_dimensions[start + i].height = max(ws.row_dimensions[start + i].height, tb.pic_h)
                im = K.picture(p, sp[0][2] - 12, tb.pic_h * 4 / 3 - 8)
                K.place(ws, im, start + i - 1, 8, im.width, im.height)
                im.anchor._from.rowOff = pixels_to_EMU(4)
                ws.add_image(im)
        if tot:
            draw(tot, {cols[1 if tb.pics else 0].head: tb.total, **tb.sums}, {}, True)
            ws.row_dimensions[tot].height = 18
        r = (tot or end) + 1
        if tb.note:
            K.line(ws, r, tb.note, K.font(9, color=K.MUTED), 4 + 12 * K.lines(tb.note, self.page - 10, size=9), self.last)
            r += 1
        return self.charts(r, tb, sp, start, end) + 1 if tb.charts else r

    # ---------- charts ----------

    def label(self, idx, side, fmt):
        q = DataLabel(idx=idx, dLblPos=side, showVal=True, showSerName=False, showCatName=False, showLegendKey=False, showPercent=False)
        q.numFmt, q.txPr = fmt, K.small(900, color=K.TEXT)
        return q

    def charts(self, r, tb, sp, start, end):
        ws, half = self.ws, min(620, (self.page - 24) // 2 - 4)
        col, most = {c.head: s[0] for c, s in zip(tb.cols, sp)}, 0
        fill = lambda c: GraphicalProperties(solidFill=c, ln=LineProperties(solidFill="FFFFFF", w=6350))
        drawn = 0
        for s in tb.charts[:2]:
            gone = [h for h in [s["cat"], *s["series"]] if h not in col]
            if gone:
                tb.stop(f"chart '{s['title']}' uses '{gone[0]}', which is not a column here. Columns: {', '.join(col)}")
            is_line, w = s["kind"] == "line", min(self.page, 1000) if s["wide"] else half
            first = start + s["skip"]
            last = min(end, first + s["rows"] - 1) if s["rows"] else end
            part = tb.values[first - start:last - start + 1]
            names = [str(d.get(s["cat"])) for d in part]
            seen = [d.get(m) for d in part for m in s["series"] if is_num(d.get(m))]
            fmt = self.n.excel(s["fmt"], max(seen, default=0))
            if sum(any(d.get(m) for m in s["series"]) for d in part) < 2:  # one bar compares nothing
                self.left.append(f"{self.tab.name}: the chart '{s['title']}' is left out, because it would show fewer than two values")
                continue
            i, drawn = drawn, drawn + 1
            if s["kind"] in ("hbar", "hstack"):
                s["h"] = max(s["h"], 74 + (34 if s["kind"] == "hstack" else 25) * len(part) + (24 if len(s["series"]) > 1 else 0))
            if s["kind"] == "bar" and s["labels"] and seen and max(K.width(self.n.say(v, s["fmt"]), False, 9) for v in seen) > (w - 46) / len(part) / len(s["series"]):
                s["labels"] = False  # the numbers would run into each other, so the scale at the side shows them
            if is_line and s["marks"] is None:  # a number on every point can't be read, so a long line shows its first, highest, lowest and last
                if len(s["series"]) > 1:
                    s["marks"], s["h"] = [len(part) - 1], max(s["h"], 280)
                else:
                    v = [d.get(s["series"][0]) if is_num(d.get(s["series"][0])) else 0 for d in part]
                    s["marks"] = list(range(len(v))) if len(v) <= 8 else sorted({0, v.index(max(v)), v.index(min(v)), len(v) - 1})
            ch = LineChart() if is_line else BarChart()
            if not is_line:
                ch.type = "bar" if s["kind"] in ("hbar", "hstack") else "col"
                ch.gapWidth = 150 if len(part) <= 3 else 90 if len(part) <= 5 and ch.type == "col" else 60
                if "stack" in s["kind"]:
                    ch.grouping, ch.overlap = "stacked", 100
                elif len(s["series"]) > 1:
                    ch.overlap = -5
            for j, m in enumerate(s["series"]):
                x, color = Series(Reference(ws, min_col=col[m], min_row=first, max_row=last), title=m), self.colours.get(m, K.SERIES[j % 5])
                ch.series.append(x)
                if is_line:
                    x.graphicalProperties, x.smooth = GraphicalProperties(ln=LineProperties(solidFill=color, w=25400)), False
                    x.marker.symbol, x.marker.size = "circle", 6
                    x.marker.graphicalProperties = GraphicalProperties(solidFill=color, ln=LineProperties(solidFill="FFFFFF", w=9525))
                else:
                    x.graphicalProperties, x.invertIfNegative = fill(color), False
                    for k, name in enumerate(names if len(s["series"]) == 1 else []):  # a platform keeps its colour in every chart
                        if name in self.colours:
                            p = DataPoint(idx=k, invertIfNegative=False)
                            p.graphicalProperties = fill(self.colours[name])
                            x.dPt.append(p)
                if s["labels"]:
                    x.dLbls = DataLabelList()
                    x.dLbls.showVal = not is_line
                    x.dLbls.showSerName = x.dLbls.showCatName = x.dLbls.showLegendKey = x.dLbls.showPercent = False
                    x.dLbls.numFmt, x.dLbls.txPr = fmt, K.small(900, color=K.TEXT)
                    x.dLbls.position = "t" if is_line else None if "stack" in s["kind"] else "outEnd"
                    if is_line:
                        v = [d.get(m) if is_num(d.get(m)) else 0 for d in part]
                        x.dLbls.dLbl.extend(self.label(k, "r" if k == len(v) - 1 and len(s["series"]) > 1 else side(v, k), fmt) for k in s["marks"] if k < len(v))
            ch.set_categories(Reference(ws, min_col=col[s["cat"]], min_row=first, max_row=last))
            ch.title = s["title"]
            cp = CharacterProperties(sz=1000, b=True, solidFill=K.INK, latin=DFont(typeface="Arial"))
            ch.title.tx.rich.p[0].pPr = ParagraphProperties(defRPr=cp)
            for run in ch.title.tx.rich.p[0].r:
                run.rPr = cp
            ch.title.overlay = False
            if len(s["series"]) > 1:
                ch.legend.position, ch.legend.txPr, ch.legend.overlay = "b", K.small(), False
            else:
                ch.legend = None
            ch.y_axis.number_format, ch.y_axis.scaling.min = fmt, 0
            if "stack" in s["kind"] and seen:
                seen = [sum(d.get(m) for m in s["series"] if is_num(d.get(m))) for d in part]
            if max(seen, default=0) > 0:
                ch.y_axis.majorUnit = step(max(seen))
            if len(part) <= 14:
                ch.x_axis.tickLblSkip = 1  # every row keeps its name
            if s["labels"] and s["kind"] in ("bar", "hbar") and max(seen, default=0) > 0:  # room for the number at the end of the longest bar
                ch.y_axis.scaling.max = float(f"{max(seen) * (1.18 if s['kind'] == 'hbar' else 1.12):.3g}")
            for ax in (ch.x_axis, ch.y_axis):
                ax.delete, ax.txPr, ax.graphicalProperties = False, K.small(), GraphicalProperties(ln=LineProperties(noFill=True))
            ch.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill="C8C8D0", w=9525))
            if s["kind"] in ("hbar", "hstack"):
                ch.x_axis.scaling.orientation = "maxMin"
                ch.y_axis.crosses = "max"  # the scale stays below the bars
            if s["labels"] and not is_line:
                ch.y_axis.delete, ch.y_axis.majorGridlines = True, None
            else:
                ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=K.HAIR, w=6000))
            ch.graphical_properties = GraphicalProperties(solidFill="FFFFFF", ln=LineProperties(solidFill=K.LINE, w=6000))
            ch.roundedCorners = False
            K.place(ws, ch, r, i * (half + 24), w, s["h"])
            ws.add_chart(ch)
            most = max(most, s["h"])
        return r + math.ceil((most + 24) / 20) if most else r

    def strip(self, r, title, items, h):
        """Pictures side by side, with one line under them that names each."""
        ws = self.ws
        K.line(ws, r, title, K.font(11, True, color=K.INK), 20, self.last)
        r += 1
        room, left = self.page // len(items), 0
        ims = [K.picture(p, room - 24, h) for p, _ in items]
        for im in ims:
            K.place(ws, im, r - 1, left, im.width, im.height)
            im.anchor._from.rowOff = pixels_to_EMU(4)
            ws.add_image(im)
            left += im.width + 28
        r += math.ceil((max(im.height for im in ims) + 14) / 20)
        caps = [c for _, c in items]
        K.line(ws, r, caps[0] if len(caps) == 1 else "From left: " + ", ".join(caps[:-1]) + " and " + caps[-1] + ".", K.font(9, color=K.MUTED), 16, self.last)
        return r + 1

    def save(self, path):
        K.save(self.wb, str(path), self.results)
