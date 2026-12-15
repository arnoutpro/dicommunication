const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const cursorJs = require('./cursor.js');

const W = 1920, H = 1080, ZOOM = 1.3;
const sleep = ms => new Promise(r => setTimeout(r, ms));

// Helpers handed to every scene. Mouse movement is eased so the pointer glides like a person's.
function helpers(p) {
  let mx = 960, my = 540;
  const glide = async (x, y, ms = 700) => {
    const n = Math.max(12, Math.round(ms / 16)), sx = mx, sy = my;
    for (let i = 1; i <= n; i++) {
      const t = i / n, e = t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
      await p.mouse.move(sx + (x - sx) * e, sy + (y - sy) * e);
      await sleep(ms / n);
    }
    mx = x; my = y;
  };
  const box = async (loc) => {
    await loc.scrollIntoViewIfNeeded();
    const b = await loc.boundingBox();
    if (!b) throw new Error('not visible: ' + loc);
    return b;
  };
  return {
    sleep, glide,
    async moveTo(loc, ms = 700) { const b = await box(loc); await glide(b.x + b.width / 2, b.y + b.height / 2, ms); },
    async click(loc, ms = 800, xf) {
      const b = await box(loc);
      await glide(b.x + (xf !== undefined ? b.width * xf : Math.min(b.width / 2, 40 + b.width * .2)), b.y + b.height / 2, ms);
      const b2 = await loc.boundingBox();   // the layout can shift while the pointer glides (banners, htmx swaps)
      if (b2 && (Math.abs(b2.y - b.y) > 4 || Math.abs(b2.x - b.x) > 4)) {
        await glide(b2.x + (xf !== undefined ? b2.width * xf : Math.min(b2.width / 2, 40 + b2.width * .2)), b2.y + b2.height / 2, 350);
      }
      await sleep(220); await p.mouse.down(); await sleep(70); await p.mouse.up(); await sleep(350);
    },
    async type(loc, text, ms = 800) {
      await this.click(loc, ms); await p.keyboard.type(text, { delay: 75 }); await sleep(250);
    },
    // Dropdowns in this app are custom widgets wrapping a hidden <select>.
    async pick(selectId, optionText) {
      const wrap = p.locator('#' + selectId).locator('xpath=..');
      await this.click(wrap.locator('button').first());
      await this.click(wrap.locator('.theme-menu-item', { hasText: new RegExp('^' + optionText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')) }), 600);
    },
  };
}

module.exports = async function record({ scenes, durations, outDir, baseUrl, setup }) {
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    viewport: { width: W, height: H },
    recordVideo: { dir: outDir, size: { width: W, height: H } },
  });
  await ctx.addInitScript(cursorJs);
  await ctx.addInitScript(`addEventListener('DOMContentLoaded',()=>{document.body.style.zoom='${ZOOM}'})`);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const t0 = Date.now();
  const h = helpers(p);
  if (setup) await setup(p, h, baseUrl);
  const timeline = [];
  for (const s of scenes) {
    const start = (Date.now() - t0) / 1000;
    timeline.push({ id: s.id, start });
    const dur = durations[s.id] || 0;
    try { await s.run(p, h, baseUrl); } catch (e) { console.error('SCENE FAILED:', s.id, e.message.split('\n').slice(0,3).join(' | ')); await p.screenshot({ path: path.join(outDir, 'fail.png') }); process.exit(1); }
    const elapsed = (Date.now() - t0) / 1000 - start;
    const hold = Math.max(0, dur + (s.tail ?? 0.7) - elapsed);
    await sleep(hold * 1000);
  }
  await sleep(1200);
  const total = (Date.now() - t0) / 1000;
  const vpath = await p.video().path();
  await ctx.close(); await browser.close();
  fs.renameSync(vpath, path.join(outDir, 'raw.webm'));
  fs.writeFileSync(path.join(outDir, 'timeline.json'), JSON.stringify({ timeline, total }, null, 1));
};
