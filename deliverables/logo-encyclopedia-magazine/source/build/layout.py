# Builds the 84-page A4 magazine as HTML (screen + print/bleed variants) and its image assets.
import json, os, html, sys
from PIL import Image

W = os.path.dirname(os.path.abspath(__file__)) + '/..'
C = json.load(open(f'{W}/build/content.json'))
OUT = f'{W}/html'
os.makedirs(OUT, exist_ok=True)
E = html.escape

INK, PAPER = '#121316', '#F4F2ED'
SEC = {
    1: dict(bg='#2E3BFF', fg='#FFFFFF', ac='#D4FF3A', soft='#E8EAFF', dk='#1A23B8'),
    2: dict(bg='#FF5B37', fg='#121316', ac='#FFFFFF', soft='#FFE8E1', dk='#C23A1C'),
    3: dict(bg='#0F1E1B', fg='#F4EAD3', ac='#F2C56C', soft='#F1EBDD', dk='#8A6A2E'),
    4: dict(bg='#00A47C', fg='#0B1512', ac='#FFD23F', soft='#DDF4EC', dk='#00755A'),
    5: dict(bg='#130F2B', fg='#FFFFFF', ac='#FF3D8B', soft='#ECE8FF', dk='#6B4BEA'),
    6: dict(bg='#D4FF3A', fg='#121316', ac='#2E3BFF', soft='#F2FFC9', dk='#2E3BFF'),
}
CAT_STAGE = {'44': dict(bg='#E3E7E8', fg='#121316', ac='#8E6BFF', soft='#EEF0F1', dk='#6B4BEA')}
TH = {  # theory chapter colours
    't1': ('#2E3BFF', '#FFFFFF', '#D4FF3A'), 't2': ('#FF5B37', '#121316', '#FFFFFF'), 't3': ('#D4FF3A', '#121316', '#2E3BFF'),
    't4': ('#E6E1D6', '#121316', '#FF5B37'), 't5': ('#121316', '#FFFFFF', '#FF5B37'), 't6': ('#62EFD0', '#121316', '#2E3BFF'),
    't7': ('#2E3BFF', '#FFFFFF', '#D4FF3A'), 't8': ('#FF5B37', '#121316', '#FFFFFF'), 't9': ('#130F2B', '#FFFFFF', '#FF3D8B'), 't10': ('#D4FF3A', '#121316', '#2E3BFF'),
}

# ---------------- image assets ----------------
ASSETS = {}
def src(name):
    for p in (f'{W}/renders/hi/{name}.png', f'{W}/renders/{name}.png'):
        if os.path.exists(p): return p
    raise FileNotFoundError(name)
def img(name, bg, wmm):
    """Render composited onto a flat stage colour -> JPEG asset."""
    key = f'{name}_{bg.strip("#").lower()}'
    ASSETS[key] = max(ASSETS.get(key, (0,))[0], wmm), name, bg, 'jpg'
    return f'@A@/{key}.jpg'
def cut(name, wmm):
    key = f'{name}_cut'
    ASSETS[key] = max(ASSETS.get(key, (0,))[0], wmm), name, None, 'png'
    return f'@A@/{key}.png'
def build_assets(mode):
    d = f'{OUT}/assets_{mode}'; os.makedirs(d, exist_ok=True)
    dpi = 300 if mode == 'p' else 150
    for key, (wmm, name, bg, ext) in ASSETS.items():
        out = f'{d}/{key}.{ext}'
        if os.path.exists(out): continue
        im = Image.open(src(name)).convert('RGBA')
        tw = min(im.width, int(wmm / 25.4 * dpi))
        if tw < im.width: im = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
        if ext == 'jpg':
            base = Image.new('RGBA', im.size, bg); base.alpha_composite(im)
            base.convert('RGB').save(out, quality=90 if mode == 'p' else 84, optimize=True, progressive=True)
        else:
            im.save(out, optimize=True)

# ---------------- helpers ----------------
def box(x, y, w, h, bl=''):
    """Absolute box in trim coordinates (mm); bl = edges that bleed (t,l,r,b)."""
    s = []
    L = f'calc({x}mm - var(--b))' if 'l' in bl else f'{x}mm'
    T = f'calc({y}mm - var(--b))' if 't' in bl else f'{y}mm'
    ew = (1 if 'l' in bl else 0) + (1 if 'r' in bl else 0)
    eh = (1 if 't' in bl else 0) + (1 if 'b' in bl else 0)
    Wd = f'calc({w}mm + {ew} * var(--b))' if ew else f'{w}mm'
    Hd = f'calc({h}mm + {eh} * var(--b))' if eh else f'{h}mm'
    return f'left:{L};top:{T};width:{Wd};height:{Hd};'
def T(text, cls, style='', tag='div'):
    return f'<{tag} class="t {cls}" style="{style}">{E(text)}</{tag}>'
def I(path, x, y, w, h, extra='', cls=''):
    return f'<img class="im {cls}" src="{path}" style="{box(x, y, w, h)}{extra}">'
def R(x, y, w, h, color, bl='', extra=''):
    return f'<div class="sh" style="{box(x, y, w, h, bl)}background:{color};{extra}"></div>'
def LNK(x, y, w, h, target):
    return f'<a class="lnk" href="#p-{target}" style="position:absolute;{box(x, y, w, h)}"></a>'
def folio(n, fg, op=0.75):
    return (T(f'{n:02d}', 'unb9', f'position:absolute;left:14mm;top:283mm;font-size:10pt;color:{fg};')
            + T(C['meta']['footer'], 'alx6', f'position:absolute;right:14mm;top:284mm;font-size:7pt;color:{fg};opacity:{op};'))
PAGES = []
def page(inner, bg=PAPER, name=''):
    PAGES.append((name, f'<section class="page" id="p-{name}" data-name="{name}"><div class="trim">{R(0, 0, 210, 297, bg, "tlrb")}{inner}</div></section>'))

# ---------------- page plan ----------------
cats = C['categories']; secs = C['sections']
plan = ['cover', 'about', 'index1', 'index2', 'part1'] + [t['key'] for t in C['theory1']]
for s in secs:
    plan.append(f'sec{s["n"]}')
    plan += [f'cat{c["num"]}' for c in cats if c['section'] == s['n']]
plan.append('part2')
for st in C['studies']: plan += [f'study_{st["key"]}', f'apps_{st["key"]}']
plan.append('part3'); plan += [t['key'] for t in C['theory2']]
plan += ['glossary', 'refs', 'back']
PN = {k: i + 1 for i, k in enumerate(plan)}
assert len(plan) == 84, len(plan)

# ---------------- templates ----------------
def p_cover():
    m = C['meta']; bg = '#2E3BFF'
    h = ''
    h += T(m['en'], 'unb9', 'position:absolute;left:14mm;top:13mm;width:182mm;font-size:15.2pt;color:#fff;text-align:center;letter-spacing:.02em;white-space:nowrap;direction:ltr;')
    h += R(14, 24, 182, 0.5, '#ffffff', extra='opacity:.6;')
    h += T(m['kicker'], 'alx6', 'position:absolute;right:14mm;top:26.5mm;font-size:8.5pt;color:#fff;')
    h += T('EDU EDITION • 2026', 'unb4', 'position:absolute;left:14mm;top:27mm;font-size:6.5pt;color:#D4FF3A;letter-spacing:.14em;direction:ltr;')
    h += I(cut('num50', 172), -8, 120, 172, 122.9)
    h += I(cut('c39', 66), 142, 112, 66, 49.5)
    h += I(cut('c43', 52), 152, 176, 52, 39)
    h += I(cut('c40', 44), 74, 236, 44, 33)
    tl = m['title_lines']
    h += T(tl[0], 'alx9', 'position:absolute;right:14mm;top:38mm;font-size:44pt;line-height:1.2;color:#fff;')
    h += T(tl[1], 'alx9', 'position:absolute;right:14mm;top:60mm;font-size:52pt;line-height:1.2;color:#fff;white-space:nowrap;')
    h += T(tl[2], 'alx9', 'position:absolute;right:14mm;top:85mm;font-size:41pt;line-height:1.2;color:#D4FF3A;white-space:nowrap;')
    items = [x.strip() for x in m['tagline'].split('•')]
    for i, it in enumerate(items):
        y = 236 + i * 11
        h += R(196 - 3, y + 2.6, 3, 3, '#D4FF3A', extra='border-radius:50%;')
        h += T(it, 'alx8', f'position:absolute;right:19mm;top:{y}mm;font-size:12pt;color:#fff;')
    h += R(14, 275.5, 182, 0.4, '#ffffff', extra='opacity:.5;')
    h += T(m['dedication'], 'plex5', 'position:absolute;right:14mm;top:278mm;font-size:8.5pt;color:#fff;')
    h += T('THE LOGO ISSUE', 'unb7', 'position:absolute;left:14mm;top:278.6mm;font-size:7pt;color:#fff;letter-spacing:.18em;direction:ltr;')
    page(h, bg, 'cover')

def p_about():
    a = C['about']; h = ''
    h += R(0, 0, 210, 136, '#E8E3D8', 'tlr')
    h += I(img('about', '#E8E3D8', 200), 5, 6, 200, 128.6)
    h += T(a['label'], 'alx8 chip', f'position:absolute;right:14mm;top:12mm;font-size:8pt;color:#fff;background:{INK};')
    h += T(a['en'], 'unb7', 'position:absolute;left:14mm;top:12.5mm;font-size:7pt;letter-spacing:.16em;color:#121316;direction:ltr;')
    h += T(a['ar'], 'alx9', 'position:absolute;right:14mm;top:144mm;width:182mm;font-size:34pt;line-height:1.25;color:#121316;')
    h += T(a['lede'], 'plex5', 'position:absolute;right:14mm;top:166mm;width:182mm;font-size:12.5pt;line-height:1.75;color:#121316;')
    for i, (t, d) in enumerate(a['boxes']):
        col, row = i % 2, i // 2
        x = 107 if col == 0 else 14; y = 200 + row * 40
        h += R(x, y, 89, 36, '#FFFFFF', extra='border-radius:3.5mm;')
        h += T(f'0{i+1}', 'unb9', f'position:absolute;left:{x+4}mm;top:{y+3.5}mm;font-size:16pt;color:#2E3BFF;')
        h += T(t, 'alx8', f'position:absolute;right:{210-x-89+5}mm;top:{y+5}mm;width:62mm;font-size:11.5pt;color:#121316;')
        h += T(d, 'plex4', f'position:absolute;right:{210-x-89+5}mm;top:{y+14}mm;width:79mm;font-size:9.4pt;line-height:1.65;color:#2b2d33;')
    h += folio(2, INK)
    page(h, PAPER, 'about')

def p_index(part):
    h = ''; lo = 0 if part == 1 else 25
    h += T('الفهرس البصري', 'alx9', 'position:absolute;right:14mm;top:13mm;font-size:30pt;color:#121316;')
    h += T(f'VISUAL INDEX  {lo+1:02d}—{lo+25:02d}', 'unb7', 'position:absolute;left:14mm;top:19mm;font-size:8pt;letter-spacing:.12em;color:#121316;direction:ltr;')
    h += T('50 تصنيفاً في ست عائلات بصرية؛ اللون يدل على القسم، والرقم الصغير على الصفحة.', 'plex5', 'position:absolute;right:14mm;top:30mm;width:182mm;font-size:9.5pt;color:#4a4c52;')
    tw, th, gx, gy = 34.4, 45.4, 2.5, 2.4
    for k, c in enumerate(cats[lo:lo + 25]):
        s = CAT_STAGE.get(c['num'], SEC[c['section']])
        col, row = k % 5, k // 5
        x = 196 - (col + 1) * tw - col * gx; y = 40 + row * (th + gy)
        h += R(x, y, tw, th, s['bg'], extra='border-radius:2.5mm;') + LNK(x, y, tw, th, 'cat' + c['num'])
        h += I(img(c['num'] and f'c{c["num"]}', s['bg'], tw), x, y + 1.5, tw, tw * 0.75)
        h += T(c['num'], 'unb9', f'position:absolute;right:{210-x-tw+2.4}mm;top:{y+2}mm;font-size:8pt;color:{s["fg"]};')
        h += T(f'ص {PN["cat"+c["num"]]}', 'plex5', f'position:absolute;left:{x+2.4}mm;top:{y+2.2}mm;font-size:6pt;color:{s["fg"]};opacity:.8;')
        h += T(c['ar'], 'alx8', f'position:absolute;right:{210-x-tw+2.4}mm;top:{y+28.5}mm;width:{tw-4.8}mm;font-size:7.6pt;line-height:1.3;color:{s["fg"]};')
        h += T(c['en'], 'unb4', f'position:absolute;right:{210-x-tw+2.4}mm;top:{y+39.2}mm;width:{tw-4.8}mm;font-size:4.6pt;line-height:1.25;color:{s["fg"]};opacity:.85;direction:ltr;text-align:right;')
    if part == 2:
        h += T(C['index_note'], 'plex5', 'position:absolute;right:14mm;top:280mm;width:120mm;font-size:7.5pt;color:#4a4c52;')
    h += folio(PN[f'index{part}'], INK) if part == 1 else T(f'{PN["index2"]:02d}', 'unb9', 'position:absolute;left:14mm;top:283mm;font-size:10pt;color:#121316;')
    page(h, PAPER, f'index{part}')

PARTS = {
    'part1': dict(n='01', ar='الأسس النظرية', en='FOUNDATIONS', word='w_theory', bg='#121316', fg='#FFFFFF', ac='#D4FF3A',
                  lede='ستة فصول تمهّد للتصنيفات: المفاهيم، والتاريخ، والبحث، والشبكة، واللون والخط، ومعايير التقييم.', ch=C['theory1']),
    'part2': dict(n='02', ar='دراسات الهوية', en='IDENTITY STUDIES', word='w_studies', bg='#F1EDE4', fg='#121316', ac='#FF5B37',
                  lede='أربع هويات تعليمية خيالية تطبّق المبادئ: الموجز، والفكرة البصرية، وقواعد الاستخدام، ثم التطبيقات.', ch=None),
    'part3': dict(n='03', ar='الإنتاج والتسليم', en='PRODUCTION & DELIVERY', word='w_delivery', bg='#2E3BFF', fg='#FFFFFF', ac='#D4FF3A',
                  lede='من ملفات المصدر إلى دليل الهوية، ثم الحقوق والمسؤولية، وأخيراً مشروع تطبيقي متكامل.', ch=C['theory2']),
}
def p_part(k):
    P = PARTS[k]; h = ''
    h += T(f'PART {P["n"]}', 'unb9', f'position:absolute;left:14mm;top:14mm;font-size:9pt;letter-spacing:.2em;color:{P["ac"]};direction:ltr;')
    h += T(f'الجزء {P["n"]}', 'alx8', f'position:absolute;right:14mm;top:13.5mm;font-size:10pt;color:{P["fg"]};')
    h += T(P['n'], 'unb9 outline', f'position:absolute;left:10mm;top:22mm;font-size:150pt;line-height:1;color:transparent;-webkit-text-stroke:1.2pt {P["fg"]};opacity:.35;')
    h += I(cut(P['word'], 200), 5, 58, 200, 114.3)
    h += T(P['ar'], 'alx9', f'position:absolute;right:14mm;top:176mm;width:182mm;font-size:46pt;line-height:1.2;color:{P["fg"]};')
    h += T(P['en'], 'unb7', f'position:absolute;right:14mm;top:198mm;font-size:9pt;letter-spacing:.16em;color:{P["ac"]};direction:ltr;')
    h += T(P['lede'], 'plex5', f'position:absolute;right:14mm;top:207mm;width:150mm;font-size:12pt;line-height:1.7;color:{P["fg"]};')
    rows = []
    if P['ch']:
        rows = [(f'{i+1:02d}', t['ar'], t['en'], PN[t['key']], t['key']) for i, t in enumerate(P['ch'])]
    else:
        rows = [(f'{i+1:02d}', st['full'], st['en'], PN['study_' + st['key']], 'study_' + st['key']) for i, st in enumerate(C['studies'])]
    for i, (n, ar, en, pg, tg) in enumerate(rows):
        col, row = i % 2, i // 2; x = 107 if col == 0 else 14; y = 229 + row * 15
        h += R(x, y, 89, 0.3, P['fg'], extra='opacity:.35;') + LNK(x, y, 89, 14, tg)
        h += T(n, 'unb9', f'position:absolute;right:{210-x-89}mm;top:{y+2.4}mm;font-size:8pt;color:{P["ac"]};')
        h += T(ar, 'alx8', f'position:absolute;right:{210-x-89+9}mm;top:{y+1.8}mm;width:70mm;font-size:9.5pt;color:{P["fg"]};white-space:nowrap;')
        h += T(en, 'unb4', f'position:absolute;right:{210-x-89+9}mm;top:{y+8.3}mm;font-size:5pt;letter-spacing:.08em;color:{P["fg"]};opacity:.7;direction:ltr;')
        h += T(f'{pg:02d}', 'unb7', f'position:absolute;left:{x}mm;top:{y+2.6}mm;font-size:7.5pt;color:{P["fg"]};')
    h += folio(PN[k], P['fg'])
    page(h, P['bg'], k)

def items_grid(items, y0, fg, ac, txt, colw=88, rowh=None, size=9.8):
    h = ''
    for i, (t, d) in enumerate(items):
        col, row = i % 2, i // 2; x = 108 if col == 0 else 14; y = y0 + row * (rowh or 52)
        h += R(x, y, colw, 0.5, fg, extra='opacity:.9;')
        h += T(f'{i+1:02d}', 'unb9', f'position:absolute;right:{210-x-colw}mm;top:{y+3.5}mm;font-size:10pt;color:{ac};')
        h += T(t, 'alx8', f'position:absolute;right:{210-x-colw+10}mm;top:{y+3}mm;width:{colw-10}mm;font-size:12pt;line-height:1.35;color:{fg};')
        h += T(d, 'plex4', f'position:absolute;right:{210-x-colw}mm;top:{y+13}mm;width:{colw}mm;font-size:{size}pt;line-height:1.72;color:{txt};')
    return h

def p_theory(t, part_label, idx):
    bg, fg, ac = TH[t['key']]; h = ''
    h += R(0, 0, 210, 128, bg, 'tlr')
    h += I(img(t['key'], bg, 116), 2, 8, 116, 99.7)
    h += T(f'{part_label} • {idx:02d}', 'alx6', f'position:absolute;right:14mm;top:14mm;font-size:8pt;color:{fg};opacity:.85;')
    h += T(f'{idx:02d}', 'unb9', f'position:absolute;right:14mm;top:22mm;font-size:58pt;line-height:1;color:{ac};')
    h += T(t['ar'], 'alx9', f'position:absolute;right:14mm;top:58mm;width:84mm;font-size:25pt;line-height:1.28;color:{fg};')
    h += T(t['en'], 'unb7', f'position:absolute;right:14mm;top:112mm;width:84mm;font-size:7pt;letter-spacing:.14em;color:{fg};opacity:.85;direction:ltr;text-align:right;')
    hasbox = any(k in t for k in ('box', 'swatches', 'checklist', 'files', 'ref', 'questions'))
    h += items_grid(t['items'], 136, INK, '#2E3BFF' if bg != '#2E3BFF' else '#FF5B37', '#2b2d33', rowh=54 if hasbox else 66, size=9.6 if hasbox else 10.4)
    yb = 246
    if 'box' in t:
        b = t['box']; h += R(14, yb, 182, 32, '#FFFFFF', extra='border-radius:3mm;border:0.4mm dashed #9a9ca3;')
        h += T(b['title'], 'alx8', f'position:absolute;right:19mm;top:{yb+4}mm;font-size:10pt;color:#FF5B37;')
        for i, l in enumerate(b['lines']): h += T(l, 'plex5', f'position:absolute;right:19mm;top:{yb+11+i*6.4}mm;width:172mm;font-size:9pt;color:#121316;')
    if 'swatches' in t:
        for i, c in enumerate(t['swatches']):
            x = 196 - (i + 1) * 34.4 - i * 2.5 + 2.5
            h += R(x, yb, 34.4, 22, c, extra='border-radius:2.5mm;' + ('border:0.3mm solid #cfcac0;' if c.upper() == '#F4F1E8' else ''))
            h += T(c.upper(), 'unb7', f'position:absolute;left:{x}mm;top:{yb+24}mm;width:34.4mm;text-align:center;font-size:6.5pt;color:#121316;direction:ltr;')
    if 'checklist' in t:
        cl = t['checklist']; h += R(14, yb, 182, 32, INK, extra='border-radius:3mm;')
        h += T(cl['title'], 'alx8', f'position:absolute;right:20mm;top:{yb+5}mm;font-size:11pt;color:#62EFD0;')
        for i, r in enumerate(cl['rows']):
            x = 150 - i * 36
            h += R(x + 22, yb + 17.4, 5, 5, '#62EFD0', extra='border-radius:1.2mm;')
            h += T(r, 'alx6', f'position:absolute;right:{210-x-20.5}mm;top:{yb+17}mm;font-size:9.5pt;color:#fff;')
    if 'files' in t:
        h += R(14, yb, 182, 34, INK, extra='border-radius:3mm;')
        for i, f in enumerate(t['files']):
            col, row = i % 3, i // 3; x = 138 - col * 60; y = yb + 4 + row * 9.5
            h += T(f, 'unb4 chip', f'position:absolute;left:{x}mm;top:{y}mm;font-size:6.6pt;color:#121316;background:#D4FF3A;direction:ltr;')
    if 'ref' in t:
        r = t['ref']; h += R(14, yb, 182, 30, '#130F2B', extra='border-radius:3mm;')
        h += T(r['title'], 'alx8', f'position:absolute;right:20mm;top:{yb+6}mm;font-size:11pt;color:#FF3D8B;')
        h += T(r['url'], 'unb4', f'position:absolute;right:20mm;top:{yb+17}mm;font-size:8pt;color:#fff;direction:ltr;')
    if 'questions' in t:
        q = t['questions']; h += R(14, yb - 2, 182, 36, '#121316', extra='border-radius:3mm;')
        h += T(q['title'], 'alx8', f'position:absolute;right:19mm;top:{yb+2}mm;font-size:10pt;color:#D4FF3A;')
        h += T(q['text'], 'plex4', f'position:absolute;right:19mm;top:{yb+9.5}mm;width:96mm;font-size:8.4pt;line-height:1.6;color:#fff;')
        for i, (lab, sc) in enumerate(t['scores']):
            y = yb + 2.5 + i * 6.2
            h += T(lab, 'alx6', f'position:absolute;right:{210-80}mm;top:{y}mm;width:24mm;font-size:7.5pt;color:#fff;')
            h += R(22, y + 1.6, 34, 2.2, '#3a3c44', extra='border-radius:1mm;')
            h += R(22 + 34 * (1 - sc / 20), y + 1.6, 34 * sc / 20, 2.2, '#D4FF3A', extra='border-radius:1mm;')
            h += T(str(sc), 'unb7', f'position:absolute;left:16mm;top:{y+0.6}mm;font-size:6.5pt;color:#fff;')
    h += folio(PN[t['key']], INK)
    page(h, PAPER, t['key'])

def p_section(s):
    S = SEC[s['n']]; h = ''
    lst = [c for c in cats if c['section'] == s['n']]
    h += T(f'SECTION {s["n"]:02d}', 'unb9', f'position:absolute;left:14mm;top:14mm;font-size:9pt;letter-spacing:.2em;color:{S["ac"]};direction:ltr;')
    h += T(f'القسم {s["n"]:02d} • {len(lst)} تصنيفات', 'alx8', f'position:absolute;right:14mm;top:13.5mm;font-size:10pt;color:{S["fg"]};')
    h += I(img(f'num0{s["n"]}', S['bg'], 172), 19, 22, 172, 122.9)
    h += ('<div class="flow" style="position:absolute;right:14mm;top:146mm;width:182mm;">'
          + T(s['ar'], 'alx9', f'font-size:38pt;line-height:1.18;color:{S["fg"]};')
          + T(s['en'], 'unb7', f'margin-top:1.5mm;font-size:9pt;letter-spacing:.16em;color:{S["ac"]};direction:ltr;text-align:right;')
          + T(s['lede'], 'plex5', f'margin-top:2.5mm;width:165mm;font-size:11.5pt;line-height:1.65;color:{S["fg"]};') + '</div>')
    n = len(lst); per = (n + 1) // 2 if n > 6 else n; rh = 11.2 if n > 6 else 12
    for i, c in enumerate(lst):
        col, row = (i // per, i % per) if n > 6 else (0, i)
        cw = 89 if n > 6 else 182
        x = (107 if col == 0 else 14) if n > 6 else 14; y = 208 + row * rh
        h += R(x, y, cw, 0.3, S['fg'], extra='opacity:.4;') + LNK(x, y, cw, rh, 'cat' + c['num'])
        h += T(c['num'], 'unb9', f'position:absolute;right:{210-x-cw}mm;top:{y+2.6}mm;font-size:8pt;color:{S["ac"]};')
        h += T(c['ar'], 'alx8', f'position:absolute;right:{210-x-cw+9}mm;top:{y+2}mm;font-size:9.5pt;color:{S["fg"]};white-space:nowrap;')
        h += T(c['en'], 'unb4', f'position:absolute;left:{x+10}mm;top:{y+3.4}mm;font-size:5.4pt;color:{S["fg"]};opacity:.75;direction:ltr;white-space:nowrap;')
        h += T(f'{PN["cat"+c["num"]]:02d}', 'unb7', f'position:absolute;left:{x}mm;top:{y+3}mm;font-size:7pt;color:{S["fg"]};')
    h += folio(PN[f'sec{s["n"]}'], S['fg'])
    page(h, S['bg'], f'sec{s["n"]}')

LB = C['labels']
def p_cat(c):
    S = CAT_STAGE.get(c['num'], SEC[c['section']]); s = secs[c['section'] - 1]; h = ''
    pn = PN['cat' + c['num']]; key = f'c{c["num"]}'
    chip = f'{s["n"]:02d} • {s["ar"]}'
    glow = 'filter:drop-shadow(0 0 4mm rgba(255,78,175,.55)) drop-shadow(0 0 7mm rgba(89,244,233,.35));' if c['num'] == '37' else ''
    if int(c['num']) % 2 == 1:   # Template A: stage on top, paper below, dark exercise band
        h += R(0, 0, 210, 160, S['bg'], 'tlr')
        h += I(img(key, S['bg'], 200), 5, 9, 200, 150, glow)
        h += T(c['num'], 'unb9 outline', f'position:absolute;left:11mm;top:8mm;font-size:96pt;line-height:1;color:transparent;-webkit-text-stroke:1.1pt {S["fg"]};')
        h += T(chip, 'alx8 chip', f'position:absolute;right:14mm;top:12mm;font-size:7.5pt;color:{S["bg"]};background:{S["fg"]};')
        h += T(LB['fig'], 'plex5', f'position:absolute;right:14mm;top:151mm;font-size:6.5pt;color:{S["fg"]};opacity:.7;')
        h += T(c['ar'], 'alx9', 'position:absolute;right:14mm;top:166mm;width:182mm;font-size:29pt;line-height:1.25;color:#121316;')
        h += T(c['en'].upper(), 'unb7', f'position:absolute;right:14mm;top:182.5mm;font-size:7.5pt;letter-spacing:.12em;color:{S["dk"]};direction:ltr;')
        h += T(c['desc'], 'plex5', 'position:absolute;right:14mm;top:190mm;width:182mm;font-size:11.2pt;line-height:1.72;color:#121316;')
        for i, f in enumerate(['where', 'how', 'mistakes', 'examples']):
            col, row = i % 2, i // 2; x = 107.5 if col == 0 else 14; y = 213 + row * 23.5
            h += R(x, y, 88.5, 21.5, '#FFFFFF', extra='border-radius:3mm;')
            h += R(x + 88.5 - 6.5, y + 4.6, 2.6, 2.6, S['bg'] if S['bg'] not in ('#D4FF3A', '#E3E7E8') else S['dk'], extra='border-radius:50%;')
            h += T(LB[f], 'alx8', f'position:absolute;right:{210-x-88.5+8.5}mm;top:{y+3}mm;font-size:8.6pt;color:#121316;')
            h += T(c[f], 'plex4', f'position:absolute;right:{210-x-88.5+4}mm;top:{y+9.2}mm;width:80.5mm;font-size:8.6pt;line-height:1.6;color:#33353b;')
        h += R(0, 262, 210, 35, INK, 'lrb')
        h += T(LB['ex'], 'alx8 chip', f'position:absolute;right:14mm;top:267.5mm;font-size:8pt;color:#121316;background:{S["ac"] if S["ac"] != "#FFFFFF" else "#D4FF3A"};')
        h += T(c['ex'], 'plex5', 'position:absolute;right:42mm;top:267mm;width:154mm;font-size:10.5pt;line-height:1.6;color:#fff;')
        h += folio(pn, '#FFFFFF', 0.6)
        page(h, PAPER, f'cat{c["num"]}')
    else:                         # Template B: full stage colour with floating paper card
        h += I(img(key, S['bg'], 200), 5, 12, 200, 150, glow)
        h += T(c['num'], 'unb9', f'position:absolute;left:11mm;top:8mm;font-size:96pt;line-height:1;color:{S["ac"]};')
        h += T(chip, 'alx8 chip', f'position:absolute;right:14mm;top:12mm;font-size:7.5pt;color:{S["bg"]};background:{S["fg"]};')
        h += T(c['ar'], 'alx9', f'position:absolute;right:14mm;top:156mm;width:182mm;font-size:29pt;line-height:1.25;color:{S["fg"]};')
        h += T(c['en'].upper(), 'unb7', f'position:absolute;right:14mm;top:172.5mm;font-size:7.5pt;letter-spacing:.12em;color:{S["fg"]};opacity:.8;direction:ltr;')
        h += R(10, 181, 190, 99, PAPER, extra='border-radius:5mm;')
        h += T(c['desc'], 'plex5', 'position:absolute;right:16mm;top:186mm;width:178mm;font-size:11pt;line-height:1.7;color:#121316;')
        for i, f in enumerate(['where', 'how', 'mistakes', 'examples']):
            col, row = i % 2, i // 2; x = 106 if col == 0 else 16; y = 207 + row * 24
            h += R(x, y, 88, 0.4, '#121316', extra='opacity:.85;')
            h += T(LB[f], 'alx8', f'position:absolute;right:{210-x-88}mm;top:{y+2.6}mm;font-size:8.6pt;color:{S["dk"]};')
            h += T(c[f], 'plex4', f'position:absolute;right:{210-x-88}mm;top:{y+8.6}mm;width:86mm;font-size:8.6pt;line-height:1.6;color:#33353b;')
        h += R(16, 256, 178, 19, S['soft'], extra='border-radius:3mm;')
        h += T(LB['ex'], 'alx8 chip', f'position:absolute;right:20mm;top:260.5mm;font-size:8pt;color:{"#fff" if S["bg"] not in ("#D4FF3A",) else "#121316"};background:{S["bg"] if S["bg"] not in ("#E3E7E8",) else "#6B4BEA"};')
        h += T(c['ex'], 'plex5', 'position:absolute;right:47mm;top:260mm;width:143mm;font-size:10pt;line-height:1.55;color:#121316;')
        h += folio(pn, S['fg'])
        page(h, S['bg'], f'cat{c["num"]}')

def p_study(i, st):
    dark, mid, acc, light = st['colors']; h = ''
    pk = f'study_{st["key"]}'
    h += I(img(f'brand_{st["key"]}', light, 210), 0, 4, 210, 157.5)
    h += T(f'دراسة هوية {i+1:02d}', 'alx8 chip', f'position:absolute;right:14mm;top:12mm;font-size:8pt;color:{light};background:{dark};')
    h += T('IDENTITY STUDY', 'unb7', f'position:absolute;left:14mm;top:12.5mm;font-size:7pt;letter-spacing:.18em;color:{dark};direction:ltr;')
    h += T(st['ar'], 'alx9', f'position:absolute;right:14mm;top:150mm;font-size:50pt;line-height:1.1;color:{dark};')
    h += T(st['full'], 'plex7', f'position:absolute;right:14mm;top:172mm;width:120mm;font-size:12pt;color:{dark};')
    h += T(st['en'], 'unb9', f'position:absolute;left:14mm;top:160mm;font-size:20pt;letter-spacing:.06em;color:{acc};direction:ltr;')
    for j, f in enumerate(['brief', 'persona', 'idea', 'rules']):
        col, row = j % 2, j // 2; x = 107.5 if col == 0 else 14; y = 182 + row * 36
        h += R(x, y, 88.5, 33, '#FFFFFF', extra=f'border-radius:3mm;')
        h += R(x + 88.5 - 1.6, y + 4, 1.6, 25, acc)
        h += T(LB[f], 'alx8', f'position:absolute;right:{210-x-88.5+5}mm;top:{y+3.5}mm;font-size:9pt;color:{dark};')
        h += T(st[f], 'plex4', f'position:absolute;right:{210-x-88.5+5}mm;top:{y+10}mm;width:79mm;font-size:8.8pt;line-height:1.6;color:#2b2d33;')
    for j, col in enumerate(st['colors']):
        x = 196 - (j + 1) * 12.5 - j * 2
        h += R(x, 257, 12.5, 12.5, col, extra='border-radius:50%;' + ('border:0.3mm solid #bdb8ae;' if col == light else ''))
        h += T(col.upper(), 'unb4', f'position:absolute;left:{x-2}mm;top:{271}mm;width:16.5mm;text-align:center;font-size:4.8pt;color:{dark};direction:ltr;')
    h += T(LB['font'], 'alx8', f'position:absolute;right:83mm;top:258mm;font-size:8pt;color:{dark};')
    h += T(C['fontnote'], 'plex4', f'position:absolute;right:83mm;top:264mm;width:113mm;font-size:7.6pt;line-height:1.55;color:#3a3c42;')
    h += folio(PN[pk], dark)
    page(h, light, pk)

def p_apps(i, st):
    dark, mid, acc, light = st['colors']; h = ''; A = C['apps_common']
    pk = f'apps_{st["key"]}'
    h += I(img(f'mock_{st["key"]}', light, 210), 0, 6, 210, 144.4)
    h += T('التطبيقات', 'alx8 chip', f'position:absolute;right:14mm;top:12mm;font-size:8pt;color:{light};background:{dark};')
    h += T(f'{st["en"]} — APPLICATIONS', 'unb7', f'position:absolute;left:14mm;top:12.5mm;font-size:7pt;letter-spacing:.14em;color:{dark};direction:ltr;')
    h += T(A['caption'], 'plex4', f'position:absolute;right:14mm;top:152mm;width:182mm;font-size:7.6pt;color:{dark};opacity:.75;')
    h += R(0, 162, 210, 135, dark, 'lrb')
    h += T(LB['expand'], 'alx9', f'position:absolute;right:14mm;top:170mm;font-size:24pt;color:{light};')
    h += T(st['expand'], 'plex5', f'position:absolute;right:14mm;top:184mm;width:182mm;font-size:10.8pt;line-height:1.7;color:{light};')
    for j, f in enumerate(['secondary', 'safe', 'type', 'test']):
        t, d = A[f]; col, row = j % 2, j // 2; x = 107.5 if col == 0 else 14; y = 206 + row * 36
        h += R(x, y, 88.5, 0.4, acc)
        h += T(t, 'alx8', f'position:absolute;right:{210-x-88.5}mm;top:{y+3}mm;font-size:9.6pt;color:{acc if acc.upper() not in ("#E5A93D",) else acc};')
        h += T(d, 'plex4', f'position:absolute;right:{210-x-88.5}mm;top:{y+10}mm;width:88.5mm;font-size:8.8pt;line-height:1.62;color:{light};opacity:.92;')
    h += folio(PN[pk], light)
    page(h, light, pk)

def p_glossary():
    h = ''; bg = '#D4FF3A'
    h += R(0, 0, 210, 112, bg, 'tlr')
    h += I(img('glyphs', bg, 120), 0, 4, 120, 103.1)
    h += T('مسرد', 'alx6', 'position:absolute;right:14mm;top:14mm;font-size:9pt;color:#121316;')
    h += T('المصطلحات', 'alx9', 'position:absolute;right:14mm;top:32mm;font-size:34pt;color:#121316;')
    h += T('GLOSSARY', 'unb9', 'position:absolute;right:14mm;top:56mm;font-size:22pt;color:#2E3BFF;direction:ltr;')
    for i, (en, ar) in enumerate(C['glossary']):
        y = 122 + i * 22.5
        h += R(14, y, 182, 0.4, INK)
        h += T(f'{i+1:02d}', 'unb9', f'position:absolute;right:14mm;top:{y+4}mm;font-size:9pt;color:#2E3BFF;')
        h += T(en, 'unb7', f'position:absolute;left:14mm;top:{y+4.2}mm;width:72mm;font-size:8pt;line-height:1.4;color:#121316;direction:ltr;text-align:left;')
        h += T(ar, 'plex5', f'position:absolute;right:24mm;top:{y+3.5}mm;width:92mm;font-size:10.4pt;line-height:1.6;color:#121316;')
    h += folio(PN['glossary'], INK)
    page(h, PAPER, 'glossary')

def p_refs():
    h = ''; bg = '#2E3BFF'
    h += R(0, 0, 210, 112, bg, 'tlr')
    h += I(img('books', bg, 120), 0, 4, 120, 103.1)
    h += T('للاستزادة', 'alx6', 'position:absolute;right:14mm;top:14mm;font-size:9pt;color:#fff;')
    h += T('المراجع', 'alx9', 'position:absolute;right:14mm;top:32mm;font-size:34pt;color:#fff;')
    h += T('REFERENCES', 'unb9', 'position:absolute;right:14mm;top:56mm;font-size:20pt;color:#D4FF3A;direction:ltr;')
    for i, (t, d, u) in enumerate(C['refs']):
        y = 120 + i * 21
        h += R(14, y, 182, 0.4, INK)
        h += T(f'{i+1:02d}', 'unb9', f'position:absolute;right:14mm;top:{y+3.8}mm;font-size:9pt;color:#2E3BFF;')
        h += T(t, 'unb7', f'position:absolute;right:24mm;top:{y+3.6}mm;font-size:8.4pt;color:#121316;direction:ltr;')
        h += T(d, 'plex5', f'position:absolute;right:24mm;top:{y+9.4}mm;width:100mm;font-size:9.2pt;line-height:1.5;color:#2b2d33;')
        h += T(u.replace('https://', ''), 'unb4', f'position:absolute;left:14mm;top:{y+10}mm;width:66mm;font-size:5.6pt;line-height:1.5;color:#2E3BFF;direction:ltr;text-align:left;word-break:break-all;')
    h += R(14, 268, 182, 0.4, INK)
    h += T(C['refs_note'], 'plex4', 'position:absolute;right:14mm;top:270.5mm;width:182mm;font-size:7.6pt;line-height:1.55;color:#4a4c52;')
    h += folio(PN['refs'], INK)
    page(h, PAPER, 'refs')

def p_back():
    m = C['meta']; h = ''; bg = '#121316'
    h += I(cut('c35', 70), 128, 14, 70, 52.5)
    h += I(cut('c05', 66), 8, 30, 66, 49.5)
    h += I(cut('w_logo', 200), 5, 74, 200, 114.3)
    h += I(cut('c41', 52), 150, 178, 52, 39)
    h += I(cut('c12', 56), 6, 180, 56, 42)
    h += T(m['title'], 'alx9', 'position:absolute;right:14mm;top:226mm;width:182mm;font-size:20pt;line-height:1.35;color:#fff;')
    h += T(m['tagline'], 'alx6', 'position:absolute;right:14mm;top:246mm;width:182mm;font-size:9.5pt;color:#D4FF3A;')
    h += R(14, 262, 182, 0.4, '#ffffff', extra='opacity:.4;')
    h += T(m['en'], 'unb9', 'position:absolute;left:14mm;top:266mm;font-size:9pt;letter-spacing:.06em;color:#fff;direction:ltr;')
    h += T(m['footer'], 'alx6', 'position:absolute;right:14mm;top:266mm;font-size:8pt;color:#fff;opacity:.75;')
    h += T('الرسوم والمجسمات نماذج تعليمية أصلية مُولّدة برمجياً.', 'plex4', 'position:absolute;right:14mm;top:274mm;font-size:7pt;color:#fff;opacity:.6;')
    page(h, bg, 'back')

# ---------------- assemble ----------------
p_cover(); p_about(); p_index(1); p_index(2); p_part('part1')
for i, t in enumerate(C['theory1']): p_theory(t, 'الأسس النظرية', i + 1)
for s in secs:
    p_section(s)
    for c in cats:
        if c['section'] == s['n']: p_cat(c)
p_part('part2')
for i, st in enumerate(C['studies']): p_study(i, st); p_apps(i, st)
p_part('part3')
for i, t in enumerate(C['theory2']): p_theory(t, 'الإنتاج والتسليم', i + 7)
p_glossary(); p_refs(); p_back()
assert [n for n, _ in PAGES] == plan, [n for n, _ in PAGES]

FONTS = [('Alx', 400, 'Alexandria_400Regular'), ('Alx', 600, 'Alexandria_600SemiBold'), ('Alx', 800, 'Alexandria_800ExtraBold'), ('Alx', 900, 'Alexandria_900Black'),
         ('Plex', 400, 'IBMPlexSansArabic_400Regular'), ('Plex', 500, 'IBMPlexSansArabic_500Medium'), ('Plex', 700, 'IBMPlexSansArabic_700Bold'),
         ('Unb', 400, 'Unbounded_400Regular'), ('Unb', 700, 'Unbounded_700Bold'), ('Unb', 900, 'Unbounded_900Black')]
CSS = ''.join(f"@font-face{{font-family:'{f}';font-weight:{w};src:url('../fonts/{p}.ttf') format('truetype');}}" for f, w, p in FONTS) + '''
:root{--b:0mm}
@page{size:calc(210mm + 2*var(--b)) calc(297mm + 2*var(--b));margin:0}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#777}
body{-webkit-print-color-adjust:exact;print-color-adjust:exact;font-kerning:normal;text-rendering:geometricPrecision}
.page{position:relative;width:calc(210mm + 2*var(--b));height:calc(297mm + 2*var(--b));overflow:hidden;break-after:page;background:#fff}
.trim{position:absolute;left:var(--b);top:var(--b);width:210mm;height:297mm}
.sh,.im,.t{position:absolute}
.t{margin:0;white-space:normal;text-align:right}
.flow>.t{position:relative}
.im{display:block;object-fit:contain}
.alx4{font-family:Alx;font-weight:400}.alx6{font-family:Alx;font-weight:600}.alx8{font-family:Alx;font-weight:800}.alx9{font-family:Alx;font-weight:900}
.plex4{font-family:Plex;font-weight:400}.plex5{font-family:Plex;font-weight:500}.plex7{font-family:Plex;font-weight:700}
.unb4{font-family:Unb;font-weight:400}.unb7{font-family:Unb;font-weight:700}.unb9{font-family:Unb;font-weight:900}
.chip{padding:1.1mm 3mm 1.3mm;border-radius:10mm;line-height:1.3;white-space:nowrap}
.hide-text .t{color:transparent!important;-webkit-text-stroke-color:transparent!important}
.hide-img .im{visibility:hidden}
.lnk{display:block;z-index:5}
.only-img .sh{visibility:hidden}.only-img .t{visibility:hidden}.only-img .page{background:transparent!important}
'''
if __name__ == '__main__':
    for mode in ('s', 'p'):
        body = ''.join(p for _, p in PAGES).replace('@A@', f'assets_{mode}')
        extra = ':root{--b:3mm} .lnk{display:none}' if mode == 'p' else ''
        doc = f'<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{E(C["meta"]["title"])}</title><style>{CSS}{extra}</style></head><body>{body}</body></html>'
        open(f'{OUT}/{"screen" if mode == "s" else "print"}.html', 'w').write(doc)
        build_assets(mode)
    json.dump(plan, open(f'{OUT}/plan.json', 'w'))
    print('pages', len(PAGES), 'assets', len(ASSETS))
