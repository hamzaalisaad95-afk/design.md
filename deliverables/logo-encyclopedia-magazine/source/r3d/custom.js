// Per-category overrides (SPECIAL) and fully custom 3D builders (CUSTOM).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mat } from './scene.js';

const PAL = { cobalt: '#2E3BFF', coral: '#FF5B37', lime: '#D4FF3A', ink: '#121316', cream: '#F1EEE6', mint: '#62EFD0', pink: '#FF3D8B', purple: '#8E6BFF', yellow: '#FFC83D', gold: '#F2C56C' };
const shadowy = (o) => { o.traverse(c => { if (c.isMesh) { c.castShadow = true; c.receiveShadow = true; } }); return o; };
const mesh = (g, m, p = [0, 0, 0], r = [0, 0, 0]) => { const x = new THREE.Mesh(g, m); x.position.set(...p); x.rotation.set(...r); return x; };
const rbox = (w, h, d, rad = 0.12, m) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 6, rad), m);
function extrudeShape(pts, depth, m, bevel = 0.08) {
  const s = new THREE.Shape(pts.map(p => new THREE.Vector2(...p)));
  return new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 6, curveSegments: 48 }), m);
}
function ringShape(r1, r2) { const s = new THREE.Shape(); s.absarc(0, 0, r2, 0, Math.PI * 2, false); const h = new THREE.Path(); h.absarc(0, 0, r1, 0, Math.PI * 2, true); s.holes.push(h); return s; }
function tubeLine(points, r, m) {
  const c = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)), false, 'catmullrom', 0.05);
  const g = new THREE.Group(); g.add(new THREE.Mesh(new THREE.TubeGeometry(c, 200, r, 24, false), m));
  for (const p of [points[0], points.at(-1)]) g.add(mesh(new THREE.SphereGeometry(r, 24, 16), m, p));
  return g;
}

// ---------- 2D mark → SVG → texture (for mockups) ----------
export function markSVG(key, o = {}) {
  const m = window.MARKS[key];
  const rec = o.recolor || (c => c);
  let b = [1e9, 1e9, -1e9, -1e9];
  const grow = (bb) => { b = [Math.min(b[0], bb[0]), Math.min(b[1], bb[1]), Math.max(b[2], bb[2]), Math.max(b[3], bb[3])]; };
  let body = '';
  for (const e of m.els) {
    grow(e.bbox);
    if (e.kind === 'fill') body += `<path d="${e.d}" fill="${rec(e.color)}" fill-rule="${e.evenodd ? 'evenodd' : 'nonzero'}"${e.stroke ? ` stroke="${rec(e.stroke)}" stroke-width="${e.width}"` : ''}/>`;
    else body += `<path d="${e.d}" fill="none" stroke="${rec(e.color)}" stroke-width="${e.width}" stroke-linecap="round" stroke-linejoin="round"/>`;
  }
  for (const t of m.texts) {
    if (t.kind !== 'text' || (o.skipText || []).includes(t.text)) continue;
    const [s, tx, ty] = t.tf; body += `<path transform="matrix(${s},0,0,${s},${tx},${ty})" d="${t.d}" fill="${rec(t.color)}"/>`;
    if (t.bbox) grow(t.bbox);
  }
  const pad = o.pad ?? 0.18, w = b[2] - b[0], h = b[3] - b[1];
  let vw = w * (1 + 2 * pad), vh = h * (1 + 2 * pad);
  const ar = o.aspect ?? (vw / vh);
  if (vw / vh < ar) vw = vh * ar; else vh = vw / ar;
  const vx = b[0] + w / 2 - vw / 2 + (o.dx ?? 0) * vw, vy = b[1] + h / 2 - vh / 2 + (o.dy ?? 0) * vh;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vx} ${vy} ${vw} ${vh}" width="${o.px ?? 1600}" height="${Math.round((o.px ?? 1600) / ar)}"><rect x="${vx}" y="${vy}" width="${vw}" height="${vh}" fill="${o.bg ?? 'none'}"/>${o.extra ?? ''}${body}</svg>`;
}
// texts in study marks have no bbox stored; derive from tf (text drawn around centre)
async function svgTexture(svg) {
  const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  await img.decode();
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  cv.getContext('2d').drawImage(img, 0, 0);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function texMat(tex, o = {}) { return new THREE.MeshPhysicalMaterial({ map: tex, roughness: o.rough ?? 0.55, clearcoat: o.cc ?? 0.15, clearcoatRoughness: 0.4 }); }

// ---------- SPECIAL: options merged into buildMark ----------
export const SPECIAL = {
  c36: { allMat: (it) => mat.matte(({ '#F2B6A0': '#FFB59A' })[it.color] || (it.color === '#FFFFFF' ? '#FFF3E8' : '#FF9A7A'), { roughness: 0.95 }), bevelK: 3, depthK: 0.22 },
  c37: { el: { 0: { mat: () => mat.neon('#FF4EAF') }, 1: { mat: () => mat.neon('#59F4E9') }, 2: { mat: () => mat.gloss('#12152D') } }, stage: { env: 0.3 } },
  c41: { voxel: { k: 1 } },
  c45: { zStepK: 0.9, depthK: 0.08 },
  c46: { voxel: { k: 0.9 }, noText: true, cam: { elev: 0.5 } },
  c49: { voxel: { k: 1, rand: true }, noText: true, cam: { elev: 0.5 } },
  study1: { scheme: 'orig' }, study2: { scheme: 'orig' }, study3: { scheme: 'orig', strokeK: 1.0 }, study4: { scheme: 'orig' },
  about: { scheme: 'orig', depthK: 0.12 },
};
const NUMCOL = { 1: ['#F1EEE6', '#FF5B37'], 2: ['#121316', '#F1EEE6'], 3: ['metal:#F2C56C', 'gloss:#D8432A'], 4: ['#F1EEE6', '#FFD23F'], 5: ['chrome', '#FF3D8B'], 6: ['#121316', '#2E3BFF'] };
const mk = (s) => s === 'chrome' ? mat.chrome('#ffffff', { roughness: 0.06 }) : s.startsWith('metal:') ? mat.metal(s.slice(6), { roughness: 0.18 }) : mat.gloss(s.replace('gloss:', ''));
for (let i = 1; i <= 6; i++) SPECIAL['num0' + i] = { scheme: 'orig', el: { T0: { mat: () => mk(NUMCOL[i][0]) }, T1: { mat: () => mk(NUMCOL[i][1]) } }, depthK: 0.32, textDepthK: 1, bevelK: 1.6, zStepK: 0.4 };
SPECIAL.num50 = { scheme: 'orig', el: { T0: { mat: () => mat.gloss('#FF5B37') }, T1: { mat: () => mat.chrome('#ffffff', { roughness: 0.05 }) } }, depthK: 0.34, textDepthK: 1, bevelK: 1.6, zStepK: 0.5 };
for (const [k, c] of [['w_theory', '#2E3BFF'], ['w_studies', '#FF5B37'], ['w_delivery', '#121316'], ['w_logo', '#F1EEE6']]) SPECIAL[k] = { scheme: 'orig', allMat: () => mat.gloss(c), depthK: 0.2, textDepthK: 1, bevelK: 1.4 };

// ---------- CUSTOM builders ----------
export const CUSTOM = {
  // glass: a frosted transmissive disc in front of a solid disc
  c35: () => {
    const g = new THREE.Group();
    const back = mesh(new THREE.CylinderGeometry(2.6, 2.6, 0.7, 96), mat.gloss('#4479E1'), [-1.2, 2.8, -1.2], [Math.PI / 2, 0, 0]);
    const glass = mesh(new THREE.CylinderGeometry(2.4, 2.4, 0.9, 96), mat.glass('#E8D9FF', { roughness: 0.12, thickness: 2.2, attenuationDistance: 3 }), [1.3, 2.6, 0.6], [Math.PI / 2, 0, 0]);
    const ring = mesh(new THREE.TorusGeometry(1.3, 0.12, 24, 96), mat.chrome('#E0F7FF'), [1.3, 2.6, 1.3]);
    g.add(back, glass, ring); return shadowy(g);
  },
  // gradient: thick ring with a purple→pink→amber vertex-colour sweep
  c39: () => {
    const geo = new THREE.TorusGeometry(3, 1.15, 96, 256);
    const col = [], cs = [new THREE.Color('#5B3BFF'), new THREE.Color('#FF3D8B'), new THREE.Color('#FFB23D')];
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let a = (Math.atan2(p.getY(i), p.getX(i)) + Math.PI) / (2 * Math.PI); a = a < 0.5 ? a * 2 : (1 - a) * 2;
      const c = a < 0.5 ? cs[0].clone().lerp(cs[1], a * 2) : cs[1].clone().lerp(cs[2], (a - 0.5) * 2);
      c.convertSRGBToLinear(); col.push(c.r, c.g, c.b);
    }
    geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    const m = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.1 });
    const g = new THREE.Group(); g.add(mesh(geo, m, [0, 4.2, 0], [0.12, 0, 0])); return shadowy(g);
  },
  // chrome: mirror triangle prism + sphere
  c40: () => {
    const g = new THREE.Group();
    const tri = mesh(new THREE.CylinderGeometry(3.4, 3.4, 1.3, 3, 1), mat.chrome('#f4f6ff', { roughness: 0.05 }), [0, 3.0, 0], [Math.PI / 2, 0, 0]);
    tri.rotation.z = Math.PI; g.add(tri);
    g.add(mesh(new THREE.SphereGeometry(0.9, 64, 32), mat.chrome('#cfd8ff', { roughness: 0.08 }), [2.6, 0.9, 1.8]));
    g.userData.stage = { env: 1.1 };
    return shadowy(g);
  },
  // low poly: faceted gem with per-face colours
  c43: () => {
    let geo = new THREE.IcosahedronGeometry(3, 1).toNonIndexed();
    const p = geo.attributes.position, col = [];
    const pal = ['#8E6BFF', '#FF3D8B', '#5B3BFF', '#2A1F55', '#C8B8FF', '#FF7AB8'].map(c => new THREE.Color(c).convertSRGBToLinear());
    for (let f = 0; f < p.count / 3; f++) {
      const y = (p.getY(f * 3) + p.getY(f * 3 + 1) + p.getY(f * 3 + 2)) / 3, x = (p.getX(f * 3) + p.getX(f * 3 + 1) + p.getX(f * 3 + 2)) / 3;
      const c = pal[Math.abs(Math.floor((y + 3) * 0.9 + (x > 0 ? 3 : 0) + f * 0.37)) % pal.length];
      for (let k = 0; k < 3; k++) col.push(c.r, c.g, c.b);
    }
    geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    geo.computeVertexNormals();
    const g = new THREE.Group(); g.add(mesh(geo, new THREE.MeshPhysicalMaterial({ vertexColors: true, flatShading: true, roughness: 0.35, clearcoat: 0.6 }), [0, 3, 0], [0.3, 0.4, 0]));
    return shadowy(g);
  },
  // isometric: stacked cubes seen through a near-orthographic lens
  c42: () => {
    const g = new THREE.Group(), m1 = mat.gloss('#8E6BFF'), m2 = mat.chrome('#ffffff', { roughness: 0.12 }), m3 = mat.gloss('#FF3D8B');
    [[0, 0, 0, m1], [2.2, 0, 0, m2], [0, 0, 2.2, m2], [0, 2.2, 0, m3], [2.2, 0, 2.2, m1]].forEach(([x, y, z, m]) => { const b = rbox(2.1, 2.1, 2.1, 0.12, m); b.position.set(x, y + 1.05, z); g.add(b); });
    g.userData.stage = { yaw: 0.785 }; g.userData.cam = { fov: 9, elev: 0.6155 };
    return shadowy(g);
  },
  // neumorphism: soft plate with a raised button and an inset ring
  c44: () => {
    const g = new THREE.Group(), base = '#E3E7E8';
    g.add(rbox(8, 1, 8, 0.45, mat.matte(base, { sheen: 0 })));
    const btn = rbox(4.6, 1.0, 4.6, 0.48, mat.matte(base, { sheen: 0 })); btn.position.y = 0.95; g.add(btn);
    const s = ringShape(0.9, 1.25); const ring = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.18, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 4, curveSegments: 64 }), mat.gloss('#8E6BFF'));
    ring.rotation.x = -Math.PI / 2; ring.position.y = 1.45; g.add(ring);
    g.userData.stage = { pitch: 0.0 }; g.userData.cam = { elev: 0.62 };
    return shadowy(g);
  },

  // ---------- theory / section objects ----------
  t1: () => { // logo ⊂ identity ⊂ brand: tiered discs
    const g = new THREE.Group();
    [[4.6, 0.8, PAL.cobalt], [3.2, 1.6, PAL.cream], [1.7, 2.6, PAL.coral]].forEach(([r, h, c]) => g.add(mesh(new THREE.CylinderGeometry(r, r, h, 96), mat.gloss(c), [0, h / 2, 0])));
    g.add(mesh(new THREE.SphereGeometry(0.75, 48, 32), mat.gloss(PAL.lime), [0, 3.35, 0]));
    g.userData.cam = { elev: 0.5 }; return shadowy(g);
  },
  t2: () => { // seals → print → screen: rising steps
    const g = new THREE.Group(), cols = [PAL.gold, PAL.coral, PAL.cobalt, PAL.ink];
    cols.forEach((c, i) => { const b = rbox(2, 1 + i * 1.1, 2, 0.18, i === 0 ? mat.metal(c, { roughness: 0.2 }) : mat.gloss(c)); b.position.set(i * 2.25 - 3.4, (1 + i * 1.1) / 2, 0); g.add(b); });
    g.add(mesh(new THREE.CylinderGeometry(0.7, 0.7, 0.35, 64), mat.metal(PAL.gold, { roughness: 0.15 }), [-3.4, 1.18, 0]));
    g.add(mesh(new THREE.TorusGeometry(0.55, 0.16, 24, 64), mat.gloss(PAL.cream), [-1.15, 2.4, 0], [Math.PI / 2, 0, 0]));
    g.add(rbox(1.3, 0.25, 1.3, 0.08, mat.gloss(PAL.lime))); g.children.at(-1).position.set(1.1, 3.43, 0);
    const scr = rbox(1.5, 1.0, 0.12, 0.05, mat.gloss(PAL.mint)); scr.position.set(3.4, 5.2, 0); g.add(scr);
    g.userData.stage = { yaw: -0.5 }; return shadowy(g);
  },
  t3: () => { // brief: clipboard + pencil
    const g = new THREE.Group();
    const board = rbox(6, 0.3, 8, 0.15, mat.gloss(PAL.cobalt)); board.position.y = 0.15; g.add(board);
    const paper = rbox(5.2, 0.08, 6.8, 0.04, mat.matte('#FBFAF6', { sheen: 0 })); paper.position.set(0, 0.36, 0.3); g.add(paper);
    for (let i = 0; i < 6; i++) { const l = rbox(i % 3 === 0 ? 2.2 : 3.8, 0.06, 0.22, 0.03, mat.gloss(i % 3 === 0 ? PAL.coral : '#C9CCD6')); l.position.set(1.6 - (i % 3 === 0 ? 2.2 : 3.8) / 2 + 0.3, 0.43, -2.2 + i * 0.95); g.add(l); }
    const clip = rbox(2.4, 0.5, 0.9, 0.18, mat.metal('#d9dbe2', { roughness: 0.25 })); clip.position.set(0, 0.55, -3.7); g.add(clip);
    const pen = new THREE.Group();
    pen.add(mesh(new THREE.CylinderGeometry(0.28, 0.28, 5.5, 6), mat.gloss(PAL.yellow)));
    pen.add(mesh(new THREE.ConeGeometry(0.28, 0.9, 6), mat.matte('#E8C9A0'), [0, -3.2, 0], [Math.PI, 0, 0]));
    pen.add(mesh(new THREE.ConeGeometry(0.1, 0.33, 12), mat.gloss(PAL.ink), [0, -3.55, 0], [Math.PI, 0, 0]));
    pen.add(mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.6, 24), mat.gloss(PAL.pink), [0, 3.05, 0]));
    pen.rotation.set(Math.PI / 2, 0, 0.7); pen.position.set(2.2, 0.75, 1.2); g.add(pen);
    g.userData.cam = { elev: 0.85 }; g.userData.stage = { yaw: 0.35 }; return shadowy(g);
  },
  t4: () => { // grid & optical correction
    const g = new THREE.Group();
    g.add(rbox(8, 0.4, 8, 0.12, mat.gloss(PAL.cream))); g.children[0].position.y = 0.2;
    const lm = mat.gloss('#B9BDCB');
    for (let i = -3; i <= 3; i++) { const a = rbox(7.6, 0.05, 0.05, 0.02, lm); a.position.set(0, 0.43, i); g.add(a); const b = rbox(0.05, 0.05, 7.6, 0.02, lm); b.position.set(i, 0.43, 0); g.add(b); }
    g.add(mesh(new THREE.TorusGeometry(2, 0.35, 32, 128), mat.gloss(PAL.cobalt), [-0.6, 0.8, 0.4], [Math.PI / 2, 0, 0]));
    g.add(mesh(new THREE.SphereGeometry(0.9, 64, 32), mat.gloss(PAL.coral), [2.1, 1.35, -1.9]));
    const tri = mesh(new THREE.CylinderGeometry(1.3, 1.3, 0.5, 3), mat.gloss(PAL.ink), [2, 0.7, 2]); g.add(tri);
    g.userData.cam = { elev: 0.7 }; return shadowy(g);
  },
  t5: () => { // colour chips fan
    const g = new THREE.Group(), cols = ['#142C34', '#0B766F', '#F05B36', '#D4A650', '#F4F1E8', PAL.cobalt];
    cols.forEach((c, i) => {
      const chip = new THREE.Group(); const card = rbox(1.6, 6, 0.12, 0.08, mat.satin(c)); card.position.y = 3; chip.add(card);
      const lab = rbox(1.4, 0.8, 0.13, 0.05, mat.matte('#FFFFFF')); lab.position.set(0, 0.6, 0.01); chip.add(lab);
      chip.rotation.z = (i - 2.5) * -0.22; chip.position.z = i * 0.15; g.add(chip);
    });
    g.add(mesh(new THREE.CylinderGeometry(0.25, 0.25, 1.4, 32), mat.metal('#cfd2da'), [0, 0.5, 0.4], [Math.PI / 2, 0, 0]));
    return shadowy(g);
  },
  t6: () => { // evaluation bars + tick
    const g = new THREE.Group(), cols = [PAL.cobalt, PAL.coral, PAL.lime, PAL.ink], hs = [3.2, 4.6, 2.4, 5.4];
    hs.forEach((h, i) => { const b = rbox(1.4, h, 1.4, 0.2, mat.gloss(cols[i])); b.position.set(i * 1.9 - 2.85, h / 2, 0); g.add(b); });
    g.add(tubeLine([[-2.2, 6.6, 0.6], [-0.9, 5.4, 0.6], [2.4, 8.2, 0.6]], 0.32, mat.gloss(PAL.mint)));
    return shadowy(g);
  },
  t7: () => { // file folders
    const g = new THREE.Group(), cols = [PAL.cobalt, PAL.coral, PAL.lime, PAL.cream, PAL.ink];
    cols.forEach((c, i) => {
      const f = new THREE.Group(); const body = rbox(5, 3.6, 0.22, 0.12, mat.gloss(c)); f.add(body);
      const tab = rbox(1.6, 0.6, 0.22, 0.12, mat.gloss(c)); tab.position.set(-1.4 + i * 0.6, 1.95, 0); f.add(tab);
      f.position.set(0, 1.8 + i * 0.05, -i * 0.75); f.rotation.x = -0.12; g.add(f);
    });
    g.userData.stage = { yaw: -0.55 }; g.userData.cam = { elev: 0.35 }; return shadowy(g);
  },
  t8: () => { // guidelines book + ruler + square
    const g = new THREE.Group();
    const book = new THREE.Group();
    book.add(rbox(5, 0.9, 6.6, 0.12, mat.matte('#FBFAF6', { sheen: 0 })));
    const cov = rbox(5.2, 0.16, 6.8, 0.08, mat.gloss(PAL.ink)); cov.position.y = 0.52; book.add(cov);
    const cov2 = cov.clone(); cov2.position.y = -0.52; book.add(cov2);
    const spine = rbox(0.3, 1.2, 6.8, 0.1, mat.gloss(PAL.ink)); spine.position.x = -2.55; book.add(spine);
    const strip = rbox(5.21, 0.17, 1.0, 0.05, mat.gloss(PAL.lime)); strip.position.set(0, 0.53, 2.3); book.add(strip);
    book.position.y = 0.62; g.add(book);
    const ruler = rbox(7.5, 0.18, 1.0, 0.06, mat.gloss(PAL.coral)); ruler.position.set(0.6, 1.4, -0.4); ruler.rotation.y = 0.5; g.add(ruler);
    for (let i = 0; i < 14; i++) { const t = rbox(0.05, 0.06, i % 2 ? 0.25 : 0.45, 0.02, mat.gloss(PAL.ink)); t.position.set(-2.6 + i * 0.5, 1.52, 0); t.position.applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.5); t.position.add(new THREE.Vector3(0.6, 0, -0.4 - 0.25)); t.rotation.y = 0.5; g.add(t); }
    g.userData.cam = { elev: 0.75 }; return shadowy(g);
  },
  t9: () => { // shield + lock
    const g = new THREE.Group();
    const pts = []; for (let i = 0; i <= 40; i++) { const t = i / 40; pts.push([-3 + 6 * t, 3.4 - 0.35 * Math.sin(t * Math.PI)]); }
    for (let i = 0; i <= 40; i++) { const t = i / 40; const a = Math.PI * t; pts.push([3 * Math.cos(a * 0.5) * (1 - t * 0.15), -0.2 - 3.6 * Math.sin(a * 0.5)]); }
    for (let i = 0; i <= 40; i++) { const t = i / 40; const a = Math.PI * (1 - t); pts.push([-3 * Math.cos(a * 0.5) * (1 - (1 - t) * 0.15), -0.2 - 3.6 * Math.sin(a * 0.5)]); }
    const sh = extrudeShape(pts, 1.2, mat.gloss(PAL.cobalt), 0.25); sh.position.set(0, 4.2, 0); g.add(sh);
    const body = rbox(2.6, 2.1, 0.8, 0.25, mat.metal(PAL.gold, { roughness: 0.18 })); body.position.set(0, 3.2, 1.8); g.add(body);
    g.add(mesh(new THREE.TorusGeometry(0.85, 0.24, 24, 64, Math.PI), mat.chrome('#e8ecf5'), [0, 4.25, 1.8]));
    g.add(mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.3, 24), mat.gloss(PAL.ink), [0, 3.3, 2.25], [Math.PI / 2, 0, 0]));
    return shadowy(g);
  },
  t10: () => { // capstone: target + arrow on podium
    const g = new THREE.Group();
    [[3.6, PAL.cream], [2.7, PAL.coral], [1.8, PAL.cream], [0.9, PAL.coral]].forEach(([r, c], i) => g.add(mesh(new THREE.CylinderGeometry(r, r, 0.5, 96), mat.gloss(c), [0, 4.2, -0.2 + i * 0.12], [Math.PI / 2, 0, 0])));
    const stand = rbox(2.4, 0.5, 2.4, 0.15, mat.gloss(PAL.ink)); stand.position.y = 0.25; g.add(stand);
    g.add(mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.6, 24), mat.gloss(PAL.ink), [0, 0.6, 0]));
    const arrow = new THREE.Group();
    arrow.add(mesh(new THREE.CylinderGeometry(0.12, 0.12, 5, 24), mat.gloss(PAL.cobalt), [0, 2.5, 0]));
    arrow.add(mesh(new THREE.ConeGeometry(0.3, 0.7, 24), mat.gloss(PAL.cobalt), [0, -0.1, 0], [Math.PI, 0, 0]));
    arrow.add(mesh(new THREE.BoxGeometry(0.9, 0.9, 0.05), mat.gloss(PAL.lime), [0, 4.7, 0], [0, 0, Math.PI / 4]));
    arrow.rotation.set(-1.25, 0, -0.35); arrow.position.set(0.3, 4.3, 0.2); g.add(arrow);
    return shadowy(g);
  },
  books: () => { // references: stack of books
    const g = new THREE.Group(), cols = [PAL.cobalt, PAL.cream, PAL.coral, PAL.ink, PAL.lime, PAL.mint];
    let y = 0;
    cols.forEach((c, i) => { const h = 0.7 + (i % 3) * 0.2; const b = rbox(5.4 - (i % 2) * 0.6, h, 3.8 - (i % 3) * 0.3, 0.1, mat.gloss(c)); b.position.set((i % 2 ? 0.3 : -0.2), y + h / 2, 0); b.rotation.y = (i - 2.5) * 0.09; g.add(b); y += h; });
    g.add(mesh(new THREE.SphereGeometry(0.9, 64, 32), mat.chrome('#ffffff'), [0.2, y + 0.9, 0]));
    return shadowy(g);
  },
  glyphs: () => { // glossary: alphabet blocks
    const g = new THREE.Group(), cols = [PAL.cobalt, PAL.coral, PAL.lime, PAL.cream, PAL.ink, PAL.purple];
    const pos = [[-2.4, 0, 0], [0, 0, 0.3], [2.4, 0, -0.2], [-1.2, 2.2, 0.1], [1.2, 2.2, 0], [0, 4.4, 0.1]];
    pos.forEach((p, i) => { const b = rbox(2.1, 2.1, 2.1, 0.3, mat.gloss(cols[i])); b.position.set(p[0], p[1] + 1.05, p[2]); b.rotation.y = (i % 3 - 1) * 0.25; g.add(b); });
    return shadowy(g);
  },

  // ---------- brand mockups ----------
  mock: async ({ job }) => {
    const S = job.study; // {key, colors:[dark, mid, accent, light], bg}
    const [dark, mid, acc, light] = S.colors;
    const darkSet = new Set(window.MARKS[S.key].els.map(e => e.color).concat(window.MARKS[S.key].texts.map(t => t.color)).filter(c => { const h = {}; new THREE.Color(c).getHSL(h); return h.l < 0.45; }));
    const inv = (c) => darkSet.has(c) ? light : (c.toUpperCase() === S.bg.toUpperCase() ? dark : c);
    const sym = (c) => c; // symbol only (no texts)
    const g = new THREE.Group();
    const T = async (o) => svgTexture(markSVG(S.key, o));
    // poster
    const posterTex = await T({ bg: dark, recolor: inv, aspect: 4 / 5.6, pad: 0.12, px: 1400 });
    const poster = new THREE.Mesh(new THREE.BoxGeometry(4.6, 6.44, 0.08), [mat.gloss(dark), mat.gloss(dark), mat.gloss(dark), mat.gloss(dark), texMat(posterTex, { cc: 0.6 }), mat.gloss(dark)]);
    poster.position.set(-3.2, 3.3, -2.4); poster.rotation.set(-0.1, 0.25, 0); g.add(poster);
    // phone
    const phone = rbox(3.0, 6.1, 0.32, 0.4, mat.gloss('#0c0d10')); phone.position.set(3.0, 3.15, -1.3); phone.rotation.set(-0.12, -0.32, 0); g.add(phone);
    const scrTex = await T({ bg: mid, recolor: (c) => darkSet.has(c) ? light : c, aspect: 2.75 / 5.75, pad: 0.1, px: 1000 });
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(2.75, 5.75), new THREE.MeshBasicMaterial({ map: scrTex, toneMapped: false })); scr.position.z = 0.165; phone.add(scr);
    // box
    const boxTex = await T({ bg: light, aspect: 1, pad: 0.16, px: 1000, skipText: ['V I S U A L', 'I D E N T I T Y'] });
    const side = mat.gloss(acc);
    const box = new THREE.Mesh(new RoundedBoxGeometry(2.7, 2.7, 2.7, 4, 0.06), side);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.6), texMat(boxTex)); face.position.z = 1.351; box.add(face);
    box.position.set(0.2, 1.35, 0.2); box.rotation.y = -0.35; g.add(box);
    // cards
    const cardTex = await T({ bg: light, aspect: 8.5 / 5.5, pad: 0.2, px: 1200 });
    const cardBack = await T({ bg: dark, recolor: inv, aspect: 8.5 / 5.5, pad: 0.3, px: 1200, skipText: ['V I S U A L', 'I D E N T I T Y'] });
    const mkCard = (tex, base) => { const c = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.05, 2.2), [base, base, texMat(tex, { rough: 0.6, cc: 0.1 }), base, base, base]); return c; };
    const c1 = mkCard(cardTex, mat.matte(light)); c1.position.set(-1.0, 0.03, 2.9); c1.rotation.y = 0.25; g.add(c1);
    const c2 = mkCard(cardBack, mat.matte(dark)); c2.position.set(-0.4, 0.09, 2.3); c2.rotation.set(0, -0.12, 0); g.add(c2);
    // accent sphere
    g.add(mesh(new THREE.SphereGeometry(0.55, 48, 32), mat.gloss(acc), [2.3, 0.55, 2.4]));
    g.userData.stage = { yaw: 0, size: 12, env: 0.55 }; g.userData.cam = { elev: 0.38, margin: 0.9 };
    return shadowy(g);
  },
};
