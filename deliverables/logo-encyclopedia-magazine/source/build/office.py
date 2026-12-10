# Builds PPTX and DOCX from the extracted page layers: background image + 3D renders as pictures + live, editable RTL text boxes.
import json, os, re, sys, io, glob, copy
from PIL import Image
from pptx import Presentation
from pptx.util import Mm, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree
import docx
from docx.shared import Mm as DMm
from docx.oxml.ns import qn as dqn

W = os.path.dirname(os.path.abspath(__file__)) + '/..'
EX, OUTDIR = sys.argv[1], sys.argv[2]
HTML = f'{W}/html'
C = json.load(open(f'{W}/build/content.json'))
TMP = f'{OUTDIR}/_tmp'; os.makedirs(TMP, exist_ok=True)
EMU_MM = 36000

FONTMAP = {('Alx', '400'): ('Alexandria', False), ('Alx', '600'): ('Alexandria SemiBold', False), ('Alx', '800'): ('Alexandria ExtraBold', False),
           ('Alx', '900'): ('Alexandria Black', False), ('Plex', '400'): ('IBM Plex Sans Arabic', False), ('Plex', '500'): ('IBM Plex Sans Arabic Medium', False),
           ('Plex', '700'): ('IBM Plex Sans Arabic', True), ('Unb', '400'): ('Unbounded', False), ('Unb', '700'): ('Unbounded', True), ('Unb', '900'): ('Unbounded Black', False)}
ARABIC = re.compile('[؀-ۿ]')

def rgba(s):
    m = re.match(r'rgba?\(([^)]+)\)', s); v = [float(x) for x in m.group(1).split(',')]
    return (int(v[0]), int(v[1]), int(v[2]), v[3] if len(v) > 3 else 1.0)
def hexc(c): return '%02X%02X%02X' % c[:3]
def font_of(t):
    fam = t['font'].split(',')[0].strip().strip('"\'')
    return FONTMAP.get((fam, str(t['weight'])), ('IBM Plex Sans Arabic', False))
def line_h(t): return t['lh'] or t['size'] * (1.26 if t['font'].startswith('Unb') else 1.5 if 'Alx' in t['font'] else 1.6)

pages = sorted(d for d in glob.glob(f'{EX}/*') if os.path.isdir(d))
assert len(pages) == 84, len(pages)

def is_chip(t): return rgba(t['bg'])[3] > 0
def bg_image(d, L, with_imgs, bake=()):
    base = Image.open(f'{d}/base.png').convert('RGBA')
    if with_imgs:
        orig = base.copy(); sx = base.width / L['w']
        for im in L['imgs']: base.alpha_composite(Image.open(f'{d}/img_{im["k"]}.png').convert('RGBA'))
        for t in L['texts']:      # pill/label backgrounds sit above the renders
            if is_chip(t):
                b = t['box']; box = tuple(int(round(v * sx)) for v in (b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']))
                base.paste(orig.crop(box), box[:2])
    if bake:
        txt = Image.open(f'{d}/text.png').convert('RGBA'); sx = base.width / L['w']
        for t in bake:
            b = t['box']; box = tuple(int(round(v * sx)) for v in (b['x'] - 1, b['y'] - 1, b['x'] + b['w'] + 1, b['y'] + b['h'] + 1))
            box = (max(0, box[0]), max(0, box[1]), min(base.width, box[2]), min(base.height, box[3]))
            base.alpha_composite(txt.crop(box), box[:2])
    return base.convert('RGB')
def under_color(base, L, t):
    sx = base.width / L['w']; b = t['inner']
    crop = base.crop((int(b['x'] * sx), int(b['y'] * sx), int((b['x'] + b['w']) * sx) + 1, int((b['y'] + b['h']) * sx) + 1)).resize((1, 1), Image.BOX)
    return crop.getpixel((0, 0))[:3]
def img_path(src): return os.path.join(HTML, src)

# ======================= PPTX =======================
def pptx_build(out):
    prs = Presentation(); prs.slide_width, prs.slide_height = Mm(210), Mm(297)
    blank = prs.slide_layouts[6]
    for pi, d in enumerate(pages):
        L = json.load(open(f'{d}/layout.json'))
        s = prs.slides.add_slide(blank)
        bg = bg_image(d, L, False); p = f'{TMP}/bg_{pi:02d}.jpg'; bg.save(p, quality=86, optimize=True)
        s.shapes.add_picture(p, 0, 0, Mm(210), Mm(297)).name = 'Background'
        for im in L['imgs']:
            b = im['box']; pic = s.shapes.add_picture(img_path(im['src']), Mm(b['x']), Mm(b['y']), Mm(b['w']), Mm(b['h']))
            pic.name = '3D render ' + os.path.basename(im['src']).split('_')[0]
        for t in L['texts']:
            add_pptx_text(s, t, chip=is_chip(t))
        notes = s.notes_slide.notes_text_frame; notes.text = f'صفحة {pi+1:02d} — {os.path.basename(d)[3:]}'
    prs.core_properties.title = C['meta']['title']; prs.core_properties.subject = C['meta']['tagline']
    prs.save(out)

def add_pptx_text(slide, t, chip=False):
    b = t['inner']; rtl = t['dir'] == 'rtl'; align = t['align']
    multi = t['nlines'] > 1
    if chip:
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.dml.color import RGBColor
        bx = t['box']; sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Mm(bx['x']), Mm(bx['y']), Mm(bx['w']), Mm(bx['h']))
        sh.adjustments[0] = 0.5; sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor(*rgba(t['bg'])[:3]); sh.line.fill.background(); sh.shadow.inherit = False
        sh.name = 'Label: ' + t['text'][:30]
        tf = sh.text_frame; tf.word_wrap = False; tf.auto_size = MSO_AUTO_SIZE.NONE; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Mm(b['x'] - bx['x']); tf.margin_top = tf.margin_bottom = 0
        para = tf.paragraphs[0]; para.alignment = PP_ALIGN.CENTER
        style_run(para, t, rtl, line_h(t)); return
    pad = 0.6 if multi else max(3.0, b['w'] * 0.25)           # slack so Office line-breaking never wraps a single line
    x, w = b['x'], b['w'] + (0.012 * b['w'] if multi else pad)
    if align in ('right',) or (align == 'start' and rtl): x = b['x'] + b['w'] - w
    elif align == 'center': x = b['x'] - (w - b['w']) / 2
    lh = line_h(t)
    tb = slide.shapes.add_textbox(Mm(x), Mm(b['y']), Mm(w), Mm(max(b['h'], lh * 0.3528)))
    tb.name = 'Text: ' + t['text'][:30]
    tf = tb.text_frame; tf.word_wrap = multi; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.TOP
    para = tf.paragraphs[0]
    para.alignment = {'right': PP_ALIGN.RIGHT, 'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER}.get(align, PP_ALIGN.RIGHT if rtl else PP_ALIGN.LEFT)
    style_run(para, t, rtl, lh)

def style_run(para, t, rtl, lh):
    para.line_spacing = Pt(lh)
    pPr = para._p.get_or_add_pPr(); pPr.set('rtl', '1' if rtl else '0')
    r = para.add_run(); r.text = t['text']
    name, bold = font_of(t)
    f = r.font; f.size = Pt(round(t['size'] * 2) / 2); f.bold = bold; f.name = name
    rPr = r._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = rPr.find(qn(tag))
        if e is None: e = etree.SubElement(rPr, qn(tag))
        e.set('typeface', name)
    rPr.set('lang', 'ar-SA' if ARABIC.search(t['text']) else 'en-US')
    if t['ls']: rPr.set('spc', str(int(t['ls'] * 0.75 * 100)))
    col = rgba(t['color'])
    # fill
    for e in rPr.findall(qn('a:solidFill')): rPr.remove(e)
    if t['stroke'] and col[3] == 0:
        sc = rgba(t['stroke']['color'])
        ln = etree.Element(qn('a:ln'), w=str(int(t['stroke']['w'] * EMU_MM)))
        sf = etree.SubElement(ln, qn('a:solidFill')); clr = etree.SubElement(sf, qn('a:srgbClr'), val=hexc(sc))
        if t['opacity'] < 1: etree.SubElement(clr, qn('a:alpha'), val=str(int(t['opacity'] * 100000)))
        rPr.insert(0, ln); rPr.insert(1, etree.Element(qn('a:noFill')))
    else:
        sf = etree.Element(qn('a:solidFill')); clr = etree.SubElement(sf, qn('a:srgbClr'), val=hexc(col))
        a = col[3] * t['opacity']
        if a < 0.999: etree.SubElement(clr, qn('a:alpha'), val=str(int(a * 100000)))
        rPr.insert(0, sf)
    # order: ln, fill must precede latin/ea/cs
    latin = rPr.find(qn('a:latin'))
    if latin is not None: rPr.remove(latin); rPr.append(latin)
    for tag in ('a:ea', 'a:cs'):
        e = rPr.find(qn(tag)); rPr.remove(e); rPr.append(e)

# ======================= DOCX =======================
NS = {'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing', 'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture', 'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'wps': 'http://schemas.microsoft.com/office/word/2010/wordprocessingShape', 'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
      'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main', 'w14': 'http://schemas.microsoft.com/office/word/2010/wordml'}
NSDECL = ' '.join(f'xmlns:{k}="{v}"' for k, v in NS.items())
_id = [100]
def nid(): _id[0] += 1; return _id[0]
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
def anchor_pic(rid, x, y, w, h, behind, z, name):
    i = nid()
    return (f'<w:r {NSDECL}><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{z}" behindDoc="{1 if behind else 0}" locked="1" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>{int(x*EMU_MM)}</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="page"><wp:posOffset>{int(y*EMU_MM)}</wp:posOffset></wp:positionV><wp:extent cx="{int(w*EMU_MM)}" cy="{int(h*EMU_MM)}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/><wp:docPr id="{i}" name="{esc(name)}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{i}" name="{esc(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{int(w*EMU_MM)}" cy="{int(h*EMU_MM)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>')
def anchor_text(t, z, color_hex):
    b = t['inner']; rtl = t['dir'] == 'rtl'; align = t['align']; multi = t['nlines'] > 1
    pad = 0.8 if multi else max(3.0, b['w'] * 0.25)
    x, w = b['x'], b['w'] + (0.015 * b['w'] if multi else pad)
    if align == 'right' or (align == 'start' and rtl): x = b['x'] + b['w'] - w
    elif align == 'center': x = b['x'] - (w - b['w']) / 2
    lh = line_h(t); h = max(b['h'], lh * 0.3528) + 1.0
    name, bold = font_of(t); sz = int(round(t['size'] * 2))
    jc = {'right': 'right' if not rtl else 'start', 'left': 'left' if not rtl else 'end', 'center': 'center'}.get(align, 'start')
    rpr = (f'<w:rPr><w:rFonts w:ascii="{name}" w:hAnsi="{name}" w:eastAsia="{name}" w:cs="{name}"/>' + ('<w:b/><w:bCs/>' if bold else '')
           + f'<w:color w:val="{color_hex}"/>' + (f'<w:spacing w:val="{int(t["ls"]*0.75*20)}"/>' if t['ls'] else '')
           + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' + ('<w:rtl/>' if rtl and ARABIC.search(t['text']) else '') + '<w:lang w:val="en-US" w:bidi="ar-SA"/></w:rPr>')
    ppr = (f'<w:pPr>' + ('<w:bidi/>' if rtl else '') + f'<w:spacing w:before="0" w:after="0" w:line="{int(lh*20)}" w:lineRule="exact"/><w:jc w:val="{jc}"/>{rpr}</w:pPr>')
    para = f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{esc(t["text"])}</w:t></w:r></w:p>'
    i = nid()
    return (f'<w:r {NSDECL}><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{z}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>{int(x*EMU_MM)}</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="page"><wp:posOffset>{int(b["y"]*EMU_MM)}</wp:posOffset></wp:positionV><wp:extent cx="{int(w*EMU_MM)}" cy="{int(h*EMU_MM)}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/><wp:docPr id="{i}" name="Text {i}"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"><wps:wsp><wps:cNvSpPr txBox="1"/>'
            f'<wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{int(w*EMU_MM)}" cy="{int(h*EMU_MM)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></wps:spPr>'
            f'<wps:txbx><w:txbxContent>{para}</w:txbxContent></wps:txbx>'
            f'<wps:bodyPr rot="0" vert="horz" wrap="{"square" if multi else "none"}" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" anchorCtr="0"><a:noAutofit/></wps:bodyPr></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice>'
            f'<mc:Fallback/></mc:AlternateContent></w:r>')

def docx_build(out):
    doc = docx.Document()
    sec = doc.sections[0]; sec.page_width, sec.page_height = DMm(210), DMm(297)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = DMm(0); sec.header_distance = sec.footer_distance = DMm(0)
    body = doc.element.body
    # remove the default empty paragraph
    for p in list(body.findall(dqn('w:p'))): body.remove(p)
    sectPr = body.find(dqn('w:sectPr'))
    st = doc.styles['Normal']; st.font.size = docx.shared.Pt(1); st.paragraph_format.space_after = 0; st.paragraph_format.space_before = 0
    for pi, d in enumerate(pages):
        L = json.load(open(f'{d}/layout.json'))
        bake = [t for t in L['texts'] if t['stroke'] and rgba(t['color'])[3] == 0]
        bg = bg_image(d, L, True, bake); p = f'{TMP}/dbg_{pi:02d}.jpg'; bg.save(p, quality=86, optimize=True)
        rid, _ = doc.part.get_or_add_image(p)
        runs = [anchor_pic(rid, 0, 0, 210, 297, True, 1, f'Page {pi+1:02d} background')]
        for k, t in enumerate(L['texts']):
            if t in bake: continue
            col = rgba(t['color']); a = col[3] * t['opacity']
            if a < 0.999:
                u = under_color(bg, L, t); col = tuple(int(col[j] * a + u[j] * (1 - a)) for j in range(3))
            runs.append(anchor_text(t, 10 + k, hexc(col)))
        last = pi == len(pages) - 1
        ppr = '<w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/><w:rPr><w:sz w:val="2"/></w:rPr></w:pPr>'
        brk = '' if last else f'<w:r {NSDECL}><w:br w:type="page"/></w:r>'
        pxml = f'<w:p {NSDECL}>{ppr}{"".join(runs)}{brk}</w:p>'
        el = etree.fromstring(pxml)
        sectPr.addprevious(el)
    doc.core_properties.title = C['meta']['title']; doc.core_properties.subject = C['meta']['tagline']
    # RTL default for the document
    doc.save(out)

if __name__ == '__main__':
    which = sys.argv[3] if len(sys.argv) > 3 else 'both'
    if which in ('both', 'pptx'): pptx_build(f'{OUTDIR}/magazine.pptx'); print('pptx', os.path.getsize(f'{OUTDIR}/magazine.pptx') // 1024, 'KB')
    if which in ('both', 'docx'): docx_build(f'{OUTDIR}/magazine.docx'); print('docx', os.path.getsize(f'{OUTDIR}/magazine.docx') // 1024, 'KB')

# ---------- embed the OFL fonts into the DOCX (obfuscated TrueType, ECMA-376 Part 1 §17.8.1) ----------
def docx_embed_fonts(path):
    import zipfile, uuid, shutil
    FD = f'{W}/fonts'
    fams = {'Alexandria': {'Regular': 'Alexandria_400Regular'}, 'Alexandria SemiBold': {'Regular': 'Alexandria_600SemiBold'},
            'Alexandria ExtraBold': {'Regular': 'Alexandria_800ExtraBold'}, 'Alexandria Black': {'Regular': 'Alexandria_900Black'},
            'IBM Plex Sans Arabic': {'Regular': 'IBMPlexSansArabic_400Regular', 'Bold': 'IBMPlexSansArabic_700Bold'},
            'IBM Plex Sans Arabic Medium': {'Regular': 'IBMPlexSansArabic_500Medium'},
            'Unbounded': {'Regular': 'Unbounded_400Regular', 'Bold': 'Unbounded_700Bold'}, 'Unbounded Black': {'Regular': 'Unbounded_900Black'}}
    zin = zipfile.ZipFile(path); files = {n: zin.read(n) for n in zin.namelist()}; zin.close()
    rels, fonts_xml, n = [], [], 0
    for fam, styles in fams.items():
        emb = ''
        for style, fn in styles.items():
            n += 1; g = str(uuid.uuid4()).upper(); key = bytes.fromhex(g.replace('-', ''))[::-1]
            data = bytearray(open(f'{FD}/{fn}.ttf', 'rb').read())
            for i in range(32): data[i] ^= key[i % 16]
            files[f'word/fonts/font{n}.odttf'] = bytes(data)
            rels.append(f'<Relationship Id="rIdF{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/font" Target="fonts/font{n}.odttf"/>')
            emb += f'<w:embed{style} r:id="rIdF{n}" w:fontKey="{{{g}}}"/>'
        fonts_xml.append(f'<w:font w:name="{fam}"><w:charset w:val="00"/><w:family w:val="auto"/><w:pitch w:val="variable"/>{emb}</w:font>')
    ft = files['word/fontTable.xml'].decode()
    ft = ft.replace('</w:fonts>', ''.join(fonts_xml) + '</w:fonts>')
    files['word/fontTable.xml'] = ft.encode()
    files['word/_rels/fontTable.xml.rels'] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                              + ''.join(rels) + '</Relationships>').encode()
    ct = files['[Content_Types].xml'].decode()
    if 'odttf' not in ct:
        ct = ct.replace('<Default ', '<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/><Default ', 1)
    files['[Content_Types].xml'] = ct.encode()
    st = files['word/settings.xml'].decode()
    if 'embedTrueTypeFonts' not in st:
        st = re.sub(r'(<w:settings[^>]*>)', r'\1<w:embedTrueTypeFonts/><w:saveSubsetFonts/>', st, 1)
    files['word/settings.xml'] = st.encode()
    tmp = path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for k in ['[Content_Types].xml'] + [k for k in files if k != '[Content_Types].xml']: z.writestr(k, files[k])
    shutil.move(tmp, path)

if __name__ == '__main__' and (len(sys.argv) <= 3 or sys.argv[3] in ('both', 'docx')):
    docx_embed_fonts(f'{OUTDIR}/magazine.docx'); print('fonts embedded', os.path.getsize(f'{OUTDIR}/magazine.docx') // 1024, 'KB')
