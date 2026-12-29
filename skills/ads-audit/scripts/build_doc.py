"""Builds the plan of action (Word) from WORK/plan.json, and draws its pictures.

    python build_doc.py WORK               the file for the client, with new pictures
    python build_doc.py WORK --keep        the same, with the pictures drawn last time

The blocks of plan.json are explained in references/plan.md: p, note, h1, h2, bullets, table, fig, page_break.
Inside a text, **two stars** make bold and [words](https://...) make a link.
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import figures as F
import kit as K
import tables as T

W = 9866  # the width between the margins of an A4 page, in twentieths of a point
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
KINDS = ("p", "note", "h1", "h2", "bullets", "table", "fig", "page_break")


def run(text, b=False, size=None, color=None, link=False):
    pr = ("<w:b/>" if b else "") + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>' if size else "") + ('<w:u w:val="single"/>' if link else "")
    return f'<w:r>{f"<w:rPr>{pr}</w:rPr>" if pr else ""}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(inner, style=None, align=None, num=False, before=None, after=None, keep=False):
    pr = (f'<w:pStyle w:val="{style}"/>' if style else "") + ("<w:keepNext/>" if keep else "") + ('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' if num else "")
    if before is not None or after is not None:
        pr += "<w:spacing" + (f' w:before="{before}"' if before is not None else "") + (f' w:after="{after}"' if after is not None else "") + "/>"
    pr += f'<w:jc w:val="{align}"/>' if align else ""
    return f"<w:p>{f'<w:pPr>{pr}</w:pPr>' if pr else ''}{inner}</w:p>"


def cell(paras, width, fill=None, bottom=None, valign="center", pad=65):
    edge = f'<w:tcBorders><w:bottom w:val="single" w:sz="{bottom[0]}" w:space="0" w:color="{bottom[1]}"/></w:tcBorders>' if bottom else ""
    return (f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{edge}' + (f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else "")
            + f'<w:tcMar><w:top w:w="{pad}" w:type="dxa"/><w:bottom w:w="{pad}" w:type="dxa"/></w:tcMar><w:vAlign w:val="{valign}"/></w:tcPr>{paras}</w:tc>')


def grid_of(rows, grid, side=90, header=False):
    out = f'<w:tbl><w:tblPr><w:tblW w:w="{sum(grid)}" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="{side}" w:type="dxa"/><w:right w:w="{side}" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{g}"/>' for g in grid) + "</w:tblGrid>"
    return out + "".join(f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if header and i == 0 else ""}</w:trPr>{r}</w:tr>' for i, r in enumerate(rows)) + "</w:tbl>"


def gap(size, after):
    """Word needs a paragraph after a table. This one is nearly invisible."""
    return f'<w:p><w:pPr><w:spacing w:before="0" w:after="{after}" w:line="240" w:lineRule="auto"/><w:rPr><w:sz w:val="{size}"/></w:rPr></w:pPr></w:p>'


def scale(widths, total=W):
    g = [int(w * total / sum(widths)) for w in widths]
    g[-1] += total - sum(g)
    return g


def picture(n, rel, w, h, alt):
    cx, cy, a, p = w * 9525, h * 9525, "http://schemas.openxmlformats.org/drawingml/2006/main", "http://schemas.openxmlformats.org/drawingml/2006/picture"
    return (f'<w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="Picture {n}" descr={quoteattr(alt)}/>'
            f'<a:graphic xmlns:a="{a}"><a:graphicData uri="{p}"><pic:pic xmlns:pic="{p}"><pic:nvPicPr><pic:cNvPr id="{n}" name="Picture {n}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rel}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')


class Doc:
    def __init__(self, brand, logo, pictures):
        self.brand, self.logo, self.pics = brand, logo, pictures
        self.media, self.links, self.n, self.out = [], [], 0, []

    def add_picture(self, data, w, h, alt):
        self.media.append(data)
        k = len(self.media)
        return picture(k, f"rIdPic{k}", w, h, alt)

    def rich(self, text, **kw):
        """**bold** and [words](link) inside plain text."""
        out = ""
        for part in re.split(r"(\*\*.+?\*\*|\[[^\]]+\]\(https?://[^)\s]+\))", str(text)):
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                out += run(part[2:-2], **{**kw, "b": True})
            elif m := re.fullmatch(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", part):
                self.links.append(m.group(2))
                out += f'<w:hyperlink r:id="rIdLink{len(self.links)}" w:history="1">{run(m.group(1), **{**kw, "color": K.MAIN, "link": True})}</w:hyperlink>'
            elif part:
                out += run(part, **kw)
        return out

    def letterhead(self):
        """The agency's logo on the left, the client's on the right, then one line in the brand's colour."""
        grid, edge = [W - 2900, 2900], (12, K.MAIN)
        left = right = ""
        if K.AGENCY_LOGO:
            data, w, h = K.logo_png(K.AGENCY_LOGO, 190, 66)
            left = self.add_picture(data, w, h, f"{K.AGENCY} logo")
        if self.logo and self.logo != "none":
            data, w, h = K.logo_png(self.logo, 170, 60)
            right = self.add_picture(data, w, h, f"{self.brand} logo")
        elif self.logo is None:
            right = run("Client logo", size=18, color=K.MUTED)
        return grid_of([cell(para(left, after=0), grid[0], bottom=edge) + cell(para(right, align="right", after=0), grid[1], bottom=edge)], grid, 0) + gap(10, 160)

    def table(self, t):
        head, rows, size, first = t["header"], t["rows"], 18 if t.get("size") == "small" else 19, t.get("first", True)
        bad = [i for i, r in enumerate(rows, 1) if len(r) != len(head)]
        if bad:
            sys.exit(f"The table that starts with '{head[0] or head[1]}' has the wrong number of cells in row {bad[0]}: {len(rows[bad[0] - 1])} for {len(head)} columns.")
        widths = t.get("widths") or [min(40, max(11, max(len(str(r[i])) for r in [head] + rows) ** .8 * 2)) for i in range(len(head))]
        if len(widths) != len(head):
            sys.exit(f"The table that starts with '{head[0] or head[1]}' has {len(widths)} widths for {len(head)} columns.")
        grid, line = scale(widths), (6, K.SECOND)
        inside = lambda v, b, keep, **kw: "".join(para(self.rich(x, b=b, size=size, **kw), after=0, keep=keep) for x in str(v).split("\n"))
        out = ["".join(cell(inside(h, True, True, color=K.INK), g, K.SOFT, line) for h, g in zip(head, grid))]
        whole = len(rows) <= 6  # a short table stays on one page
        for k, r in enumerate(rows):
            last = k == len(rows) - 1
            out.append("".join(cell(inside(v, first and i == 0, whole and not last), g, None, line if last else (4, K.HAIR), "top") for i, (v, g) in enumerate(zip(r, grid))))
        return grid_of(out, grid, 90, True) + gap(8, 90)

    def block(self, b, after=None):
        kinds = [k for k in b if k in KINDS]
        if len(kinds) != 1:
            sys.exit(f"A block of plan.json needs exactly one of {', '.join(KINDS)}: {str(b)[:90]}")
        kind, v = kinds[0], b[kinds[0]]
        lead = after in ("bullets", "table", "fig")  # a line that opens a list or table stays with it
        if kind == "h1":
            self.n += 1
            return para(self.rich(f"{self.n}. {v}"), "Heading1")
        if kind == "h2":
            return para(self.rich(v), "Heading2")
        if kind == "p":
            return para(self.rich(v), keep=lead and len(v) < 220, after=80 if after == "bullets" else None)
        if kind == "note":
            return para(self.rich(v, size=19, color=K.MUTED), after=140)
        if kind == "bullets":
            return "".join(para(self.rich(x), num=True, after=140 if i == len(v) - 1 else 70) for i, x in enumerate(v))
        if kind == "table":
            return self.table(v)
        if kind == "fig":
            f, w, h = self.pics[v["name"]]
            if not str(v.get("alt", "")).strip():
                sys.exit(f"Picture '{v['name']}' has no \"alt\": one or two sentences that say what it shows, for people who can't see it.")
            return para(self.add_picture(Path(f).read_bytes(), w, h, v["alt"]), before=60, after=140, keep=v.get("keep", False))
        return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'

    def body(self, plan):
        blocks = plan["blocks"]
        kind = lambda b: next((k for k in KINDS if k in b), None) if b else None
        self.out = [self.block(b, kind(blocks[i + 1]) if i + 1 < len(blocks) else None) for i, b in enumerate(blocks)]
        return self.letterhead() + para(run(plan["title"]), "Title") + (para(run(plan["subtitle"]), "Subtitle") if plan.get("subtitle") else "") + "".join(self.out)

    def words(self):
        """The text without its marks, for the checks."""
        text = re.sub(r"<[^>]+>", "", re.sub(r"</w:tc>", " | ", re.sub(r"</w:p>", "\n", "".join(self.out))))
        for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&")):
            text = text.replace(a, b)
        return text


def style(sid, name, size, before, after, b=False, i=False, level=None):
    lv = f'<w:outlineLvl w:val="{level}"/>' if level is not None else ""
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="{after}"/>{lv}</w:pPr>'
            f'<w:rPr>{"<w:b/>" if b else ""}{"<w:i/>" if i else ""}<w:color w:val="{K.INK}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr></w:style>')


STYLES = (f'{XML}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Nirmala UI"/><w:color w:val="171717"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault>'
          '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
          + style("Title", "Title", 44, 0, 60, b=True) + style("Subtitle", "Subtitle", 26, 0, 220, i=True) + style("Heading1", "heading 1", 32, 260, 100, b=True, level=0) + style("Heading2", "heading 2", 25, 160, 80, b=True, level=1) + "</w:styles>")
NUMBERING = (f'{XML}<w:numbering {NS}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="360" w:hanging="240"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/></w:rPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')


def footer(brand):
    num = "".join(f'<w:r><w:rPr><w:color w:val="{K.MUTED}"/><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>{x}</w:r>' for x in ('<w:fldChar w:fldCharType="begin"/>', '<w:instrText xml:space="preserve"> PAGE </w:instrText>', '<w:fldChar w:fldCharType="separate"/>', "<w:t>1</w:t>", '<w:fldChar w:fldCharType="end"/>'))
    return f'{XML}<w:ftr {NS}><w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{W}"/></w:tabs><w:spacing w:before="0" w:after="0"/></w:pPr>{run(f"{K.AGENCY} for {brand}" if K.AGENCY else brand, size=17, color=K.MUTED)}<w:r><w:tab/></w:r>{num}</w:p></w:ftr>'


def save(path, doc, plan):
    kind = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    page = '<w:sectPr><w:footerReference w:type="default" r:id="rIdFoot"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1077" w:right="1020" w:bottom="1077" w:left="1020" w:header="482" w:footer="510" w:gutter="0"/></w:sectPr>'
    body = f"{XML}<w:document {NS}><w:body>{doc.body(plan)}{page}</w:body></w:document>"
    rel = lambda i, t, target, more="": f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{escape(target)}"{more}/>'
    rels = "".join([rel("rId1", "styles", "styles.xml"), rel("rId2", "numbering", "numbering.xml"), rel("rIdFoot", "footer", "footer1.xml"), *[rel(f"rIdPic{i}", "image", f"media/picture{i}.png") for i in range(1, len(doc.media) + 1)],
                    *[rel(f"rIdLink{i}", "hyperlink", u, ' TargetMode="External"') for i, u in enumerate(doc.links, 1)]])
    pack = "http://schemas.openxmlformats.org/package/2006"
    now = K.stamp()
    parts = {"[Content_Types].xml": f'{XML}<Types xmlns="{pack}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
             + "".join(f'<Override PartName="/word/{a}.xml" ContentType="{kind}{b}+xml"/>' for a, b in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("footer1", "footer"))) + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
             "_rels/.rels": f'{XML}<Relationships xmlns="{pack}/relationships">{rel("rId1", "officeDocument", "word/document.xml")}<Relationship Id="rId2" Type="{pack}/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
             "docProps/core.xml": f'{XML}<cp:coreProperties xmlns:cp="{pack}/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{escape(plan["title"])}</dc:title><dc:creator>{escape(K.AGENCY)}</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>',
             "word/document.xml": body, "word/styles.xml": STYLES, "word/numbering.xml": NUMBERING, "word/footer1.xml": footer(doc.brand), "word/_rels/document.xml.rels": f'{XML}<Relationships xmlns="{pack}/relationships">{rels}</Relationships>'}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, text)
        for i, data in enumerate(doc.media, 1):
            z.writestr(f"word/media/picture{i}.png", data)


def build(work, keep=False, quiet=False):
    work = Path(work)
    plan = K.read_json(work / "plan.json", "plan.json. Write it after the audit, see references/plan.md")
    sheet = K.read_json(work / "sheet.json", "sheet.json") if (work / "sheet.json").exists() else {}
    ctx = T.Context(work, sheet)
    for k in ("title", "blocks"):
        if not plan.get(k):
            sys.exit(f'plan.json has no "{k}".')
    specs, folder = F.specs_of(plan), work / "pictures" / "plan"
    if keep and all((folder / f"{s['name']}.png").exists() for s in specs):
        from PIL import Image
        pics = {}
        for s in specs:
            with Image.open(folder / f"{s['name']}.png") as im:
                pics[s["name"]] = (folder / f"{s['name']}.png", F.WIDE, round(im.height * F.WIDE / im.width))
    else:
        pics = F.Maker(work, ctx, sheet, plan.get("accent")).draw(specs, folder) if specs else {}
    b, logo = ctx.brief, ctx.brief.get("logo")
    if logo and logo != "none":
        logo = str(logo if Path(logo).is_absolute() else work / logo)
    doc = Doc(b["brand"], logo, pics)
    out = work / f"{b['brand']} - Plan of Action.docx"
    try:
        save(out, doc, plan)
    except PermissionError:
        sys.exit(f"{out.name} is open in another program. Close it and run this again.")
    if not quiet:
        n = len(re.findall(r"\w[\w'’.,%₹-]*", doc.words()))
        print(f"Built: {out}\n{n:,} words, {len(pics)} pictures, {doc.n} parts. Most plans need 1,500 to 2,500 words on 7 to 9 pages.")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1], "--keep" in sys.argv)
