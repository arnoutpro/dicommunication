// Adds demo nodes through the real form (not recorded) and switches Node health on.
const { chromium } = require('playwright');
const nodes = [['Main PACS','ORTHANC','4242'],['Archive (VNA)','ARCHIVE','4243'],['CT Room 1','CT01','4244'],['Old MRI','MRIOLD','4299']];
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); const base = process.env.BASE || 'http://127.0.0.1:8080';
  for (const [n, ae, port] of nodes) {
    await p.goto(base + '/config/remotes');
    await p.fill('#name', n); await p.fill('#ae_title', ae); await p.fill('#host', '127.0.0.1'); await p.fill('#port', port);
    await p.click('button:has-text("Add remote node")'); await p.waitForTimeout(800);
  }
  await p.goto(base + '/config/node-health');
  console.log(await p.evaluate(() => [...document.querySelectorAll('form input,form button,form select')].map(e => `${e.tagName} ${e.name} ${e.type} ${(e.textContent||'').trim().slice(0,30)}`).join('\n')));
  await b.close();
})();
