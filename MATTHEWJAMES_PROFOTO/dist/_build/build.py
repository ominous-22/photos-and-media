#!/usr/bin/env python3
"""
Build MATTHEWJAMES_PROFOTO/dist/ from the originals in MATTHEWJAMES_PROFOTO/images/.

The originals are only read, never written. Everything goes into dist/.
Contact is email only. There is no phone number anywhere in this script or its output.

Needs: Python 3.10+, Pillow, reportlab, cairocffi, and exiftool on PATH
(or set EXIFTOOL=/path/to/exiftool).

    python3 dist/_build/build.py
"""
import io
import os
import shutil
import subprocess
from pathlib import Path

import cairocffi as cairo
from PIL import Image, ImageCms, ImageDraw, ImageFont
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rlcanvas

HERE = Path(__file__).resolve().parent
DIST = HERE.parent
ROOT = DIST.parent
SRC = ROOT / "images"
FONTS = HERE / "fonts"
EXIFTOOL = os.environ.get("EXIFTOOL", "exiftool")

NAME = "Matthew James Lakamp"
EMAIL = "mjlakamp@gmail.com"
SITE_URL = "https://ominous-22.github.io/photos-and-media/"
DIST_URL = SITE_URL + "MATTHEWJAMES_PROFOTO/dist/"
COPYRIGHT = "© 2026 Matthew James Lakamp"

WEB_LONG = 2048      # target long edge; originals are never upscaled
THUMB_LONG = 600
LOWRES_LIMIT = 1600

# n, file, title, location, alt text
WORKS = [
    (1, "01-bridge-at-dusk.jpg", "Bridge at Dusk", "Steel Bridge, Portland",
     "Black-and-white photograph of a truss bridge in silhouette over dark river water under a weathered, textured sky."),
    (2, "02-urban-moment.jpg", "Urban Moment", "Downtown Portland",
     "Black-and-white street photograph of a hooded figure sitting beside a fire hydrant on a tiled plaza."),
    (3, "03-striped.jpg", "Striped", "Urban Portrait",
     "Black-and-white portrait of a woman in a striped romper standing against a weathered wooden wall with graffiti."),
    (4, "04-introspection.jpg", "Introspection", "Close Study",
     "Black-and-white close-up of half of a man's face, one eye looking toward the camera."),
    (5, "05-framed-decay.jpg", "Framed Decay", "Industrial Remnants",
     "Black-and-white photograph of an abandoned industrial building seen through a circular opening."),
    (6, "06-refreshment.jpg", "Refreshment", "Still Life",
     "Color overhead photograph of a pale drink with a lime wedge on a dark wooden table."),
    (7, "07-coastal-highway.jpg", "Coastal Highway", "Oregon Coast",
     "Color photograph of a winding two-lane highway through green hills under pink sunset clouds."),
    (8, "08-industrial-remains.jpg", "Industrial Remains", "Abandoned Factory",
     "Black-and-white photograph of a gutted multistory industrial building beside an empty road and utility poles."),
    (9, "09-bridge-crossing.jpg", "Bridge Crossing", "Hawthorne Bridge, Portland",
     "Black-and-white photograph of a man walking across a steel truss bridge under a Prepare to Stop sign."),
    (10, "10-industrial-blues.jpg", "Industrial Blues", "Pearl District, Portland",
     "Color photograph of an industrial yard with a blue dumpster, metal ducts and a dust collector."),
    (11, "11-textures.jpg", "Textures", "Urban Detail",
     "Photograph of a closed metal roll-up door beside a brick wall and a downspout."),
    (12, "12-rolling-stock.jpg", "Rolling Stock", "Rail Yard",
     "Color photograph of the gap between two graffiti-marked freight boxcars."),
    (13, "13-ghosted.jpg", "Ghosted", "Abandoned Building",
     "Black-and-white photograph looking up at a tall, weathered brick apartment building."),
    (14, "14-winter-rails.jpg", "Winter Rails", "Aerial View",
     "Toned photograph looking down on rail tracks running between industrial buildings."),
    (15, "15-winter-portrait.jpg", "Winter Portrait", "Self Portrait",
     "Toned portrait of a woman in a knit hat and dark sunglasses, looking off to the side."),
    (16, "16-street-life.jpg", "Street Life", "Downtown Portland",
     "Black-and-white photograph of a person sleeping on a sidewalk beside trash bins against a brick wall."),
    (17, "17-ethereal.jpg", "Ethereal", "Riverside",
     "Soft, low-angle black-and-white photograph of a twisted dark form on sandy ground with blurred trees behind."),
    (18, "18-one-way.jpg", "One Way", "Urban Signage",
     "Black-and-white photograph of a bent One Way sign tilted against power lines and an overcast sky."),
    (19, "19-fallen.jpg", "Fallen", "Nature Study",
     "Photograph of a dead crow lying on gravel and dry grass."),
    (20, "20-riverfront-glow.jpg", "Riverfront Glow", "Willamette River",
     "Color night photograph of city lights reflected on a river under a green-tinged sky."),
    (21, "21-classical-decay.jpg", "Classical Decay", "Historic Building",
     "Black-and-white photograph of a weathered neoclassical facade with columns and tall windows."),
    (22, "22-cyclist.jpg", "Cyclist", "Industrial District",
     "Black-and-white photograph of a cyclist passing a long industrial building with large paned windows."),
    (23, "23-layered-composition.jpg", "Layered Composition", "Mixed Media on Digital Canvas · 2024",
     "Mixed-media piece of dense, colorful scribbles and handwritten text around a figure wearing red glasses."),
    (24, "24-untitled.jpg", "Untitled", "Mixed Media on Digital Canvas · 2026",
     "Abstract mixed-media piece of tangled red, black, white and blue marks."),
]
BY_N = {w[0]: w for w in WORKS}

# Lookbook "selects": opens on Bridge Crossing; Refreshment (6) and Coastal Highway (7) cut.
SELECTS = [9, 3, 5, 8, 18, 13, 4, 14, 21, 22, 2, 19]
STORIES = [9, 3, 5, 18, 19]          # top 5 for 9:16 stories
# Portfolio cover: the suit portrait from the casting set (site hero + lookbook covers).
COVER_SRC = DIST / "casting" / "src" / "casting-01-suit.jpg"
COVER_CREDIT = None   # photographer's name; None prints a placeholder. Not Matthew's copyright unless he shot it.
# Second portrait (shirtless): beside the cover on the site, and its own page after the lookbook cover.
COVER2_SRC = DIST / "casting" / "src" / "casting-02-portrait.jpg"
COVER2_CREDIT = None
OG_PLATES = [9, 13, 5]               # og-image triptych: Bridge Crossing, Ghosted, Framed Decay


def roman(n):
    vals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


# ───────────────────────── fonts ─────────────────────────
def pil_font(weight, size):
    name = {"plex200": "ibm-plex-mono-200", "plex300": "ibm-plex-mono-300",
            "plex400": "ibm-plex-mono-400", "plex500": "ibm-plex-mono-500",
            "courier": "courier-prime-400"}[weight]
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), size)


def text_width(text, font, tracking):
    return sum(font.getlength(c) for c in text) + tracking * max(len(text) - 1, 0)


def draw_tracked(draw, x, y, text, font, fill, tracking=0, align="center"):
    """Draw letter-spaced text. y is the top of the text line."""
    w = text_width(text, font, tracking)
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    for c in text:
        draw.text((x, y), c, font=font, fill=fill)
        x += font.getlength(c) + tracking
    return w


# ───────────────────────── ornaments ─────────────────────────
METATRON = {
    "circles": [(50, 50, 6), (50, 22, 6), (50, 78, 6), (74.25, 36, 6), (74.25, 64, 6),
                (25.75, 36, 6), (25.75, 64, 6)],
    "outer": (50, 50, 28),
    "lines": [((50, 22), (74.25, 36)), ((74.25, 36), (74.25, 64)), ((74.25, 64), (50, 78)),
              ((50, 78), (25.75, 64)), ((25.75, 64), (25.75, 36)), ((25.75, 36), (50, 22)),
              ((50, 22), (50, 78)), ((74.25, 36), (25.75, 64)), ((25.75, 36), (74.25, 64))],
}
SEED = [(50, 50, 14), (50, 36, 14), (50, 64, 14), (62.12, 43, 14), (62.12, 57, 14),
        (37.88, 43, 14), (37.88, 57, 14)]


def ornament(kind, size, stroke=0.6, alpha=1.0, background=None):
    """Render a geometry glyph (100-unit viewBox) to an RGBA Pillow image with cairo."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    ctx = cairo.Context(surf)
    if background is not None:
        ctx.set_source_rgb(*background)
        ctx.paint()
    ctx.scale(size / 100, size / 100)
    ctx.set_line_width(stroke)
    if kind == "metatron":
        ctx.set_source_rgba(1, 1, 1, alpha)
        for cx, cy, r in METATRON["circles"]:
            ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 6.28319); ctx.stroke()
        for (x1, y1), (x2, y2) in METATRON["lines"]:
            ctx.move_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, alpha * 0.4)
        cx, cy, r = METATRON["outer"]
        ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 6.28319); ctx.stroke()
    else:
        ctx.set_source_rgba(1, 1, 1, alpha)
        for cx, cy, r in SEED:
            ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 6.28319); ctx.stroke()
    surf.flush()
    im = Image.frombuffer("RGBA", (size, size), bytes(surf.get_data()), "raw", "BGRA", 0, 1)
    return im.copy()


# ───────────────────────── images ─────────────────────────
SRGB = ImageCms.createProfile("sRGB")
SRGB_ICC = ImageCms.ImageCmsProfile(SRGB).tobytes()


def load_srgb(path):
    im = Image.open(path)
    im.load()
    icc = im.info.get("icc_profile")
    if im.mode != "RGB":
        im = im.convert("RGB")
    if icc:
        prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        desc = ImageCms.getProfileDescription(prof).strip()
        if "sRGB" not in desc:
            im = ImageCms.profileToProfile(im, prof, SRGB, renderingIntent=ImageCms.Intent.PERCEPTUAL,
                                           outputMode="RGB")
    return im


def fit(im, long_edge):
    w, h = im.size
    scale = min(1.0, long_edge / max(w, h))     # never upscale
    if scale >= 1.0:
        return im.copy()
    return im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)


def contain(im, box_w, box_h, upscale=True):
    w, h = im.size
    s = min(box_w / w, box_h / h)
    if not upscale:
        s = min(s, 1.0)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)


def save_jpeg(im, path, quality=85):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, "JPEG", quality=quality, optimize=True, progressive=True,
                           icc_profile=SRGB_ICC)


def write_metadata(paths):
    """Strip everything (GPS, location, device, Photoshop blocks) but the ICC profile, then
    write creator and copyright in EXIF, IPTC and XMP."""
    if not paths:
        return
    files = [str(p) for p in paths]
    # pass 1: remove every tag except the ICC profile (GPS and location included)
    subprocess.run([EXIFTOOL, "-q", "-overwrite_original", "-all=", "--icc_profile:all"] + files, check=True)
    # pass 2: write creator and copyright (UTF-8 IPTC so the © survives)
    cmd = [EXIFTOOL, "-q", "-overwrite_original", "-charset", "iptc=UTF8", "-IPTC:CodedCharacterSet=UTF8",
           f"-EXIF:Artist={NAME}", f"-EXIF:Copyright={COPYRIGHT}",
           f"-IPTC:By-line={NAME}", f"-IPTC:CopyrightNotice={COPYRIGHT}",
           f"-XMP-dc:Creator={NAME}", f"-XMP-dc:Rights={COPYRIGHT}",
           "-XMP-xmpRights:Marked=True", f"-XMP-photoshop:Credit={NAME}"]
    subprocess.run(cmd + files, check=True)


def build_images():
    web_dir, thumb_dir = DIST / "img" / "web", DIST / "img" / "thumb"
    report, outs = [], []
    for n, f, title, loc, alt in WORKS:
        src = SRC / f
        im = load_srgb(src)
        w, h = im.size
        web = fit(im, WEB_LONG)
        thumb = fit(im, THUMB_LONG)
        save_jpeg(web, web_dir / f)
        save_jpeg(thumb, thumb_dir / f, quality=80)
        outs += [web_dir / f, thumb_dir / f]
        report.append((n, f, title, w, h, web.size, thumb.size, max(w, h) < LOWRES_LIMIT))
    write_metadata(outs)
    build_cover_image()
    return report


def cover_credit(who=None, second=False):
    who = COVER2_CREDIT if second else COVER_CREDIT
    return f"Photo: {who}" if who else "Photo: [credit to be added]"


def build_cover_image():
    """sRGB copy of the cover portrait, original size, metadata stripped. No copyright stamp,
    because the photographer, not the subject, holds it."""
    outs = []
    for src, name in [(COVER_SRC, "cover.jpg"), (COVER2_SRC, "cover-2.jpg")]:
        out = DIST / "img" / name
        save_jpeg(load_srgb(src), out, quality=88)
        outs.append(str(out))
    subprocess.run([EXIFTOOL, "-q", "-overwrite_original", "-all=", "--icc_profile:all"] + outs, check=True)
    return outs


def web_image(n):
    return load_srgb(DIST / "img" / "web" / BY_N[n][1])


# ───────────────────────── og-image, favicon ─────────────────────────
def build_og():
    W, H = 1200, 630
    canvas = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(canvas)
    ims = [web_image(n) for n in OG_PLATES]
    gap, margin_x = 16, 40
    row_h = 340
    widths = [im.width * row_h / im.height for im in ims]
    total = sum(widths) + gap * (len(ims) - 1)
    if total > W - 2 * margin_x:
        row_h *= (W - 2 * margin_x) / total
    tiles = [contain(im, 10_000, row_h) for im in ims]
    total = sum(t.width for t in tiles) + gap * (len(tiles) - 1)
    x, y = (W - total) // 2, 210
    for t in tiles:
        canvas.paste(t, (x, y + (round(row_h) - t.height) // 2))
        x += t.width + gap
    draw_tracked(d, W / 2, 52, "MATTHEW JAMES LAKAMP", pil_font("plex200", 58), "white", tracking=7)
    draw_tracked(d, W / 2, 140, "PHOTOGRAPHY · MIXED MEDIA — PORTLAND, OREGON", pil_font("plex300", 18),
                 (170, 170, 170), tracking=6)
    out = DIST / "og-image.jpg"
    save_jpeg(canvas, out, quality=88)
    return out


def build_favicons():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
           '<rect width="100" height="100" fill="#000"/><g fill="none" stroke="#fff" stroke-width="3">'
           + "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}"/>' for cx, cy, r in SEED)
           + "</g></svg>")
    (DIST / "favicon.svg").write_text(svg)
    for size, name in [(32, "favicon-32.png"), (180, "apple-touch-icon.png"), (512, "icon-512.png")]:
        big = ornament("seed", size * 4, stroke=3.0, background=(0, 0, 0)).resize((size, size), Image.LANCZOS)
        big.convert("RGB").save(DIST / name, "PNG")
    # multi-size .ico for old browsers and email clients
    ico = ornament("seed", 256, stroke=3.0, background=(0, 0, 0)).convert("RGB")
    ico.save(DIST / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])


# ───────────────────────── contact sheet ─────────────────────────
def build_contact_sheet():
    cols, cell, pad, cap = 6, 560, 40, 92
    rows = (len(WORKS) + cols - 1) // cols
    header, footer = 260, 120
    W = cols * cell + (cols + 1) * pad
    H = header + rows * (cell + cap) + (rows - 1) * pad + footer
    assert W <= 8000 and H <= 8000
    sheet = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(sheet)
    glyph = ornament("metatron", 120, stroke=0.8)
    sheet.paste(glyph, (W // 2 - 60, 30), glyph)
    draw_tracked(d, W / 2, 160, "MATTHEW JAMES LAKAMP", pil_font("plex200", 44), "white", tracking=8)
    draw_tracked(d, W / 2, 216, f"CONTACT SHEET · PLATES I — {roman(len(WORKS))} · PORTLAND, OREGON",
                 pil_font("plex300", 18), (150, 150, 150), tracking=6)
    t_font, l_font = pil_font("plex400", 20), pil_font("plex300", 15)
    for i, (n, f, title, loc, _) in enumerate(WORKS):
        r, c = divmod(i, cols)
        x0 = pad + c * (cell + pad)
        y0 = header + r * (cell + cap + pad)
        t = contain(web_image(n), cell, cell)
        sheet.paste(t, (x0 + (cell - t.width) // 2, y0 + (cell - t.height) // 2))
        draw_tracked(d, x0, y0 + cell + 18, f"{roman(n)}  {title.upper()}", t_font, "white", 3, "left")
        draw_tracked(d, x0, y0 + cell + 50, loc.upper(), l_font, (140, 140, 140), 3, "left")
    draw_tracked(d, W / 2, H - 70, f"{COPYRIGHT.upper()} · {EMAIL}", pil_font("plex300", 16),
                 (140, 140, 140), tracking=5)
    out = DIST / "contact-sheet.jpg"
    save_jpeg(sheet, out, quality=88)
    return out


# ───────────────────────── social ─────────────────────────
def social_slide(n, W, H, top, bottom, side=72):
    _, f, title, loc, _ = BY_N[n]
    canvas = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(canvas)
    box_w, box_h = W - 2 * side, H - top - bottom
    t = contain(web_image(n), box_w, box_h)
    y = top + (box_h - t.height) // 2
    canvas.paste(t, ((W - t.width) // 2, y))
    cy = y + t.height + 40
    draw_tracked(d, W / 2, cy, f"{roman(n)} · {title.upper()}", pil_font("plex400", 26), "white", 5)
    draw_tracked(d, W / 2, cy + 44, loc.upper(), pil_font("plex300", 19), (150, 150, 150), 4)
    return canvas


def social_cover(W, H, center_y):
    canvas = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(canvas)
    g = ornament("metatron", 220, stroke=0.6)
    canvas.paste(g, (W // 2 - 110, center_y - 330), g)
    draw_tracked(d, W / 2, center_y - 60, "MATTHEW JAMES", pil_font("plex200", 72), "white", 6)
    draw_tracked(d, W / 2, center_y + 30, "LAKAMP", pil_font("plex300", 52), "white", 14)
    draw_tracked(d, W / 2, center_y + 140, "— PHOTOGRAPHY · MIXED MEDIA —", pil_font("plex300", 22),
                 (170, 170, 170), 7)
    draw_tracked(d, W / 2, center_y + 184, "PORTLAND, OREGON", pil_font("plex300", 22), (170, 170, 170), 7)
    return canvas


def build_social():
    outs = []
    ig = DIST / "social" / "instagram-4x5"
    st = DIST / "social" / "stories-9x16"
    for p in (ig, st):
        if p.exists():
            shutil.rmtree(p)
    c = social_cover(1080, 1350, 640)
    save_jpeg(c, ig / "00-cover.jpg", 92)
    outs.append(ig / "00-cover.jpg")
    for i, n in enumerate(SELECTS, 1):
        p = ig / f"{i:02d}-{BY_N[n][1]}"
        save_jpeg(social_slide(n, 1080, 1350, top=96, bottom=190), p, 92)
        outs.append(p)
    # stories: keep text clear of the top ~250px and bottom ~340px Instagram UI zones
    for i, n in enumerate(STORIES, 1):
        p = st / f"{i:02d}-{BY_N[n][1]}"
        save_jpeg(social_slide(n, 1080, 1920, top=260, bottom=480, side=60), p, 92)
        outs.append(p)
    return outs


# ───────────────────────── PDF lookbook ─────────────────────────
PW, PH = 11 * 72, 8.5 * 72
WHITE, DIM = Color(1, 1, 1), Color(0.6, 0.6, 0.6)


def register_pdf_fonts():
    for key, fname in [("Plex200", "ibm-plex-mono-200"), ("Plex300", "ibm-plex-mono-300"),
                       ("Plex400", "ibm-plex-mono-400"), ("Plex500", "ibm-plex-mono-500"),
                       ("Courier", "courier-prime-400")]:
        pdfmetrics.registerFont(TTFont(key, str(FONTS / f"{fname}.ttf")))


def pdf_text(c, x, y, text, font, size, color=WHITE, tracking=0.0, align="center"):
    w = pdfmetrics.stringWidth(text, font, size) + tracking * max(len(text) - 1, 0)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    t = c.beginText(x, y)
    t.setFont(font, size)
    t.setCharSpace(tracking)
    t.setFillColor(color)
    t.textOut(text)
    c.drawText(t)
    return w


def pdf_glyph(c, kind, cx, cy, size, stroke=0.6):
    s = size / 100
    c.saveState()
    c.translate(cx - size / 2, cy + size / 2)
    c.scale(s, -s)
    c.setLineWidth(stroke)
    c.setStrokeColor(WHITE)
    if kind == "metatron":
        for x, y, r in METATRON["circles"]:
            c.circle(x, y, r, stroke=1, fill=0)
        for (x1, y1), (x2, y2) in METATRON["lines"]:
            c.line(x1, y1, x2, y2)
        c.setStrokeColor(Color(1, 1, 1, alpha=0.4))
        x, y, r = METATRON["outer"]
        c.circle(x, y, r, stroke=1, fill=0)
    else:
        for x, y, r in SEED:
            c.circle(x, y, r, stroke=1, fill=0)
    c.restoreState()


def pdf_black(c):
    c.setFillColor(Color(0, 0, 0))
    c.rect(0, 0, PW, PH, stroke=0, fill=1)


def build_pdf(path, plates, label):
    c = rlcanvas.Canvas(str(path), pagesize=(PW, PH), pageCompression=1)
    c.setTitle(f"{NAME} — Photography · Mixed Media ({label})")
    c.setAuthor(NAME)
    c.setSubject("Photography · Mixed Media · Portland, Oregon")
    c.setCreator(NAME)
    c.setKeywords([COPYRIGHT, "photography", "mixed media", "Portland, Oregon"])

    # cover
    pdf_black(c)
    cover = DIST / "img" / "cover.jpg"
    with Image.open(cover) as im:
        iw, ih = im.size
    ch = PH - 2 * 44
    cw = iw * ch / ih
    c.drawImage(str(cover), 56, 44, cw, ch)
    tx = (56 + cw + PW - 40) / 2
    pdf_glyph(c, "metatron", tx, PH - 150, 70)
    pdf_text(c, tx, PH / 2 + 30, "MATTHEW JAMES", "Plex200", 26, tracking=4)
    pdf_text(c, tx, PH / 2 - 4, "LAKAMP", "Plex300", 20, tracking=9)
    pdf_text(c, tx, PH / 2 - 50, "— PHOTOGRAPHY · MIXED MEDIA —", "Plex300", 9, DIM, tracking=3)
    pdf_text(c, tx, PH / 2 - 68, "PORTLAND, OREGON", "Plex300", 9, DIM, tracking=3)
    pdf_text(c, tx, 60, f"{label.upper()} · {len(plates)} PLATES · 2026", "Plex300", 7.5, DIM, tracking=3)
    pdf_text(c, tx, 44, cover_credit().upper(), "Plex300", 6, DIM, tracking=2)
    c.showPage()

    # second portrait, full page
    pdf_black(c)
    cover2 = DIST / "img" / "cover-2.jpg"
    with Image.open(cover2) as im:
        iw, ih = im.size
    ch = PH - 44 - 84
    cw = iw * ch / ih
    c.drawImage(str(cover2), (PW - cw) / 2, 84, cw, ch)
    pdf_text(c, PW / 2, 50, "MATTHEW JAMES LAKAMP", "Plex400", 10, tracking=3)
    pdf_text(c, PW / 2, 34, cover_credit(second=True).upper(), "Plex300", 6.5, DIM, tracking=2)
    c.showPage()

    # statement placeholder: deliberately marked, to be replaced in Matthew's own words
    pdf_black(c)
    pdf_text(c, PW / 2, PH - 120, "ARTIST STATEMENT", "Plex400", 10, tracking=5)
    c.setStrokeColor(WHITE)
    c.setDash(4, 4)
    c.setLineWidth(0.6)
    bx, by, bw, bh = 144, 190, PW - 288, 220
    c.rect(bx, by, bw, bh, stroke=1, fill=0)
    c.setDash()
    pdf_text(c, PW / 2, by + bh - 50, "[PLACEHOLDER — ARTIST STATEMENT]", "Courier", 14, tracking=1)
    pdf_text(c, PW / 2, by + bh - 90, "To be written by Matthew James Lakamp in his own voice.",
             "Courier", 11, DIM)
    pdf_text(c, PW / 2, by + bh - 110, "Replace this page before sending.", "Courier", 11, DIM)
    c.showPage()

    # plates
    total = roman(len(WORKS))
    for n in plates:
        _, f, title, loc, _ = BY_N[n]
        pdf_black(c)
        img = DIST / "img" / "web" / f
        with Image.open(img) as im:
            iw, ih = im.size
        mx, top, bottom = 50, 40, 84
        bw, bh = PW - 2 * mx, PH - top - bottom
        s = min(bw / iw, bh / ih)
        w, h = iw * s, ih * s
        c.drawImage(str(img), (PW - w) / 2, bottom + (bh - h) / 2, w, h)
        pdf_text(c, PW / 2, 50, title.upper(), "Plex400", 10, tracking=3)
        pdf_text(c, PW / 2, 34, loc.upper(), "Plex300", 7.5, DIM, tracking=2.5)
        pdf_text(c, mx, 42, f"{roman(n)} / {total}", "Plex300", 7.5, DIM, tracking=2, align="left")
        pdf_text(c, PW - mx, 42, "© 2026 MATTHEW JAMES LAKAMP", "Plex300", 7.5, DIM, tracking=2,
                 align="right")
        c.showPage()

    # contact
    pdf_black(c)
    pdf_glyph(c, "seed", PW / 2, PH - 180, 80, stroke=0.7)
    pdf_text(c, PW / 2, PH / 2 + 10, "GET IN TOUCH", "Plex200", 22, tracking=6)
    pdf_text(c, PW / 2, PH / 2 - 40, "MATTHEW JAMES LAKAMP", "Plex300", 11, tracking=3)
    pdf_text(c, PW / 2, PH / 2 - 60, "PORTLAND, OREGON", "Plex300", 11, DIM, tracking=3)
    ew = pdf_text(c, PW / 2, PH / 2 - 95, EMAIL, "Plex400", 12, tracking=1)
    c.linkURL(f"mailto:{EMAIL}", (PW / 2 - ew / 2, PH / 2 - 99, PW / 2 + ew / 2, PH / 2 - 83), relative=0)
    sw = pdf_text(c, PW / 2, PH / 2 - 118, SITE_URL, "Plex300", 10, tracking=0.5)
    c.linkURL(SITE_URL, (PW / 2 - sw / 2, PH / 2 - 122, PW / 2 + sw / 2, PH / 2 - 107), relative=0)
    pdf_text(c, PW / 2, 48, "© 2026 MATTHEW JAMES LAKAMP · ALL RIGHTS RESERVED", "Plex300", 7.5, DIM, tracking=2)
    c.showPage()
    c.save()
    return path


def build_pdfs():
    register_pdf_fonts()
    d = DIST / "lookbook"
    d.mkdir(parents=True, exist_ok=True)
    full = build_pdf(d / "Matthew_James_Lakamp_Lookbook.pdf", [w[0] for w in WORKS], "Lookbook")
    sel = build_pdf(d / "Matthew_James_Lakamp_Lookbook_Selects.pdf", SELECTS, "Selects")
    return [full, sel]


def build_site():
    import html as h
    import json
    rows, data = [], []
    for k, (n, f, title, loc, alt) in enumerate(WORKS):
        with Image.open(DIST / "img" / "thumb" / f) as im:
            tw, th = im.size
        lazy = "eager" if k < 4 else "lazy"
        rows.append(
            f'        <li><button class="tile" type="button" aria-label="{h.escape(title)}, {h.escape(loc)}. Plate {roman(n)}, open viewer.">'
            f'<span class="tile-num" aria-hidden="true">{roman(n)}</span>'
            f'<img src="img/thumb/{f}" alt="{h.escape(alt)}" width="{tw}" height="{th}" loading="{lazy}" decoding="async">'
            f'<span class="tile-cap" aria-hidden="true"><span class="tile-title">{h.escape(title)}</span>'
            f'<span class="tile-loc">{h.escape(loc)}</span></span></button></li>')
        data.append({"num": roman(n), "file": f, "title": title, "loc": loc, "alt": alt})
    tpl = (HERE / "site_template.html").read_text()
    out = (tpl.replace("{{GRID}}", "\n".join(rows))
              .replace("{{WORKS_JSON}}", json.dumps(data, ensure_ascii=False))
              .replace("{{PLATE_RANGE}}", f"I — {roman(len(WORKS))}")
              .replace("{{SITE_URL}}", SITE_URL).replace("{{DIST_URL}}", DIST_URL))
    with Image.open(DIST / "img" / "cover.jpg") as im:
        cw, ch = im.size
    with Image.open(DIST / "img" / "cover-2.jpg") as im:
        cw2, ch2 = im.size
    out = (out.replace("{{COVER_W}}", str(cw)).replace("{{COVER_H}}", str(ch))
              .replace("{{COVER2_W}}", str(cw2)).replace("{{COVER2_H}}", str(ch2))
              .replace("{{COVER_CREDIT}}", h.escape(cover_credit()))
              .replace("{{COVER2_CREDIT}}", h.escape(cover_credit(second=True))))
    # Fonts are inlined so the page keeps its type when opened straight from disk (file://),
    # where browsers refuse to load font files.
    import base64
    for woff in sorted((DIST / "fonts").glob("*.woff2")):
        uri = "data:font/woff2;base64," + base64.b64encode(woff.read_bytes()).decode()
        out = out.replace(f"url(fonts/{woff.name})", f"url({uri})")
    assert "{{" not in out and "url(fonts/" not in out
    (DIST / "index.html").write_text(out)
    build_offline()
    return DIST / "index.html"


def build_offline():
    """Web app manifest + service worker: after one visit, the site (all images included) works
    with no connection, and it can be added to a phone's home screen. PDFs are cached when opened."""
    import hashlib
    import json
    files = ["./", "index.html", "manifest.webmanifest", "favicon.ico", "favicon.svg",
             "apple-touch-icon.png", "icon-512.png", "img/cover.jpg", "img/cover-2.jpg"]
    files += [f"img/thumb/{w[1]}" for w in WORKS] + [f"img/web/{w[1]}" for w in WORKS]
    manifest = {
        "name": "Matthew James Lakamp — Photography · Mixed Media",
        "short_name": "M · J · L",
        "description": "Photography and mixed media. Portland, Oregon.",
        "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#000000", "theme_color": "#000000",
        "icons": [{"src": "apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"}],
    }
    (DIST / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    digest = hashlib.sha256()
    for f in files[1:]:
        digest.update((DIST / f).read_bytes())
    version = digest.hexdigest()[:10]
    sw = (HERE / "sw_template.js").read_text()
    sw = sw.replace("__VERSION__", version).replace("__FILES__", json.dumps(files, indent=2))
    (DIST / "sw.js").write_text(sw)


def main():
    report = build_images()
    print("plate  file                          original    web        thumb     low-res")
    for n, f, title, w, h, ws, ts, low in report:
        print(f"{roman(n):6} {f:30} {w}x{h:<7} {ws[0]}x{ws[1]:<6} {ts[0]}x{ts[1]:<5} {'LOW' if low else ''}")
    extra = [build_og(), build_contact_sheet()] + build_social()
    build_favicons()
    write_metadata(extra)
    build_site()
    for p in build_pdfs():
        print(p.name, f"{p.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
