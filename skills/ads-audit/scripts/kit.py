"""The look of every file: the agency's brand, number formats, text widths, and the top of each spreadsheet tab.

To use another agency's brand, change assets/brand.json. Nothing about a client belongs in this folder.
"""
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl.chart.text import RichText
from openpyxl.drawing.image import Image
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.text import CharacterProperties, Font as DFont, Paragraph, ParagraphProperties
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.utils.units import pixels_to_EMU

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def read_brand():
    f = ASSETS / "brand.json"
    try:
        b = json.loads(f.read_text(encoding="utf-8-sig"))
        c = b["colours"]
    except Exception as e:
        sys.exit(f"assets/brand.json can't be read ({type(e).__name__}: {e}).")
    bad = [f"{k}: {v}" for k, v in c.items() if not re.fullmatch(r"[0-9A-Fa-f]{6}", v)]
    if bad:
        sys.exit(f"assets/brand.json: not a six-digit colour code: {', '.join(bad)}")
    return b.get("name", ""), (ASSETS / b["logo"]) if b.get("logo") else None, c


AGENCY, AGENCY_LOGO, _C = read_brand()
MAIN, SECOND, INK = _C["main"], _C["second"], _C["headings"]
SOFT, TOTAL_TINT, EDGE, HIGHLIGHT = _C["table_header"], _C["total_row"], _C["borders"], _C.get("highlight", "B8306F")
TEXT, MUTED, HAIR, GREY, LINE = "1C2024", "60646C", "E8E8EC", "C9CCD6", "D9D9E0"
SERIES = [MAIN, SECOND, EDGE, GREY, INK]
HEAD, TOTAL = PatternFill("solid", fgColor=SOFT), PatternFill("solid", fgColor=TOTAL_TINT)
A = 2       # tables start in column B
PAGE = 150  # smallest width of a tab in characters, so two charts fit side by side


def on(fill):
    """White or dark text, whichever can be read on this colour."""
    r, g, b = (int(fill.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return "FFFFFF" if (r * 299 + g * 587 + b * 114) / 1000 < 140 else INK


# ---------- numbers ----------

SYMBOL = {"INR": "₹", "USD": "$", "GBP": "£", "EUR": "€", "AUD": "A$", "CAD": "C$", "NZD": "NZ$", "SGD": "S$", "JPY": "¥"}


class Numbers:
    """Number formats for one currency. Rupees use lakh and crore grouping, everything else uses thousands."""
    def __init__(self, code="INR"):
        self.code, self.symbol, self.lakh = code, SYMBOL.get(code, code + " "), code == "INR"

    def excel(self, kind, biggest=0):
        s = f'"{self.symbol}"'
        fixed = {"text": "General", "pct": "0%", "pct1": "0.0%", "dec": "0.0", "dec2": "0.00", "chg": "+0%;-0%;0%", "money2": s + "#,##0.00", "date": "d mmm yyyy"}
        if kind in fixed:
            return fixed[kind]
        if kind not in ("num", "money"):
            sys.exit(f"Unknown number format '{kind}'. Use text, num, money, money2, pct, pct1, dec, dec2, chg or date.")
        p = s if kind == "money" else ""
        if not self.lakh:
            return f'{p}#,##0;-{p}#,##0;"–"' if p else "#,##0"
        if biggest >= 1e7:  # a format may hold two conditions only, so the dash for zero gives way to crores
            return f"[>=10000000]{p}##\\,##\\,##\\,##0;[>=100000]{p}##\\,##\\,##0;{p}#,##0"
        return f"[>=100000]{p}##\\,##\\,##0;" + (f'[=0]"–";{p}#,##0' if p else "#,##0")

    def group(self, v):
        s = f"{abs(round(v)):d}"
        if self.lakh and len(s) > 3:
            head, tail = s[:-3], s[-3:]
            s = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1]) + "," + tail
        elif len(s) > 3:
            s = f"{int(s):,}"
        return ("-" if round(v) < 0 else "") + s

    def say(self, v, kind="num"):
        """The same number as text, for pictures and for the notes on screen."""
        if v is None or v == "":
            return "n.a."
        if not isinstance(v, (int, float)):
            return str(v)
        if kind in ("pct", "pct1", "chg"):
            return f"{v * 100:{'+' if kind == 'chg' else ''}.{1 if kind == 'pct1' else 0}f}%"
        if kind in ("dec", "dec2"):
            return f"{v:.{1 if kind == 'dec' else 2}f}"
        if kind == "money2":
            return f"{self.symbol}{v:,.2f}" if abs(v) < 1000 else self.symbol + self.group(v)
        return (self.symbol if kind == "money" else "") + self.group(v)


# ---------- how much room a text needs ----------

@lru_cache(None)
def _face(bold, size):
    from PIL import ImageFont
    b = "Bold" if bold else "Regular"
    for name in ("arialbd.ttf" if bold else "arial.ttf", f"/System/Library/Fonts/Supplemental/Arial{' Bold' if bold else ''}.ttf", f"/Library/Fonts/Arial{' Bold' if bold else ''}.ttf",
                 f"LiberationSans-{b}.ttf", f"/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, round(size * 96 / 72 * 8))
        except OSError:
            continue
    return None


def width(text, bold=False, size=10):
    """Pixels a text takes in Arial at a size in points."""
    f = _face(bool(bold), size)
    return f.getlength(str(text)) / 8 if f else len(str(text)) * size * (0.78 if bold else 0.72)


def fold(text, px, bold=False, size=10):
    """The lines a text breaks into inside a space that is px wide."""
    out = []
    for part in str(text).split("\n"):
        row = ""
        for w in part.split(" "):
            while width(w, bold, size) * 1.035 > px and len(w) > 12:  # a long link breaks at the edge of the cell
                if row:
                    out.append(row)
                    row = ""
                k = len(w)
                while k > 1 and width(w[:k], bold, size) * 1.06 > px:
                    k -= 1
                q = max(w[:k].rfind("?"), w[:k].rfind("&")) + 1
                k = q if q > 10 else k
                out.append(w[:k])
                w = w[k:]
            n = (row + " " + w).strip()
            if row and width(n, bold, size) * 1.035 > px:
                out.append(row)
                row = w
            else:
                row = n
        out.append(row)
    return out


def lines(text, px, bold=False, size=10):
    return len(fold(text, px, bold, size))


# ---------- cells ----------

def font(size=10, bold=False, italic=False, color=TEXT):
    return Font(name="Arial", size=size, bold=bold, italic=italic, color=color)


def put(ws, r, c, v, fnt=None, fmt="General", h="right", fill=None, wrap=False, border=None, v_align="center"):
    x = ws.cell(r, c, v)
    x.font, x.number_format, x.alignment = fnt or font(), fmt, Alignment(horizontal=h, vertical=v_align, wrap_text=wrap)
    if fill:
        x.fill = fill
    if border:
        x.border = border
    return x


def line(ws, r, text, fnt, height, last):
    ws.merge_cells(start_row=r, start_column=A, end_row=r, end_column=last)
    put(ws, r, A, text, fnt, h="left", wrap=True)
    ws.row_dimensions[r].height = height


def box(ws, r, c1, c2, side):
    for c in range(c1, c2 + 1):
        ws.cell(r, c).border = Border(top=side, bottom=side, left=side if c == c1 else None, right=side if c == c2 else None)


def pixels(ws, c):
    return int(ws.column_dimensions[L(c)].width * 7 + 5)


def small(size=900, bold=False, color=MUTED):
    cp = CharacterProperties(sz=size, b=bold, solidFill=color, latin=DFont(typeface="Arial"))
    return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=cp), endParaRPr=cp)])


# ---------- pictures ----------

def logo_png(path, max_w, max_h):
    """Any PNG, JPG or WebP as a sharp PNG that fits the space. Returns (bytes, width, height)."""
    from PIL import Image as Pic
    if not Path(path).exists():
        sys.exit(f"Picture not found: {path}")
    try:
        im = Pic.open(path).convert("RGBA")
    except Exception:
        sys.exit(f"{Path(path).name} is not a picture Excel and Word can use. Ask for a PNG or JPG.")
    im = im.crop(im.getchannel("A").getbbox())  # drop empty margins, so a logo lines up with the page edge
    k = min(max_w / im.width, max_h / im.height)
    w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
    if im.width > 3 * w:
        im = im.resize((3 * w, 3 * h), Pic.LANCZOS)
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    return out.getvalue(), w, h


def picture(path, max_w, max_h):
    data, w, h = logo_png(path, max_w, max_h)
    im = Image(io.BytesIO(data))
    im.width, im.height = w, h
    return im


def place(ws, thing, row, left, w, h):
    """Put a picture or chart `left` pixels in from the first column."""
    c = A
    while left >= pixels(ws, c):
        left -= pixels(ws, c)
        c += 1
    thing.anchor = OneCellAnchor(_from=AnchorMarker(col=c - 1, colOff=pixels_to_EMU(int(left)), row=row), ext=XDRPositiveSize2D(pixels_to_EMU(w), pixels_to_EMU(h)))


# ---------- the top of a tab ----------

def top(ws, title, question, meta, insight, widths, client_logo=None, heading="Insights"):
    """Logos, one brand line, title, the question the tab answers, then the insight box. Returns (next row, last column).

    client_logo: a picture, None for a dashed placeholder, or "none" to leave the space empty."""
    last, total = A, 0
    while last <= max(widths) or total < PAGE:  # reach the end of the widest table, or a full page
        total += widths.get(last, 11)
        last += 1
    last -= 1
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2.9
    for c in range(A, last + 1):
        ws.column_dimensions[L(c)].width = widths.get(c, 11)
    page = sum(pixels(ws, c) for c in range(A, last + 1))
    ws.row_dimensions[1].height, ws.row_dimensions[2].height, ws.row_dimensions[3].height = 6, 42 if AGENCY_LOGO or client_logo != "none" else 6, 6
    if AGENCY_LOGO:
        ws.add_image(picture(AGENCY_LOGO, 150, 50), "B2")
    if client_logo is None:
        a = last
        while sum(widths.get(c, 11) for c in range(a, last + 1)) < 20:
            a -= 1
        if a < last:
            ws.merge_cells(start_row=2, start_column=a, end_row=2, end_column=last)
        put(ws, 2, a, "Client logo", font(9, color=MUTED), h="center")
        box(ws, 2, a, last, Side(style="dashed", color=SECOND))
    elif client_logo != "none":
        im = picture(client_logo, 140, 50)
        place(ws, im, 1, page - im.width if AGENCY_LOGO else 0, im.width, im.height)
        ws.add_image(im)
    for c in range(A, last + 1):
        ws.cell(3, c).border = Border(bottom=Side(style="medium", color=MAIN))
    ws.row_dimensions[4].height = 8
    line(ws, 5, title, font(15, True, color=INK), 26, last)
    line(ws, 6, question, font(10, italic=True, color=MUTED), 15, last)
    line(ws, 7, meta, font(9, color=MUTED), 3 + 12 * lines(meta, page - 10, size=9), last)
    ws.row_dimensions[8].height = 6
    r = 9
    if insight is not None:
        line(ws, 9, heading, font(11, True, color=INK), 18, last)
        ws.merge_cells(start_row=10, start_column=A, end_row=10, end_column=last)
        put(ws, 10, A, insight, font(10), h="left", wrap=True)
        ws.cell(10, A).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        box(ws, 10, A, last, Side(style="thin", color=EDGE))
        ws.row_dimensions[10].height = 13 + 13 * lines(insight, page - 24)
        r = 11
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.page_setup.paperSize = "landscape", 1, 0, 9
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    return r, last


def save(wb, path, results=None):
    """results: {(tab, cell): value}. Saves each formula's result next to it, so phone and email previews show numbers
    instead of blanks, and keeps one copy of each logo instead of one per tab."""
    results = results or {}
    wb.properties.creator = wb.properties.lastModifiedBy = AGENCY
    wb.save(path)
    tmp = Path(str(path) + ".tmp")

    def fill(tab, m):
        v = results.get((tab, m.group(2)))
        if v is None:
            return m.group(0)
        kind = ' t="str"' if isinstance(v, str) else ""
        return f'<c r="{m.group(2)}"{m.group(3)}{kind}>{m.group(4)}<v>{escape(v) if kind else repr(v)}</v>'

    with zipfile.ZipFile(path) as a, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as b:
        first, same = {}, {}
        for item in a.namelist():
            if item.startswith("xl/media/"):
                same[Path(item).name] = first.setdefault(hashlib.md5(a.read(item)).hexdigest(), Path(item).name)
        for item in a.namelist():
            body, name = a.read(item), Path(item).name
            if item.startswith("xl/media/") and same[name] != name:
                continue
            m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", item)
            if m and results:
                tab = wb.sheetnames[int(m.group(1)) - 1]
                body = re.sub(r'(<c r="([A-Z]+\d+)"([^>]*)>)(<f>[^<]*</f>)<v\s*/?>(?:</v>)?', lambda k: fill(tab, k), body.decode("utf8")).encode("utf8")
            elif item.startswith("xl/drawings/_rels/"):
                body = re.sub(r"media/([\w.]+)", lambda k: "media/" + same.get(k.group(1), k.group(1)), body.decode("utf8")).encode("utf8")
            b.writestr(item, body)
    shutil.move(tmp, path)


def stamp():
    """Now, the way Office writes it."""
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        sys.exit(f"{what} is missing: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"{Path(path).name} has a typing mistake on line {e.lineno}: {e.msg}. On Windows, use forward slashes in paths.")
