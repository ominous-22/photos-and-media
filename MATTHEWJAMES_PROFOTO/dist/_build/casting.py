#!/usr/bin/env python3
"""
Build the casting comp card: dist/casting/Matthew_James_Lakamp_Comp_Card.pdf
Standard comp card trim size: 5.5 x 8.5 in. Page 1 is the front, page 2 the back.

Sources: dist/casting/src/ (metadata stripped, never resized or cropped).
Stats and photo credits are placeholders until Matthew fills them in below.
Contact is email only.

    python3 dist/_build/casting.py
"""
import subprocess
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import Color
from reportlab.pdfgen import canvas as rlcanvas

import build as b

CAST = b.DIST / "casting"
SRC = CAST / "src"
FRONT = "casting-01-suit.jpg"
BACK = "casting-02-portrait.jpg"

# ── fill these in ──────────────────────────────────────────────────────────
# Leave a value as None to print a bracketed placeholder on the card.
STATS = [
    ("HEIGHT", None), ("SUIT", None), ("SHIRT", None), ("WAIST", None),
    ("INSEAM", None), ("SHOE", None), ("HAIR", None), ("EYES", None),
]
# Who took each photo. If you were the subject, the photographer holds the copyright.
CREDITS = {FRONT: b.COVER_CREDIT, BACK: b.COVER2_CREDIT}
# ───────────────────────────────────────────────────────────────────────────

W, H = 5.5 * 72, 8.5 * 72
WHITE, DIM = Color(1, 1, 1), Color(0.62, 0.62, 0.62)


def strip_sources():
    files = [str(p) for p in sorted(SRC.glob("*.jpg"))]
    subprocess.run([b.EXIFTOOL, "-q", "-overwrite_original", "-all=", "--icc_profile:all"] + files, check=True)


def place(c, path, x, y, box_w, box_h):
    """Draw the whole image, scaled to fit the box, centered. Never cropped."""
    with Image.open(path) as im:
        iw, ih = im.size
    s = min(box_w / iw, box_h / ih)
    w, h = iw * s, ih * s
    c.drawImage(str(path), x + (box_w - w) / 2, y + (box_h - h) / 2, w, h)
    return w, h


def credit_line(f):
    who = CREDITS.get(f)
    return f"PHOTO: {who.upper()}" if who else "PHOTO: [CREDIT TO BE ADDED]"


def build_card():
    b.register_pdf_fonts()
    out = CAST / "Matthew_James_Lakamp_Comp_Card.pdf"
    c = rlcanvas.Canvas(str(out), pagesize=(W, H), pageCompression=1)
    c.setTitle("Matthew James Lakamp — Comp Card")
    c.setAuthor(b.NAME)
    c.setSubject("Casting comp card · Portland, Oregon")
    c.setCreator(b.NAME)

    # front
    b.pdf_black(c)
    m = 22
    place(c, SRC / FRONT, m, 118, W - 2 * m, H - 118 - m)
    b.pdf_text(c, W / 2, 80, "MATTHEW JAMES LAKAMP", "Plex300", 17, tracking=3)
    b.pdf_text(c, W / 2, 60, "PORTLAND, OREGON", "Plex300", 7.5, DIM, tracking=3)
    b.pdf_glyph(c, "seed", W / 2, 34, 16, stroke=1.2)
    c.showPage()

    # back
    b.pdf_black(c)
    place(c, SRC / BACK, m, 220, W - 2 * m, H - 220 - 40)
    b.pdf_text(c, W / 2, H - 26, "MATTHEW JAMES LAKAMP", "Plex400", 8, tracking=3)
    col_x = [m + 8, W / 2 + 8]
    for i, (label, value) in enumerate(STATS):
        col, row = i % 2, i // 2
        y = 186 - row * 17
        b.pdf_text(c, col_x[col], y, label, "Plex300", 7.5, DIM, tracking=2, align="left")
        b.pdf_text(c, col_x[col] + 62, y, value.upper() if value else "[ — ]", "Plex400", 8,
                   tracking=1.5, align="left")
    c.setStrokeColor(Color(1, 1, 1, alpha=0.4))
    c.setLineWidth(0.5)
    c.line(m, 104, W - m, 104)
    ew = b.pdf_text(c, W / 2, 82, b.EMAIL, "Plex400", 9.5, tracking=0.8)
    c.linkURL(f"mailto:{b.EMAIL}", (W / 2 - ew / 2, 78, W / 2 + ew / 2, 92), relative=0)
    sw = b.pdf_text(c, W / 2, 66, b.SITE_URL.replace("https://", ""), "Plex300", 7, DIM, tracking=0.5)
    c.linkURL(b.SITE_URL, (W / 2 - sw / 2, 62, W / 2 + sw / 2, 74), relative=0)
    b.pdf_text(c, W / 2, 30, f"{credit_line(FRONT)}  ·  {credit_line(BACK)}", "Plex300", 5.5, DIM, tracking=1)
    c.showPage()
    c.save()
    return out


def previews(pdf):
    for page, name in [(1, "front"), (2, "back")]:
        stem = CAST / f"comp-card-{name}"
        subprocess.run(["pdftoppm", "-r", "150", "-jpeg", "-jpegopt", "quality=88", "-singlefile",
                        "-f", str(page), "-l", str(page), str(pdf), str(stem)], check=True)


if __name__ == "__main__":
    strip_sources()
    pdf = build_card()
    previews(pdf)
    print(pdf.name, f"{pdf.stat().st_size / 1e6:.2f} MB")
