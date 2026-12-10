# Extracts the original vector illustrations (shapes + text-as-outlines) of every page into marks.json
import pymupdf as fitz, json, sys, re, os
sys.path.insert(0, os.path.dirname(__file__))
from textpath import text_path
doc = fitz.open(sys.argv[1]); pages = json.load(open(sys.argv[2])); OUT = sys.argv[3]
def hexc(c):
    return None if c is None else '#%02X%02X%02X' % tuple(round(v * 255) for v in c[:3])
def pt(p): return f'{p.x:.2f} {p.y:.2f}'
def to_d(d):
    out = []; cur = None
    for it in d['items']:
        op = it[0]
        if op == 're':
            r = it[1]; out.append(f'M{r.x0:.2f} {r.y0:.2f}H{r.x1:.2f}V{r.y1:.2f}H{r.x0:.2f}Z'); cur = None; continue
        if op == 'qu':
            q = it[1]; out.append(f'M{pt(q.ul)}L{pt(q.ur)}L{pt(q.lr)}L{pt(q.ll)}Z'); cur = None; continue
        p1 = it[1]
        if cur is None or abs(cur.x - p1.x) > 0.05 or abs(cur.y - p1.y) > 0.05:
            out.append('M' + pt(p1))
        if op == 'l': out.append('L' + pt(it[2])); cur = it[2]
        elif op == 'c': out.append(f'C{pt(it[2])} {pt(it[3])} {pt(it[4])}'); cur = it[4]
    if d.get('closePath'): out.append('Z')
    return ''.join(out)
def font_for(t, size):
    if re.search('[؀-ۿ]', t): return 'alx8'
    if size < 14: return 'unb4' if ' ' in t.strip() and len(t) > 6 else 'unb7'
    return 'unb9'
def extract(pno, area):
    x0, y0, x1, y1 = area
    p = doc[pno]; els = []; bg = None
    for d in p.get_drawings():
        r = d['rect']
        if r.x0 < x0 - 2 or r.x1 > x1 + 2 or r.y0 < y0 - 2 or r.y1 > y1 + 40: continue
        its = [i[0] for i in d['items']]
        if its == ['re'] and r.width > (x1 - x0) * 0.9 and r.height > 100:
            bg = hexc(d.get('fill')); continue
        if r.y0 > y1 + 2: continue
        e = {'d': to_d(d), 'bbox': [r.x0, r.y0, r.x1, r.y1], 'op': d.get('fill_opacity') if d.get('fill_opacity') is not None else 1}
        if 'f' in d['type'] and d.get('fill') is not None:
            e.update(kind='fill', color=hexc(d['fill']), evenodd=bool(d.get('even_odd')))
            if 's' in d['type'] and d.get('color') is not None:
                e.update(stroke=hexc(d['color']), width=d.get('width') or 1)
        else:
            e.update(kind='stroke', color=hexc(d.get('color')), width=d.get('width') or 1, closed=bool(d.get('closePath')))
        els.append(e)
    texts = []
    for b in pages[pno]:
        for l in b:
            bx = l['bbox']
            if bx[0] >= x0 - 2 and bx[2] <= x1 + 2 and bx[1] >= y0 - 2 and bx[3] <= y1 + 2 and l['size'] not in (8.5,):
                t = l['t'].strip()
                if not t: continue
                col = '#%06X' % l['color']
                if l['size'] < 9.5 and re.search('[؀-ۿ]', t):
                    texts.append({'kind': 'note', 'text': t, 'size': l['size'], 'color': col}); continue
                key = font_for(t, l['size'])
                spaced = bool(re.fullmatch(r'(\S )+\S', t))
                txt = t.replace(' ', '') if spaced else t
                tp = text_path(txt, key, 100, tracking=0.35 if spaced else 0.0)
                bw = bx[2] - bx[0]
                b = tp['bounds']; inkw = b[2] - b[0]
                sc = (bw * 0.96) / inkw if inkw else 1
                if l['size'] >= 14:
                    capped = sc * (b[3] - b[1])
                    maxh = (bx[3] - bx[1]) * 0.80
                    if capped > maxh: sc = maxh / (b[3] - b[1])
                cx = (bx[0] + bx[2]) / 2; cy = (bx[1] + bx[3]) / 2
                texts.append({'kind': 'text', 'text': t, 'font': key, 'size': l['size'], 'color': col, 'd': tp['d'],
                              'tf': [sc, cx - (b[0] + inkw / 2) * sc, cy - (b[1] + b[3]) / 2 * sc]})
    return {'els': els, 'texts': texts, 'bg': bg, 'area': list(area)}
data = {}
for pno in range(10, 60):
    data['c%02d' % (pno - 9)] = extract(pno, (43, 168, 553, 392))
data['cover'] = extract(0, (40, 320, 555, 590))
data['about'] = extract(1, (43, 227, 553, 451))
data['rings'] = extract(4, (43, 380, 553, 600))
data['timeline'] = extract(5, (43, 420, 553, 640))
for i, pno in enumerate([60, 62, 64, 66]):
    data['study%d' % (i + 1)] = extract(pno, (43, 168, 553, 392))
for i, pno in enumerate([61, 63, 65, 67]):
    data['apps%d' % (i + 1)] = extract(pno, (43, 160, 553, 500))
json.dump(data, open(OUT, 'w'))
for k, v in data.items():
    print(k, 'bg', v['bg'], 'els', len(v['els']), 'texts', [(t['text'], t['kind']) for t in v['texts']])
