// Build one layered, editable PSD per magazine page from the print-resolution extraction.
//   node build/psd.js <extractDir> <outDir> [pageFilterRegex]
// Layer stack (bottom -> top):
//   Paper (white) · Shapes & colour fields · 3D renders (one layer each) · Label pills
//   · Editable text (live Photoshop type layers with pixel previews) · Outline numerals (type + stroke effect)
//   · Text — flattened backup (hidden)
const fs = require('fs'); const path = require('path');
const { PNG } = require('pngjs');
const { writePsd } = require('ag-psd');

const DPI = 300, MM = DPI / 25.4;            // px per mm
const BLEED = 3;                              // mm
const [srcDir, outDir, filt] = process.argv.slice(2);
const re = filt ? new RegExp(filt) : null;
const METRICS = JSON.parse(fs.readFileSync(path.join(__dirname, 'fontmetrics.json'), 'utf8'));
const FONTS = {
  Alx: { 400: 'Alexandria-Regular', 600: 'Alexandria-SemiBold', 800: 'Alexandria-ExtraBold', 900: 'Alexandria-Black' },
  Plex: { 400: 'IBMPlexSansArabic-Regular', 500: 'IBMPlexSansArabic-Medium', 700: 'IBMPlexSansArabic-Bold' },
  Unb: { 400: 'Unbounded-Regular', 700: 'Unbounded-Bold', 900: 'Unbounded-Black' },
};
function psName(family, weight) {
  const fam = family.split(',')[0].replace(/["']/g, '').trim();
  const tbl = FONTS[fam] || FONTS.Alx; const w = parseInt(weight, 10) || 400;
  const ks = Object.keys(tbl).map(Number).sort((a, b) => Math.abs(a - w) - Math.abs(b - w));
  return tbl[ks[0]];
}
function parseColor(s) {
  const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return { r: 0, g: 0, b: 0, a: 1 };
  const v = m[1].split(',').map(x => parseFloat(x)); return { r: v[0], g: v[1], b: v[2], a: v.length > 3 ? v[3] : 1 };
}
const readPNG = (f) => PNG.sync.read(fs.readFileSync(f));
let W = 0, H = 0;
// crop a full-page RGBA buffer (screenshot is a few px larger than the page) to W x H
function toCanvas(png) {
  const out = new Uint8ClampedArray(W * H * 4);
  for (let y = 0; y < H; y++) out.set(png.data.subarray(y * png.width * 4, y * png.width * 4 + W * 4), y * W * 4);
  return out;
}
function bboxOf(buf, x0 = 0, y0 = 0, x1 = W, y1 = H) {
  let minx = x1, miny = y1, maxx = -1, maxy = -1;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (buf[(y * W + x) * 4 + 3]) {
    if (x < minx) minx = x; if (x > maxx) maxx = x; if (y < miny) miny = y; if (y > maxy) maxy = y;
  }
  return maxx < 0 ? null : { x: minx, y: miny, w: maxx - minx + 1, h: maxy - miny + 1 };
}
function crop(buf, b) {
  const d = new Uint8ClampedArray(b.w * b.h * 4);
  for (let y = 0; y < b.h; y++) d.set(buf.subarray(((b.y + y) * W + b.x) * 4, ((b.y + y) * W + b.x + b.w) * 4), y * b.w * 4);
  return { width: b.w, height: b.h, data: d };
}
function pixelLayer(name, buf, extra = {}) {
  const b = bboxOf(buf); if (!b) return null;
  return Object.assign({ name, left: b.x, top: b.y, imageData: crop(buf, b) }, extra);
}
// source-over composite of an RGBA layer onto an opaque RGB(A) canvas
function over(dst, src, opacity = 1) {
  for (let i = 0; i < dst.length; i += 4) {
    const a = src[i + 3] / 255 * opacity; if (!a) continue;
    dst[i] = src[i] * a + dst[i] * (1 - a); dst[i + 1] = src[i + 1] * a + dst[i + 1] * (1 - a); dst[i + 2] = src[i + 2] * a + dst[i + 2] * (1 - a);
  }
}
// anti-aliased rounded rectangle (supersampled) into a full-page buffer
function pill(buf, x, y, w, h, r, c) {
  const S = 4, x0 = Math.floor(x), y0 = Math.floor(y), x1 = Math.ceil(x + w), y1 = Math.ceil(y + h);
  for (let py = y0; py < y1; py++) for (let px = x0; px < x1; px++) {
    let n = 0;
    for (let sy = 0; sy < S; sy++) for (let sx = 0; sx < S; sx++) {
      const qx = px + (sx + .5) / S, qy = py + (sy + .5) / S;
      if (qx < x || qx > x + w || qy < y || qy > y + h) continue;
      const cx = Math.min(Math.max(qx, x + r), x + w - r), cy = Math.min(Math.max(qy, y + r), y + h - r);
      if ((qx - cx) ** 2 + (qy - cy) ** 2 <= r * r) n++;
    }
    if (!n || px < 0 || py < 0 || px >= W || py >= H) continue;
    const i = (py * W + px) * 4, a = n / (S * S) * c.a;
    const ea = buf[i + 3] / 255, oa = a + ea * (1 - a);
    for (let k = 0; k < 3; k++) buf[i + k] = (([c.r, c.g, c.b][k] * a + buf[i + k] * ea * (1 - a)) / oa);
    buf[i + 3] = oa * 255;
  }
}
const RTL_STRONG = /[֐-ࣿיִ-﷿ﹰ-﻿]/, LTR_OR_DIGIT = /[A-Za-z0-9٠-٩]/;
function shortName(s, n = 42) { s = s.replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1) + '…' : s; }

function buildPage(dir, tag) {
  const L = JSON.parse(fs.readFileSync(path.join(dir, 'layout.json'), 'utf8'));
  W = Math.round(L.w * MM); H = Math.round(L.h * MM);
  const has = (f) => fs.existsSync(path.join(dir, f));
  const shapes = toCanvas(readPNG(path.join(dir, 'shapes.png')));
  const text = toCanvas(readPNG(path.join(dir, 'text.png')));
  const composite = new Uint8ClampedArray(W * H * 4).fill(255);
  over(composite, shapes);

  // ---- 3D renders
  const renders = [];
  for (const im of L.imgs) {
    const f = path.join(dir, `img_${im.k}.png`); if (!fs.existsSync(f)) continue;
    const buf = toCanvas(readPNG(f)); over(composite, buf);
    const key = path.basename(im.src).replace(/\.(png|jpe?g)$/i, '').replace(/_[0-9a-f]{6}$/i, '');
    const lyr = pixelLayer(`مجسم ثلاثي الأبعاد · 3D render · ${key}`, buf); if (lyr) renders.push(lyr);
  }
  // ---- label pills (chip backgrounds sit above the renders)
  const chips = [];
  for (const t of L.texts) {
    const c = parseColor(t.bg); if (!(c.a > 0)) continue;
    const buf = new Uint8ClampedArray(W * H * 4);
    const x = t.box.x * MM, y = t.box.y * MM, w = t.box.w * MM, h = t.box.h * MM;
    const r = /\bchip\b/.test(t.cls) ? Math.min(h / 2, 10 * MM) : 0;
    pill(buf, x, y, w, h, r, c); over(composite, buf, t.opacity);
    const lyr = pixelLayer(`شارة · Label · ${shortName(t.text, 30)}`, buf, { opacity: t.opacity }); if (lyr) chips.push(lyr);
  }
  over(composite, text);
  if (has('outline_true.png')) over(composite, toCanvas(readPNG(path.join(dir, 'outline_true.png'))));

  // ---- assign every text pixel to exactly one text layer (nearest box wins), so previews add up to the page
  const regular = L.texts.filter(t => !/\boutline\b/.test(t.cls));
  const owner = new Int16Array(W * H).fill(-1), dist = new Float32Array(W * H).fill(1e9);
  const PAD = 2.5 * MM;
  const regions = [];
  regular.forEach((t, j) => {
    const bx0 = t.box.x * MM, by0 = t.box.y * MM, bx1 = bx0 + t.box.w * MM, by1 = by0 + t.box.h * MM;
    const ix0 = Math.max(0, Math.floor(Math.min(bx0, t.ink.x * MM) - PAD)), iy0 = Math.max(0, Math.floor(Math.min(by0, t.ink.y * MM) - PAD));
    const ix1 = Math.min(W, Math.ceil(Math.max(bx1, (t.ink.x + t.ink.w) * MM) + PAD)), iy1 = Math.min(H, Math.ceil(Math.max(by1, (t.ink.y + t.ink.h) * MM) + PAD));
    regions[j] = [ix0, iy0, ix1, iy1];
    for (let y = iy0; y < iy1; y++) for (let x = ix0; x < ix1; x++) {
      const p = y * W + x; if (!text[p * 4 + 3]) continue;
      const dx = Math.max(bx0 - x, 0, x - bx1), dy = Math.max(by0 - y, 0, y - by1), d = dx * dx + dy * dy;
      if (d < dist[p]) { dist[p] = d; owner[p] = j; }
    }
  });
  let orphans = 0; const orphanBuf = new Uint8ClampedArray(W * H * 4);
  for (let p = 0; p < W * H; p++) if (text[p * 4 + 3] && owner[p] < 0) {
    orphans++; const i = p * 4; orphanBuf[i] = text[i]; orphanBuf[i + 1] = text[i + 1]; orphanBuf[i + 2] = text[i + 2]; orphanBuf[i + 3] = text[i + 3];
  }

  const textLayers = [];
  regular.forEach((t, j) => {
    // preview pixels owned by this text
    const op = t.opacity > 0 ? t.opacity : 1; const [x0, y0, x1, y1] = regions[j];
    let minx = x1, miny = y1, maxx = -1, maxy = -1;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (owner[y * W + x] === j) {
      if (x < minx) minx = x; if (x > maxx) maxx = x; if (y < miny) miny = y; if (y > maxy) maxy = y;
    }
    let img = null;
    if (maxx >= 0) {
      const w = maxx - minx + 1, h = maxy - miny + 1, d = new Uint8ClampedArray(w * h * 4);
      for (let y = miny; y <= maxy; y++) for (let x = minx; x <= maxx; x++) {
        const p = y * W + x; if (owner[p] !== j) continue; const i = p * 4, o = ((y - miny) * w + (x - minx)) * 4;
        d[o] = text[i]; d[o + 1] = text[i + 1]; d[o + 2] = text[i + 2]; d[o + 3] = Math.min(255, text[i + 3] / op);
      }
      img = { left: minx, top: miny, imageData: { width: w, height: h, data: d } };
    }
    textLayers.push(Object.assign({ name: shortName(t.text), opacity: op, text: typeData(t) }, img || {}));
  });
  const outlines = [];
  if (has('outline_fill.png')) {
    const fill = toCanvas(readPNG(path.join(dir, 'outline_fill.png')));
    for (const t of L.texts.filter(t => /\boutline\b/.test(t.cls))) {
      const sc = parseColor(t.stroke ? t.stroke.color : t.color);
      const x0 = Math.max(0, Math.floor(t.ink.x * MM - PAD)), y0 = Math.max(0, Math.floor(t.ink.y * MM - PAD));
      const x1 = Math.min(W, Math.ceil((t.ink.x + t.ink.w) * MM + PAD)), y1 = Math.min(H, Math.ceil((t.ink.y + t.ink.h) * MM + PAD));
      const buf = new Uint8ClampedArray(W * H * 4);
      for (let y = y0; y < y1; y++) buf.set(fill.subarray((y * W + x0) * 4, (y * W + x1) * 4), (y * W + x0) * 4);
      const b = bboxOf(buf, x0, y0, x1, y1);
      const td = typeData(t, sc);
      outlines.push(Object.assign({
        name: `رقم مفرّغ · Outline numeral · ${t.text.trim()}`, opacity: t.opacity, fillOpacity: 0, text: td,
        effects: { stroke: [{ enabled: true, present: true, showInDialog: true, position: 'center', fillType: 'color', blendMode: 'normal', opacity: 1,
          size: { units: 'Pixels', value: Math.max(1, Math.round((t.stroke ? t.stroke.w : 0.4) * MM)) }, color: { r: sc.r, g: sc.g, b: sc.b } }] },
      }, b ? { left: b.x, top: b.y, imageData: crop(buf, b) } : {}));
    }
  }

  const g = (name, children, extra = {}) => Object.assign({ name, opened: true, children: children.filter(Boolean) }, extra);
  const paper = { name: 'الورق · Paper', left: 0, top: 0, imageData: { width: W, height: H, data: new Uint8ClampedArray(W * H * 4).fill(255) } };
  const children = [
    paper,
    g('الأشكال والمساحات اللونية · Shapes & colour fields', [pixelLayer('الأشكال · Shapes', shapes)]),
    renders.length ? g('المجسمات ثلاثية الأبعاد · 3D renders', renders) : null,
    chips.length ? g('الشارات · Label pills', chips) : null,
    outlines.length ? g('الأرقام المفرّغة · Outline numerals', outlines) : null,
    g('النصوص القابلة للتحرير · Editable text', [orphans ? pixelLayer('تفاصيل نصية إضافية · Extra text details', orphanBuf) : null, ...textLayers.reverse()]),
    g('نسخة نقطية من النصوص (احتياط) · Text — flattened backup', [pixelLayer('النص كصورة · Text pixels', text)], { hidden: true, opened: false }),
  ].filter(Boolean);
  const b = BLEED * MM;
  const psd = {
    width: W, height: H, imageData: { width: W, height: H, data: composite }, children,
    imageResources: {
      resolutionInfo: { horizontalResolution: DPI, horizontalResolutionUnit: 'PPI', widthUnit: 'Centimeters', verticalResolution: DPI, verticalResolutionUnit: 'PPI', heightUnit: 'Centimeters' },
      gridAndGuidesInformation: { grid: { horizontal: 576, vertical: 576 }, guides: [
        { location: b, direction: 'vertical' }, { location: W - b, direction: 'vertical' },
        { location: b, direction: 'horizontal' }, { location: H - b, direction: 'horizontal' }] },
    },
  };
  const buf = writePsd(psd, { compress: true, noBackground: false });
  const out = path.join(outDir, tag + '.psd'); fs.writeFileSync(out, Buffer.from(buf));
  return { out, size: buf.byteLength, texts: textLayers.length, renders: renders.length, chips: chips.length, outlines: outlines.length, orphans };
}

// Live type: point text, one paragraph per rendered line, anchored on the first baseline.
function typeData(t, colorOverride) {
  const font = psName(t.font, t.weight); const m = METRICS[font] || { asc: 1, desc: .25, gap: 0 };
  const sizePt = t.size, sizePx = sizePt / 72 * DPI;                 // Photoshop stores type size in px at 72 ppi units
  const lhPt = t.lh || (m.asc + m.desc + m.gap) * sizePt; const lhPx = lhPt / 72 * DPI;
  const half = (lhPt - (m.asc + m.desc) * sizePt) / 2;              // CSS half-leading (pt)
  const baselineMM = t.inner.y + (half + m.asc * sizePt) * 0.3528;
  const rtl = t.dir === 'rtl';
  let align = t.align; if (align === 'start') align = rtl ? 'right' : 'left'; if (align === 'end') align = rtl ? 'left' : 'right';
  if (!['left', 'right', 'center'].includes(align)) align = rtl ? 'right' : 'left';
  const ax = align === 'right' ? t.inner.x + t.inner.w : align === 'center' ? t.inner.x + t.inner.w / 2 : t.inner.x;
  const lines = (t.lines && t.lines.length ? t.lines : [t.text.trim()]).map(s => {
    // keep the reading order of mixed Arabic/Latin/digit lines inside an RTL embedding
    return rtl && RTL_STRONG.test(s) && LTR_OR_DIGIT.test(s) ? '‫' + s + '‬' : s;
  });
  const c = colorOverride || parseColor(t.color);
  const lsMM = (t.ls || 0) * (25.4 / 96);
  return {
    text: lines.join('\n'),
    transform: [1, 0, 0, 1, ax * MM, baselineMM * MM],
    antiAlias: 'smooth', shapeType: 'point',
    style: {
      font: { name: font }, fontSize: sizePx, autoLeading: false, leading: lhPx,
      tracking: sizePt ? Math.round(lsMM / 0.3528 / sizePt * 1000) : 0,
      fillColor: { r: c.r, g: c.g, b: c.b }, autoKerning: true, ligatures: true,
    },
    paragraphStyle: { justification: align, everyLineComposer: false, autoHyphenate: false },
  };
}

fs.mkdirSync(outDir, { recursive: true });
const dirs = fs.readdirSync(srcDir).filter(d => fs.existsSync(path.join(srcDir, d, 'layout.json'))).sort();
let total = 0;
for (const d of dirs) {
  const name = d.replace(/^\d+_/, ''); if (re && !re.test(name)) continue;
  const r = buildPage(path.join(srcDir, d), d); total += r.size;
  console.log(`${d}.psd  ${(r.size / 1048576).toFixed(1)} MB  text:${r.texts} renders:${r.renders} chips:${r.chips} outline:${r.outlines}${r.orphans ? ' orphanPx:' + r.orphans : ''}`);
}
console.log('total', (total / 1048576).toFixed(1), 'MB');
