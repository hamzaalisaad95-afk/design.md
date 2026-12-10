# Shapes text with HarfBuzz and returns an SVG path (y-down, baseline at y=0) with overlaps removed.
import uharfbuzz as hb, pathops
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.svgPathPen import SVGPathPen
import os
FD = os.path.join(os.path.dirname(__file__), '..', 'fonts')
FONTS = {
 'unb9': 'Unbounded_900Black.ttf', 'unb7': 'Unbounded_700Bold.ttf', 'unb4': 'Unbounded_400Regular.ttf',
 'alx9': 'Alexandria_900Black.ttf', 'alx8': 'Alexandria_800ExtraBold.ttf', 'alx6': 'Alexandria_600SemiBold.ttf', 'alx4': 'Alexandria_400Regular.ttf',
 'kufi9': 'NotoKufiArabic_900Black.ttf', 'naskh7': 'NotoNaskhArabic_700Bold_arabic.ttf', 'plex7': 'IBMPlexSansArabic_700Bold.ttf',
}
_cache = {}
def _load(key):
    if key not in _cache:
        p = os.path.join(FD, FONTS[key])
        blob = hb.Blob.from_file_path(p); face = hb.Face(blob); font = hb.Font(face)
        tt = TTFont(p)
        _cache[key] = (font, tt, tt.getGlyphSet(), tt['head'].unitsPerEm, tt['hhea'].ascent, tt['hhea'].descent)
    return _cache[key]
def text_path(text, key, size=100, tracking=0.0):
    font, tt, gs, upem, asc, desc = _load(key)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': True, 'liga': True})
    order = tt.getGlyphOrder()
    s = size / upem
    path = pathops.Path()
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        g = order[info.codepoint]
        pen = TransformPen(path.getPen(glyphSet=gs), (s, 0, 0, -s, (x + pos.x_offset) * s, -pos.y_offset * s))
        gs[g].draw(pen)
        x += pos.x_advance + tracking * upem
    path.simplify(fix_winding=True)
    sp = SVGPathPen(None)
    path.draw(sp)
    width = (x - tracking * upem) * s
    b = path.bounds if path.bounds else (0, 0, 0, 0)
    return {'d': sp.getCommands(), 'w': width, 'bounds': list(b), 'asc': asc * s, 'desc': -desc * s}
if __name__ == '__main__':
    r = text_path('مدار', 'alx8'); print(r['w'], r['bounds'], r['d'][:120])
