# Finishes the two PDFs:
#   screen: metadata + bookmarks (links from Chromium are kept)
#   print : 3 mm bleed placed on a sheet with slug, crop marks, Trim/BleedBox, PDF/X-3 CMYK via Ghostscript
import json, os, subprocess, sys
import pymupdf, pikepdf

W = os.path.dirname(os.path.abspath(__file__)) + '/..'
C = json.load(open(f'{W}/build/content.json'))
plan = json.load(open(f'{W}/html/plan.json'))
raw_s, raw_p, out_s, out_p = sys.argv[1:5]
MM = 72 / 25.4
TITLE = C['meta']['title']

def toc():
    t = [[1, 'الغلاف', 1], [1, 'عن هذا الإصدار', 2], [1, 'الفهرس البصري', 3], [1, 'الجزء 01 — الأسس النظرية', plan.index('part1') + 1]]
    t += [[2, x['ar'], plan.index(x['key']) + 1] for x in C['theory1']]
    for s in C['sections']:
        t.append([1, f'القسم {s["n"]:02d} — {s["ar"]}', plan.index(f'sec{s["n"]}') + 1])
        t += [[2, f'{c["num"]} {c["ar"]}', plan.index('cat' + c['num']) + 1] for c in C['categories'] if c['section'] == s['n']]
    t.append([1, 'الجزء 02 — دراسات الهوية', plan.index('part2') + 1])
    for st in C['studies']:
        t.append([2, st['full'], plan.index('study_' + st['key']) + 1]); t.append([2, f'{st["ar"]} — التطبيقات', plan.index('apps_' + st['key']) + 1])
    t.append([1, 'الجزء 03 — الإنتاج والتسليم', plan.index('part3') + 1])
    t += [[2, x['ar'], plan.index(x['key']) + 1] for x in C['theory2']]
    t += [[1, 'المصطلحات', plan.index('glossary') + 1], [1, 'المراجع', plan.index('refs') + 1], [1, 'الغلاف الخلفي', 84]]
    return t

META = dict(title=TITLE, subject=C['meta']['tagline'], keywords='logo, brand identity, visual identity, 3D, Arabic', creator='HTML/CSS + three.js', producer='', author='')

# ---------- screen ----------
d = pymupdf.open(raw_s)
d.set_metadata(META); d.set_toc(toc())
d.set_pagelayout('TwoPageRight'); d.set_pagemode('UseOutlines'); d.xref_set_key(d.pdf_catalog(), 'ViewerPreferences', '<</Direction/R2L/DisplayDocTitle true>>')
d.save(out_s, garbage=4, deflate=True)
print('screen', len(d), os.path.getsize(out_s) // 1024, 'KB')

# ---------- print ----------
SLUG, BLEED = 12, 3
PW, PH = 216 + 2 * SLUG, 303 + 2 * SLUG
src = pymupdf.open(raw_p); dst = pymupdf.open()
for i in range(len(src)):
    pg = dst.new_page(width=PW * MM, height=PH * MM)
    pg.show_pdf_page(pymupdf.Rect(SLUG * MM, SLUG * MM, (SLUG + 216) * MM, (SLUG + 303) * MM), src, i)
    pg.insert_text(((SLUG + BLEED) * MM, (SLUG - 6.2) * MM), f'LOGO DESIGN ENCYCLOPEDIA  |  A4 210x297 mm + 3 mm bleed  |  p. {i+1:02d}/84  |  {plan[i]}', fontsize=5.5, fontname='helv', color=(0, 0, 0))
tmp = out_p + '.rgb.pdf'; dst.set_metadata(META); dst.save(tmp, garbage=4, deflate=True)

# PDF/X-3 definition with the CMYK profile shipped with Ghostscript
gsdir = subprocess.run(['gs', '--version'], capture_output=True, text=True).stdout.strip()
icc = f'/usr/share/ghostscript/{gsdir}/iccprofiles/default_cmyk.icc'
pdfx = out_p + '.pdfx.ps'
open(pdfx, 'w').write(f'''%!
[/_objdef {{icc_PDFX}} /type /stream /OBJ pdfmark
[{{icc_PDFX}} << /N 4 >> /PUT pdfmark
[{{icc_PDFX}} ({icc}) (r) file /PUT pdfmark
[/_objdef {{OutputIntent_PDFX}} /type /dict /OBJ pdfmark
[{{OutputIntent_PDFX}} << /Type /OutputIntent /S /GTS_PDFX /OutputCondition (Commercial and specialty offset printing) /Info (Artifex CMYK SWOP Profile) /OutputConditionIdentifier (CGATS TR 001) /RegistryName (http://www.color.org) /DestOutputProfile {{icc_PDFX}} >> /PUT pdfmark
[{{Catalog}} << /OutputIntents [ {{OutputIntent_PDFX}} ] >> /PUT pdfmark
''')
cmyk = out_p + '.cmyk.pdf'
r = subprocess.run(['gs', '-q', '-dNOPAUSE', '-dBATCH', '-dSAFER', '--permit-file-read=' + icc, '-sDEVICE=pdfwrite', '-dCompatibilityLevel=1.6',
                    '-sColorConversionStrategy=CMYK', '-sProcessColorModel=DeviceCMYK', '-dAutoRotatePages=/None', '-dDownsampleColorImages=false',
                    '-dDownsampleGrayImages=false', '-dEncodeColorImages=true', '-dAutoFilterColorImages=false', '-dColorImageFilter=/DCTEncode', '-dJPEGQ=92',
                    '-dEmbedAllFonts=true', '-dSubsetFonts=true', f'-sOutputFile={cmyk}', tmp], capture_output=True, text=True)
if r.returncode: print(r.stdout[:3000], r.stderr[:3000]); sys.exit(1)

# crop marks in registration colour + page boxes
pdf = pikepdf.open(cmyk)
# output intent (CMYK profile the separation was made with)
iccs = pikepdf.Stream(pdf, open(icc, 'rb').read()); iccs.N = 4
pdf.Root.OutputIntents = pikepdf.Array([pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.OutputIntent, S=pikepdf.Name.GTS_PDFX,
    OutputCondition='Commercial offset printing (generic SWOP)', OutputConditionIdentifier='CGATS TR 001', RegistryName='http://www.color.org',
    Info='Artifex CMYK SWOP Profile', DestOutputProfile=pdf.make_indirect(iccs)))])
tx, ty, tw, th = (SLUG + BLEED) * MM, (SLUG + BLEED) * MM, 210 * MM, 297 * MM
off, ln = (BLEED + 0.5) * MM, 6 * MM
ops = ['q', '1 1 1 1 K', '0.25 w']
for x, sx in ((tx, -1), (tx + tw, 1)):
    for y, sy in ((ty, -1), (ty + th, 1)):
        ops += [f'{x + sx * off:.3f} {y:.3f} m {x + sx * (off + ln):.3f} {y:.3f} l S', f'{x:.3f} {y + sy * off:.3f} m {x:.3f} {y + sy * (off + ln):.3f} l S']
ops.append('Q')
marks = ('\n'.join(ops)).encode()
for p in pdf.pages:
    p.contents_add(pikepdf.Stream(pdf, marks), prepend=False)
    p.obj.TrimBox = pikepdf.Array([tx, ty, tx + tw, ty + th])
    p.obj.BleedBox = pikepdf.Array([SLUG * MM, SLUG * MM, (SLUG + 216) * MM, (SLUG + 303) * MM])
    p.obj.ArtBox = p.obj.TrimBox
with pdf.open_metadata() as m:
    m['dc:title'] = TITLE
pdf.docinfo['/Title'] = TITLE
pdf.save(out_p, compress_streams=True)
for f in (tmp, pdfx, cmyk): os.remove(f)
print('print', len(pdf.pages), os.path.getsize(out_p) // 1024, 'KB')
