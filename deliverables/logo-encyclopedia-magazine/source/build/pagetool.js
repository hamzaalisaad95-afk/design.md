// Page utilities for the magazine HTML.
//   node build/pagetool.js shots <html> <outdir> <scale> [pageFilter]   -> one PNG per page
//   node build/pagetool.js pdf <html> <out.pdf> <wmm> <hmm>             -> Chromium PDF
//   node build/pagetool.js extract <html> <outdir> <scale> [pageFilter] -> layered material per page:
//        base.png (no text, no images), img_N.png (each image alone, transparent), text.png (text only, transparent), layout.json
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [mode, htmlFile, out, a, b, filt] = process.argv.slice(2);
  const srv = await require('../r3d/server')(8766);
  const br = await chromium.launch();
  const url = 'http://localhost:8766/html/' + htmlFile;
  if (mode === 'pdf') {
    const p = await br.newPage();
    await p.goto(url, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    await p.pdf({ path: out, width: a + 'mm', height: b + 'mm', printBackground: true, preferCSSPageSize: true });
  } else {
    const scale = parseFloat(a); const re = b ? new RegExp(b) : null; const PSD = !!process.env.PSD;
    const ctx = await br.newContext({ deviceScaleFactor: scale, viewport: { width: 900, height: 1200 } });
    const p = await ctx.newPage();
    await p.goto(url, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    await p.addStyleTag({ content: 'html,body{background:transparent!important} .page{margin:0 0 20px 0}' });
    fs.mkdirSync(out, { recursive: true });
    const pages = await p.$$('section.page');
    for (let i = 0; i < pages.length; i++) {
      const name = await pages[i].getAttribute('data-name');
      if (re && !re.test(name)) continue;
      const tag = String(i + 1).padStart(2, '0') + '_' + name;
      if (mode === 'shots') { await pages[i].screenshot({ path: path.join(out, tag + '.png') }); continue; }
      // ---- extract ----
      const dir = path.join(out, tag); fs.mkdirSync(dir, { recursive: true });
      await p.evaluate((n) => { window.scrollTo(0, 0); document.querySelectorAll('.page').forEach((pg, j) => pg.style.display = j === n ? '' : 'none'); }, i);
      const info = await pages[i].evaluate((pg) => {
        const R = pg.getBoundingClientRect(); const px2mm = 210 / pg.querySelector('.trim').getBoundingClientRect().width;
        const rel = (r) => ({ x: (r.left - R.left) * px2mm, y: (r.top - R.top) * px2mm, w: r.width * px2mm, h: r.height * px2mm });
        const texts = [...pg.querySelectorAll('.t')].map((el, k) => {
          el.dataset.k = k; const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
          // content box (excluding padding) for text placement
          const pl = parseFloat(cs.paddingLeft), pt = parseFloat(cs.paddingTop), pr = parseFloat(cs.paddingRight), pb = parseFloat(cs.paddingBottom);
          const rng = document.createRange(); rng.selectNodeContents(el); const lines = [...rng.getClientRects()];
          const tops = [...new Set(lines.map(l => Math.round(l.top)))];
          let lns = [el.textContent.trim()];
          if (tops.length > 1) {
            lns = []; let cur = '', lastTop = null; const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let nd;
            while ((nd = tw.nextNode())) for (let q = 0; q < nd.length; q++) {
              const rr = document.createRange(); rr.setStart(nd, q); rr.setEnd(nd, q + 1); const rs = rr.getClientRects();
              const tp = rs.length ? rs[0].top : null;
              if (tp !== null && lastTop !== null && Math.abs(tp - lastTop) > 2) { lns.push(cur); cur = ""; }
              if (tp !== null) lastTop = tp; cur += nd.data[q];
            }
            lns.push(cur); lns = lns.map(s => s.trim()).filter(s => s.length);
          }
          return { k, text: el.textContent, lines: lns, cls: el.className, box: rel(r), inner: rel(new DOMRect(r.left + pl, r.top + pt, r.width - pl - pr, r.height - pt - pb)),
            ink: rel(rng.getBoundingClientRect()), nlines: tops.length,
            font: cs.fontFamily, weight: cs.fontWeight, size: parseFloat(cs.fontSize) * px2mm / 0.3528, lh: parseFloat(cs.lineHeight) * px2mm / 0.3528 || null,
            color: cs.color, opacity: parseFloat(cs.opacity), dir: cs.direction, align: cs.textAlign, ls: parseFloat(cs.letterSpacing) || 0,
            stroke: parseFloat(cs.webkitTextStrokeWidth) ? { w: parseFloat(cs.webkitTextStrokeWidth) * px2mm, color: cs.webkitTextStrokeColor } : null,
            bg: cs.backgroundColor, nowrap: cs.whiteSpace === 'nowrap' };
        });
        const imgs = [...pg.querySelectorAll('.im')].map((el, k) => { el.dataset.k = k; return { k, src: el.getAttribute('src'), box: rel(el.getBoundingClientRect()), filter: getComputedStyle(el).filter }; });
        return { texts, imgs, w: R.width * px2mm, h: R.height * px2mm };
      });
      const setMode = (cls) => p.evaluate(([c, n]) => { document.body.className = c; document.querySelectorAll('.page').forEach((pg, j) => pg.style.visibility = j === n ? 'visible' : 'hidden'); }, [cls, i]);
      if (!PSD) { await setMode('hide-text hide-img'); await pages[i].screenshot({ path: path.join(dir, 'base.png') }); }
      else { // shapes only, transparent page
        await setMode('hide-img');
        await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.style.background = 'transparent'; pg.querySelectorAll('.t').forEach(e => e.style.setProperty('visibility', 'hidden', 'important')); }, i);
        await pages[i].screenshot({ path: path.join(dir, 'shapes.png'), omitBackground: true });
        await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t').forEach(e => e.style.removeProperty('visibility')); }, i);
      }
      await setMode('only-img');
      const bgs = await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; const old = pg.style.background; pg.style.background = 'transparent'; pg.querySelector('.trim').querySelectorAll('.sh').forEach(s => s.style.visibility = 'hidden'); return old; }, i);
      for (const im of info.imgs) {
        await p.evaluate(([n, k]) => { document.querySelectorAll('.page')[n].querySelectorAll('.im').forEach(e => e.style.visibility = (+e.dataset.k === k) ? 'visible' : 'hidden'); }, [i, im.k]);
        await pages[i].screenshot({ path: path.join(dir, `img_${im.k}.png`), omitBackground: true });
      }
      await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.im').forEach(e => e.style.visibility = 'hidden'); pg.querySelectorAll('.t').forEach(e => { e.style.visibility = 'visible'; e.dataset.bgk = e.style.background; }); document.body.className = 'only-img'; }, i);
      // text-only layer: hide everything except text glyphs (chip backgrounds stay in base)
      await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t').forEach(e => { e.style.setProperty('visibility', 'visible', 'important'); e.style.setProperty('background', 'transparent', 'important'); }); }, i);
      if (PSD) {
        const hasOutline = await p.evaluate((n) => document.querySelectorAll('.page')[n].querySelectorAll('.t.outline').length, i);
        if (hasOutline) {
          // true look of outline numerals (for the flattened composite)
          await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t').forEach(e => { if (!e.classList.contains('outline')) e.style.setProperty('visibility', 'hidden', 'important'); }); }, i);
          await pages[i].screenshot({ path: path.join(dir, 'outline_true.png'), omitBackground: true });
          // filled glyph silhouettes (Photoshop draws the stroke as a layer effect from these)
          await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t.outline').forEach(e => { const c = getComputedStyle(e).webkitTextStrokeColor; e.style.setProperty('color', c, 'important'); e.style.setProperty('-webkit-text-stroke-width', '0', 'important'); e.style.setProperty('opacity', '1', 'important'); }); }, i);
          await pages[i].screenshot({ path: path.join(dir, 'outline_fill.png'), omitBackground: true });
          await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t').forEach(e => { e.style.setProperty('visibility', 'visible', 'important'); }); pg.querySelectorAll('.t.outline').forEach(e => { e.style.removeProperty('color'); e.style.removeProperty('-webkit-text-stroke-width'); e.style.removeProperty('opacity'); e.style.setProperty('visibility', 'hidden', 'important'); }); }, i);
        }
      }
      await pages[i].screenshot({ path: path.join(dir, 'text.png'), omitBackground: true });
      await p.evaluate((n) => { const pg = document.querySelectorAll('.page')[n]; pg.querySelectorAll('.t,.im,.sh').forEach(e => { e.style.removeProperty('visibility'); e.style.removeProperty('background'); }); pg.querySelector('.trim').querySelectorAll('.sh').forEach(s => s.style.visibility = ''); document.body.className = ''; }, i);
      // restore chip backgrounds (inline style had them)
      fs.writeFileSync(path.join(dir, 'layout.json'), JSON.stringify(info));
      process.stdout.write('.');
    }
  }
  await br.close(); srv.close();
})();
