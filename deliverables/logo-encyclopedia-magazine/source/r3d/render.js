// Drives the three.js renderer in headless Chromium and writes PNGs. Usage: node r3d/render.js jobs.json [filter]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2])); const filt = process.argv[3] ? new RegExp(process.argv[3]) : null;
  const srv = await require('./server')(8765);
  const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage();
  p.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !m.text().includes('deprecated')) console.log('PAGE', m.type(), m.text().slice(0, 300)); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('http://localhost:8765/r3d/index.html');
  await p.waitForFunction('window.ready === true', null, { timeout: 120000 });
  for (const j of jobs) {
    if (filt && !filt.test(j.out)) continue;
    const t = Date.now();
    try {
      const url = await p.evaluate(job => window.renderJob(job), j);
      fs.writeFileSync(path.join(__dirname, '..', 'renders', j.out), Buffer.from(url.split(',')[1], 'base64'));
      console.log('ok', j.out, ((Date.now() - t) / 1000).toFixed(1) + 's');
    } catch (e) { console.log('FAIL', j.out, e.message.slice(0, 400)); }
  }
  await b.close(); srv.close();
})();
