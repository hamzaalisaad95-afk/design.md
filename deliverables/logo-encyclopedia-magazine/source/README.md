# Build source

Scripts that produced every file in this delivery. Run them from a working folder that contains `build/`, `r3d/` and `fonts/` (copy the `.ttf` files from `../Fonts/` into `fonts/`), plus `node_modules` with `playwright`, `three`, `ag-psd` and `pngjs`.

Python packages: `pymupdf`, `pikepdf`, `pillow`, `numpy`, `fonttools`, `uharfbuzz`, `skia-pathops`, `python-pptx`, `python-docx`. System tools: Chromium (through Playwright), Ghostscript, and optionally LibreOffice for checking.

| Step | Script | Output |
|---|---|---|
| 1. Content | `build/content.py` | `content.json`: all text from the original PDF, cleaned (lam-alef ligatures, bidi order) |
| 2. Marks | `build/extract_marks.py`, `build/extra_marks.py`, `build/textpath.py` | `marks.json`: logo marks and lettering as vector paths |
| 3. 3D renders | `r3d/render.js` + `r3d/scene.js`, `r3d/custom.js` with `build/jobs_final.json` | PNG renders (three.js in headless Chromium) |
| 4. Layout | `build/layout.py` | `html/screen.html`, `html/print.html` (+3 mm bleed) and image assets |
| 5. PDFs | `node build/pagetool.js pdf …` then `build/pdfs.py` | Screen PDF (bookmarks, links, RTL view) and print PDF (CMYK, crop marks, boxes) |
| 6. Layers | `node build/pagetool.js extract screen.html ../ex_s 2` (and `PSD=1 … print.html ../ex_p 3.125`) | Per-page layers and `layout.json` |
| 7. Office | `build/office.py ../ex_s ../office both` | PPTX and DOCX (with embedded fonts) |
| 8. Photoshop | `node build/psd.js ../ex_p ../psd` | One layered PSD per page |

To print with a different CMYK profile, change the Ghostscript conversion and output-intent profile in `build/pdfs.py` and rerun step 5.
