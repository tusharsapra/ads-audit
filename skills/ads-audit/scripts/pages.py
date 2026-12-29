"""Turns a spreadsheet, Word file or PDF into page pictures, so that every page can be looked at before the client sees it.

    python pages.py FILE [OUT FOLDER] [--sheet]     --sheet puts several pages on one picture

Needs LibreOffice for Excel and Word files. Nothing is changed in the file.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def soffice():
    for p in (os.environ.get("SOFFICE"), shutil.which("soffice"), shutil.which("soffice.com"), r"C:\Program Files\LibreOffice\program\soffice.com", r"C:\Program Files (x86)\LibreOffice\program\soffice.com", "/Applications/LibreOffice.app/Contents/MacOS/soffice", "/usr/bin/soffice"):
        if p and Path(p).exists():
            return str(p)
    return None


def convert(path, out, kind="pdf"):
    """LibreOffice in its own temporary profile, so that an open LibreOffice window is left alone."""
    exe = soffice()
    if not exe:
        return None
    path, out = Path(path).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run([exe, f"-env:UserInstallation={Path(tmp).as_uri()}", "--headless", "--convert-to", kind, "--outdir", str(out), str(path)], capture_output=True, timeout=240)
    made = out / f"{path.stem}.{kind.split(':')[0]}"
    return made if made.exists() else None


def pictures(pdf, out, scale=1.6):
    import pypdfium2 as pdfium
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    doc, made = pdfium.PdfDocument(str(pdf)), []
    for i in range(len(doc)):
        f = out / f"{Path(pdf).stem[:40]} {i + 1:02d}.png"
        doc[i].render(scale=scale).to_pil().convert("RGB").save(f)
        made.append(f)
    doc.close()
    return made


def together(files, out, across=3, each=640):
    """Several pages on one picture."""
    from PIL import Image
    made = []
    for k in range(0, len(files), across * 2):
        ims = [Image.open(f) for f in files[k:k + across * 2]]
        ims = [im.resize((each, round(im.height * each / im.width))) for im in ims]
        h = max(im.height for im in ims)
        page = Image.new("RGB", (across * (each + 12), (h + 12) * ((len(ims) + across - 1) // across)), "#777777")
        for i, im in enumerate(ims):
            page.paste(im, ((i % across) * (each + 12) + 6, (i // across) * (h + 12) + 6))
        f = Path(out) / f"together {k // (across * 2) + 1:02d}.png"
        page.save(f)
        made.append(f)
    return made


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    src = Path(args[0])
    out = Path(args[1]) if len(args) > 1 else src.parent / "pages"
    pdf = src if src.suffix.lower() == ".pdf" else convert(src, out)
    if not pdf:
        sys.exit("LibreOffice is not on this computer, so the pages can't be drawn. Open the file and look at every page by hand.")
    files = pictures(pdf, out)
    if "--sheet" in sys.argv:
        files = together(files, out)
    print(f"{len(files)} pictures in {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
