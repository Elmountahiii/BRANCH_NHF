"""Build PDF test documents from data/sample-claim/repair-estimate.txt.

  python tools/make_pdfs.py            -> tests/fixtures/docs/
Outputs: repair-estimate.pdf (text layer), repair-estimate-scanned.pdf (image only, needs OCR),
empty.pdf (one blank page: a PDF cannot have zero pages).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"
OUT_DIR = ROOT / "tests" / "fixtures" / "docs"
SCAN_DPI = 150


def _text_page(doc: pymupdf.Document, text: str) -> None:
    page = doc.new_page()  # A4
    page.insert_textbox(pymupdf.Rect(50, 50, 545, 792), text, fontsize=11, fontname="helv")


def build(out_dir: Path = OUT_DIR, source: Path = SOURCE) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    text = source.read_text(encoding="utf-8")
    paths = {
        "text": out_dir / "repair-estimate.pdf",
        "scanned": out_dir / "repair-estimate-scanned.pdf",
        "empty": out_dir / "empty.pdf",
    }

    with pymupdf.open() as doc:
        _text_page(doc, text)
        doc.save(paths["text"], garbage=4, deflate=True)
        pix = doc[0].get_pixmap(dpi=SCAN_DPI, colorspace=pymupdf.csGRAY)

    with pymupdf.open() as scan:  # raster only, no text layer
        page = scan.new_page(width=pix.width * 72 / SCAN_DPI, height=pix.height * 72 / SCAN_DPI)
        page.insert_image(page.rect, pixmap=pix)
        scan.save(paths["scanned"], garbage=4, deflate=True)

    with pymupdf.open() as empty:
        empty.new_page()
        empty.save(paths["empty"])
    return paths


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR
    for kind, p in build(out).items():
        print(f"{kind:8s} {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p}")
