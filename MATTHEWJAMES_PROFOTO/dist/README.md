# [Matthew James Lakamp · Photography · Distribution Set]

Web, print and social formats of the portfolio. They're built from the originals in `../images/`, which this build only reads and never changes.

Live site: https://ominous-22.github.io/photos-and-media/
(This redirects to `MATTHEWJAMES_PROFOTO/dist/`. Both addresses carry the link preview.)

Contact is email only: mjlakamp@gmail.com

---

## [Contents]

```
dist/
├── index.html                 single-page gallery (cover, grid, lightbox; fonts built in)
├── sw.js, manifest.webmanifest  offline cache + add to home screen
├── img/cover.jpg, cover-2.jpg portfolio cover portraits
├── og-image.jpg               1200x630 link preview: [Bridge Crossing], [Ghosted], [Framed Decay]
├── favicon.ico / .svg         Seed of Life favicon
├── favicon-32.png, apple-touch-icon.png, icon-512.png
├── contact-sheet.jpg          3640x3108, all 24 plates with titles
├── img/web/                   24 web JPEGs, sRGB, quality 85 (2048px cap, never upscaled)
├── img/thumb/                 24 thumbnails, 600px long edge
├── casting/                   comp card PDF, previews, src/
├── lookbook/
│   ├── Matthew_James_Lakamp_Lookbook.pdf          all 24 plates, 11x8.5in landscape
│   └── Matthew_James_Lakamp_Lookbook_Selects.pdf  12 selects
├── social/instagram-4x5/      1080x1350: cover + 12 selects (carousel order)
├── social/stories-9x16/       1080x1920: top 5
├── fonts/                     IBM Plex Mono + Courier Prime (woff2, SIL OFL)
└── _build/                    build.py, site template, TTF fonts for the build
```

All JPEGs have their metadata stripped, so no GPS, location, camera or Photoshop blocks remain. Each one then carries `© 2026 Matthew James Lakamp` as copyright and `Matthew James Lakamp` as creator, written in EXIF, IPTC and XMP.

---

## [Artist Statement]: placeholder

The statement is a clearly marked placeholder in two places:

- `index.html`: the `.placeholder` block under the [Artist Statement] heading
- both PDFs: page 2

To change the PDFs, edit the placeholder lines in `build_pdf()` in `_build/build.py` and rebuild. To change the site, edit `_build/site_template.html` and rebuild.

---

## [Low resolution]: originals under 1600px on the long edge

Only [Coastal Highway] (2000x1500) clears 1600px. No original reaches 2048px, and the build never upscales, so each web JPEG keeps its original pixel size. Better source files are needed for:

| Plate | Title | Original |
|---|---|---|
| I | [Bridge at Dusk] | 768x1024 |
| II | [Urban Moment] | 768x1024 |
| III | [Striped] | 960x643 |
| IV | [Introspection] | 640x640 |
| V | [Framed Decay] | 960x719 |
| VI | [Refreshment] | 1080x1080 |
| VIII | [Industrial Remains] | 960x719 |
| IX | [Bridge Crossing] | 844x626 |
| X | [Industrial Blues] | 960x643 |
| XI | [Textures] | 720x540 |
| XII | [Rolling Stock] | 720x540 |
| XIII | [Ghosted] | 720x960 |
| XIV | [Winter Rails] | 917x735 |
| XV | [Winter Portrait] | 935x1247 |
| XVI | [Street Life] | 640x640 |
| XVII | [Ethereal] | 960x720 |
| XVIII | [One Way] | 719x719 |
| XIX | [Fallen] | 963x1205 |
| XX | [Riverfront Glow] | 768x1024 |
| XXI | [Classical Decay] | 768x1024 |
| XXII | [Cyclist] | 960x643 |
| XXIII | [Layered Composition] | 1121x1041 |
| XXIV | [Untitled] | 1108x1111 |

To swap one in, replace the file in `../images/` with the same name and rebuild.

---

## [Selects]: order

The same order is used for the 12-plate PDF and the Instagram carousel:

1. [Bridge Crossing]
2. [Striped]
3. [Framed Decay]
4. [Industrial Remains]
5. [One Way]
6. [Ghosted]
7. [Introspection]
8. [Winter Rails]
9. [Classical Decay]
10. [Cyclist]
11. [Urban Moment]
12. [Fallen]

Cut: [Refreshment], [Coastal Highway].

Stories (top 5): [Bridge Crossing], [Striped], [Framed Decay], [One Way], [Fallen].

To change any of these, edit `SELECTS`, `STORIES` or `OG_PLATES` near the top of `_build/build.py` (plate numbers) and rebuild.

---

## [Cover]

Both casting portraits open the portfolio. On the site, the suit portrait (`img/cover.jpg`) and the shirtless portrait (`img/cover-2.jpg`) sit side by side at one height. In both lookbooks, the suit portrait is the cover and the shirtless portrait is the full page after it. The copies are sRGB at original size with metadata stripped. The credits read `[credit to be added]` until you set `COVER_CREDIT` and `COVER2_CREDIT` in `_build/build.py`. The comp card uses the same credits.

---

## [Offline]

- **From disk:** open `index.html` straight from a downloaded copy of this folder. The fonts are built into the page, so the type stays right with no connection. The lightbox and PDF links work too.
- **On a phone:** after one visit to the live site, `sw.js` caches the page and all 24 plates, so it works without signal. `manifest.webmanifest` lets you add it to the home screen (iPhone Safari: Share → Add to Home Screen). The PDFs are cached the first time they're opened.
- **Updates:** rebuilding changes the cache version, so visitors pick up the new copy the next time they're online.

---

## [Casting Comp Card]

`casting/Matthew_James_Lakamp_Comp_Card.pdf` is a standard 5.5x8.5in two-sided comp card (front + back, 0.1 MB), with `comp-card-front.jpg` and `comp-card-back.jpg` previews. The sources are in `casting/src/`, with metadata stripped and no resizing or cropping.

- **Stats** (height, suit, shirt, waist, inseam, shoe, hair, eyes) are `[ — ]` placeholders. Fill in `STATS` at the top of `_build/casting.py`.
- **Photo credits** read `[CREDIT TO BE ADDED]`. Fill in `CREDITS`. If someone else shot them, they hold the copyright, so no `© Matthew James Lakamp` is written to these files.
- **Low resolution:** the front source is 1157x1506 and the back source is 584x876. Both are fine for email and soft in print. Swap in originals with the same file names if you find them.
- The card isn't linked from the gallery site.

```bash
python3 dist/_build/casting.py
```

---

## [Rebuild]

```bash
cd photos-and-media/MATTHEWJAMES_PROFOTO
python3 -m pip install pillow reportlab cairocffi
# exiftool: sudo apt install libimage-exiftool-perl   (Kali/Debian)
python3 dist/_build/build.py
```

---

## [GitHub Pages]

The site is served from the `main` branch, root folder (Settings → Pages → Deploy from a branch → `main` / `/ (root)`). Once this branch is merged, it's live at the URL above.

---

© 2026 Matthew James Lakamp. All Rights Reserved.
