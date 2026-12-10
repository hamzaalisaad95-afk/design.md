// 3D renderer for the encyclopedia: turns the original 2D marks into lit 3D objects.
import * as THREE from 'three';
import { SVGLoader } from 'three/addons/loaders/SVGLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;
renderer.setClearColor(0x000000, 0);
document.body.appendChild(renderer.domElement);
const pmrem = new THREE.PMREMGenerator(renderer);
const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const MARKS = await (await fetch('/build/marks.json')).json();
window.MARKS = MARKS;

// ---------- materials ----------
const C = (c) => new THREE.Color(c);
export const mat = {
  gloss: (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.22, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.08, ...o }),
  satin: (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.45, metalness: 0, clearcoat: 0.4, clearcoatRoughness: 0.3, ...o }),
  matte: (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.88, metalness: 0, sheen: 0.7, sheenRoughness: 0.7, sheenColor: C('#ffffff').multiplyScalar(0.25), ...o }),
  metal: (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.2, metalness: 1, ...o }),
  chrome: (c = '#ffffff', o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.04, metalness: 1, ...o }),
  glass: (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: C(c), roughness: 0.05, metalness: 0, transmission: 1, thickness: 1.6, ior: 1.5, clearcoat: 1, clearcoatRoughness: 0.02, attenuationColor: C(c), attenuationDistance: 8, ...o }),
  neon: (c) => { const m = new THREE.MeshBasicMaterial({ color: C(c) }); m.toneMapped = false; return m; },
};
window.mat = mat;
function cls(hex) {
  const hsl = {}; C(hex).getHSL(hsl, THREE.SRGBColorSpace);
  if (hsl.l > 0.86) return 'L';
  if (hsl.l < 0.27) return 'P';
  const h = hsl.h * 360;
  if (hsl.s > 0.35 && (h < 55 || h > 330)) return 'A';
  return 'S';
}
const SCHEMES = {
  1: { P: () => mat.gloss('#F1EEE6'), S: () => mat.gloss('#62EFD0'), A: () => mat.gloss('#FF7A3D'), L: () => mat.gloss('#16206E') },
  2: { P: () => mat.gloss('#111418'), S: () => mat.gloss('#FFFFFF'), A: () => mat.gloss('#FFC83D'), L: () => mat.gloss('#FFF4E6') },
  3: { P: () => mat.metal('#F2C56C', { roughness: 0.16 }), S: () => mat.metal('#C9963F', { roughness: 0.3 }), A: () => mat.gloss('#D8432A'), L: () => mat.gloss('#F4EAD3') },
  4: { P: () => mat.gloss('#F1EEE6'), S: () => mat.gloss('#0E1B20'), A: () => mat.gloss('#FFD23F'), L: () => mat.gloss('#0E1B20') },
  5: { P: () => mat.chrome(), S: () => mat.gloss('#8E6BFF'), A: () => mat.gloss('#FF3D8B'), L: () => mat.gloss('#FFFFFF') },
  6: { P: () => mat.gloss('#0E1216'), S: () => mat.gloss('#2E3BFF'), A: () => mat.gloss('#FF5B37'), L: () => mat.gloss('#FFFFFF') },
  orig: null,
};
function schemeMat(scheme, hex, cache) {
  if (!scheme) { cache[hex] ??= mat.gloss(hex); return cache[hex]; }
  const k = cls(hex); cache[k] ??= scheme[k](); return cache[k];
}

// ---------- path helpers ----------
function parseD(d) {
  const toks = d.match(/[MLCHVZ]|-?\d*\.?\d+(?:e-?\d+)?/g); let i = 0, cmd = null;
  const subs = []; let cur = null, x = 0, y = 0, sx = 0, sy = 0;
  const num = () => parseFloat(toks[i++]);
  while (i < toks.length) {
    if (/[MLCHVZ]/.test(toks[i])) cmd = toks[i++];
    if (cmd === 'M') { x = num(); y = num(); sx = x; sy = y; cur = { segs: [], closed: false, start: [x, y] }; subs.push(cur); cmd = 'L'; }
    else if (cmd === 'L') { const nx = num(), ny = num(); cur.segs.push(['L', [x, y], [nx, ny]]); x = nx; y = ny; }
    else if (cmd === 'H') { const nx = num(); cur.segs.push(['L', [x, y], [nx, y]]); x = nx; }
    else if (cmd === 'V') { const ny = num(); cur.segs.push(['L', [x, y], [x, ny]]); y = ny; }
    else if (cmd === 'C') { const a = [num(), num()], b = [num(), num()], e = [num(), num()]; cur.segs.push(['C', [x, y], a, b, e]); x = e[0]; y = e[1]; }
    else if (cmd === 'Z') { if (Math.hypot(x - sx, y - sy) > 0.01) cur.segs.push(['L', [x, y], [sx, sy]]); cur.closed = true; x = sx; y = sy; cmd = null; }
    else i++;
  }
  return subs.filter(s => s.segs.length);
}
const V3 = (p, z = 0) => new THREE.Vector3(p[0], -p[1], z);
function tubeFromSub(sub, r, z, material) {
  const cp = new THREE.CurvePath();
  for (const s of sub.segs) {
    if (s[0] === 'L') cp.add(new THREE.LineCurve3(V3(s[1], z), V3(s[2], z)));
    else cp.add(new THREE.CubicBezierCurve3(V3(s[1], z), V3(s[2], z), V3(s[3], z), V3(s[4], z)));
  }
  const g = new THREE.Group();
  const nseg = Math.max(48, sub.segs.length * 28);
  const tube = new THREE.Mesh(new THREE.TubeGeometry(cp, nseg, r, 24, false), material);
  g.add(tube);
  const sph = new THREE.SphereGeometry(r, 24, 16);
  const joints = [];
  sub.segs.forEach((s, k) => { if (k === 0 || s[0] === 'L' || sub.segs[k - 1][0] === 'L') joints.push(s[1]); });
  joints.push(sub.segs[sub.segs.length - 1].at(-1));
  for (const p of joints) { const m = new THREE.Mesh(sph, material); m.position.copy(V3(p, z)); g.add(m); }
  return g;
}

// ---------- mark builder ----------
function svgShapes(dList) {
  let svg = '<svg xmlns="http://www.w3.org/2000/svg"><g transform="scale(1,-1)">';
  dList.forEach(({ d, evenodd, tf }) => {
    const t = tf ? ` transform="matrix(${tf[0]},0,0,${tf[0]},${tf[1]},${tf[2]})"` : '';
    svg += `<path d="${d}" fill="#000" fill-rule="${evenodd ? 'evenodd' : 'nonzero'}"${t}/>`;
  });
  svg += '</g></svg>';
  const data = new SVGLoader().parse(svg);
  return data.paths.map(p => SVGLoader.createShapes(p));
}
export function buildMark(key, o = {}) {
  const m = MARKS[key];
  const scheme = o.scheme === undefined ? SCHEMES[o.section] : (typeof o.scheme === 'object' ? o.scheme : SCHEMES[o.scheme]);
  const cache = {};
  const items = [];
  m.els.forEach((e, i) => { if (!(o.skip || []).includes(i)) items.push({ ...e, idx: i }); });
  m.texts.forEach((t, j) => { if (t.kind === 'text' && !o.noText && !(o.skipText || []).includes(j)) items.push({ ...t, kind: 'tfill', idx: 'T' + j }); });
  // overall size
  let bx = [1e9, 1e9, -1e9, -1e9];
  for (const it of items) if (it.bbox) bx = [Math.min(bx[0], it.bbox[0]), Math.min(bx[1], it.bbox[1]), Math.max(bx[2], it.bbox[2]), Math.max(bx[3], it.bbox[3])];
  const fillItems = items.filter(it => it.kind === 'fill' || it.kind === 'tfill');
  const shapes = svgShapes(fillItems.map(it => ({ d: it.d, evenodd: it.evenodd, tf: it.kind === 'tfill' ? it.tf : null })));
  const group = new THREE.Group();
  let tmpBox = new THREE.Box3();
  // first pass to find size including texts
  const geoms = fillItems.map((it, k) => new THREE.ShapeGeometry(shapes[k]));
  for (const g of geoms) { g.computeBoundingBox(); tmpBox.union(g.boundingBox); g.dispose(); }
  for (const it of items) if (it.kind === 'stroke' && it.bbox) tmpBox.union(new THREE.Box3(new THREE.Vector3(it.bbox[0], -it.bbox[3], 0), new THREE.Vector3(it.bbox[2], -it.bbox[1], 0)));
  const size = tmpBox.getSize(new THREE.Vector3());
  const maxDim = Math.max(size.x, size.y);
  const depth = (o.depthK ?? 0.15) * maxDim;
  const zStep = depth * (o.zStepK ?? 0.1);
  let fi = 0;
  items.forEach((it, order) => {
    const ov = (o.el || {})[it.idx] || {};
    let material = ov.mat ? ov.mat() : (o.allMat ? o.allMat(it, order) : schemeMat(scheme, it.color, cache));
    const z = order * zStep + (ov.z || 0) * depth;
    if (it.kind === 'fill' || it.kind === 'tfill') {
      const sh = shapes[fi++];
      const bw = it.bbox ? Math.min(it.bbox[2] - it.bbox[0], it.bbox[3] - it.bbox[1]) : maxDim * 0.1;
      let dep = depth * (ov.depthK ?? (it.kind === 'tfill' ? (o.textDepthK ?? 0.85) : 1));
      if (it.kind === 'tfill' && !ov.depthK) dep = Math.min(dep, (it.size || 12) * 0.5);
      if (o.voxel && it.bbox && it.kind === 'fill') dep = bw * (o.voxel.k ?? 1) * (o.voxel.rand ? (0.5 + 1.6 * rand(order)) : 1);
      const th = it.kind === 'tfill' ? (it.size || 12) : bw;
      const bev = Math.min(dep * 0.22, th * (it.kind === 'tfill' ? 0.035 : 0.09), maxDim * 0.014) * (o.bevelK ?? 1);
      const geo = new THREE.ExtrudeGeometry(sh, { depth: dep, bevelEnabled: bev > 0.01, bevelThickness: bev, bevelSize: bev * 0.9, bevelSegments: o.bevelSegs ?? 5, curveSegments: 36 });
      const mesh = new THREE.Mesh(geo, material);
      mesh.position.z = z + (o.voxel && o.voxel.center ? -dep / 2 : 0);
      mesh.castShadow = true; mesh.userData.item = it; group.add(mesh);
      if (it.stroke && !o.noFillStroke) {
        for (const sub of parseD(it.d)) group.add(tubeFromSub(sub, Math.max(it.width / 2, maxDim * 0.004), z + dep + 0.01, schemeMat(scheme, it.stroke, cache)));
      }
    } else if (it.kind === 'stroke') {
      const r = Math.max((it.width / 2) * (o.strokeK ?? 1.15), maxDim * (o.minStrokeK ?? 0.005));
      for (const sub of parseD(it.d)) { const t = tubeFromSub(sub, r, z + r, material); t.traverse(c => c.castShadow = true); group.add(t); }
    }
  });
  return group;
}
let seed = 1;
function rand(i) { const x = Math.sin((i + 1) * 12.9898 + seed * 78.233) * 43758.5453; return x - Math.floor(x); }

// ---------- stage / camera ----------
export function stage(obj, o = {}) {
  const scene = new THREE.Scene();
  scene.environment = envTex;
  scene.environmentIntensity = o.env ?? 0.45;
  const pivot = new THREE.Group();
  pivot.add(obj);
  // normalise: centre & scale to 10 units
  let box = new THREE.Box3().setFromObject(obj);
  const sz = box.getSize(new THREE.Vector3()), ctr = box.getCenter(new THREE.Vector3());
  obj.position.sub(new THREE.Vector3(ctr.x, box.min.y, ctr.z));
  const s = (o.size ?? 10) / Math.max(sz.x, sz.y, sz.z * 0.6);
  pivot.scale.setScalar(s);
  pivot.rotation.set(o.pitch ?? 0, o.yaw ?? -0.38, o.roll ?? 0);
  pivot.position.y = o.float ?? 0;
  scene.add(pivot);
  pivot.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(pivot);
  const groundY = Math.min(0, box.min.y);
  // lights
  const key = new THREE.DirectionalLight(0xfff6ec, o.key ?? 3.0);
  const yw = o.yaw ?? -0.38; key.position.set(o.lx ?? (yw < 0 ? 9 : -9), 14, o.lz ?? 8);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  key.shadow.radius = o.shadowBlur ?? 10; key.shadow.blurSamples = 24; key.shadow.bias = -0.0004;
  const sc = key.shadow.camera; sc.left = -16; sc.right = 16; sc.top = 16; sc.bottom = -16; sc.near = 0.5; sc.far = 60;
  key.target.position.set(0, 0, 0); scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(o.rimColor ?? 0xffffff, o.rim ?? 1.1); rim.position.set(yw < 0 ? -10 : 10, 8, -7); scene.add(rim);
  scene.add(new THREE.HemisphereLight(o.tint ?? 0xdfe6ff, 0x141414, o.hemi ?? 0.45));
  if (o.tint) { const fl = new THREE.DirectionalLight(o.tint, o.fill ?? 0.9); fl.position.set(yw < 0 ? -10 : 10, 2, 6); scene.add(fl); }
  if (o.ground !== false) {
    const g = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.ShadowMaterial({ opacity: o.shadow ?? 0.3 }));
    g.rotation.x = -Math.PI / 2; g.position.y = groundY - 0.001; g.receiveShadow = true; scene.add(g);
  }
  (o.extra || []).forEach(x => scene.add(x));
  return { scene, pivot, box };
}
function fitCamera(scene, box, w, h, o = {}) {
  const cam = new THREE.PerspectiveCamera(o.fov ?? 30, w / h, 0.1, 500);
  const ctr = box.getCenter(new THREE.Vector3());
  if (o.target) ctr.add(new THREE.Vector3(...o.target));
  const elev = o.elev ?? 0.2;
  const dir = new THREE.Vector3(o.camX ?? 0, Math.sin(elev), Math.cos(elev)).normalize();
  const pts = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) pts.push(new THREE.Vector3(x, y, z));
  const margin = o.margin ?? 0.82;
  let lo = 1, hi = 400;
  for (let k = 0; k < 40; k++) {
    const d = (lo + hi) / 2;
    cam.position.copy(ctr).addScaledVector(dir, d); cam.lookAt(ctr); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    let ok = true;
    for (const p of pts) { const q = p.clone().project(cam); if (Math.abs(q.x) > margin || Math.abs(q.y) > margin || q.z > 1) { ok = false; break; } }
    if (ok) hi = d; else lo = d;
  }
  cam.position.copy(ctr).addScaledVector(dir, hi); cam.lookAt(ctr);
  if (o.shift) { cam.position.x += o.shift[0]; cam.position.y += o.shift[1]; }
  return cam;
}
export function shoot(scene, box, w, h, o = {}) {
  renderer.setSize(w, h, false);
  const cam = fitCamera(scene, box, w, h, o);
  renderer.toneMappingExposure = o.exposure ?? 0.95;
  renderer.render(scene, cam);
  const url = renderer.domElement.toDataURL('image/png');
  scene.traverse(c => { if (c.geometry) c.geometry.dispose(); });
  return url;
}

// ---------- jobs ----------
import { CUSTOM, SPECIAL } from './custom.js';
window.renderJob = async (job) => {
  seed = job.seed ?? 1;
  const spec = { ...(SPECIAL[job.key] || {}), ...(job.o || {}) };
  let obj, so = { yaw: job.yaw, tint: job.tint, ...spec.stage };
  if (CUSTOM[job.key]) obj = await CUSTOM[job.key]({ THREE, mat, buildMark, RoundedBoxGeometry, job, spec, rand });
  else obj = buildMark(job.mark || job.key, { section: job.section, ...spec });
  if (obj.userData.stage) so = { ...so, ...obj.userData.stage };
  const { scene, box } = stage(obj, so);
  return shoot(scene, box, job.w, job.h, { ...(spec.cam || {}), ...(obj.userData.cam || {}), ...(job.cam || {}) });
};
window.ready = true;
