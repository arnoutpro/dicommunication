// Branded intro: arnout.pro mark with moving colours, "Arnout.pro", "Dicommunication" and the video's subtitle.
// usage: node make_intro.js "Subtitle of the video" out.mp4   (renders frame by frame, so timing is exact)
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const { chromium } = require('playwright');
const SUB = process.argv[2] || 'Import a CD or folder, and attach it to an order';
const OUT = path.resolve(process.argv[3] || 'intro.mp4');
const FPS = 30, DUR = 7.0;
const root = path.resolve(__dirname, '../..');
let svg = fs.readFileSync(path.join(root, 'app/static/favicon.svg'), 'utf8');
let i = 0;
svg = svg.replace(/<path fill="#/g, () => `<path class="band" style="--i:${i++}" fill="#`)
         .replace(/<svg /, '<svg id="mark" ')
         .replace(/(<g clip-path="url\(#arnoutpro-a\)">)/, '$1<g class="hue">')
         .replace(/<\/g>\s*<\/svg>\s*$/, '</g><rect class="shine" x="-200" y="-100" width="140" height="760" fill="url(#sh)"/></g></svg>')
         .replace('<defs>', '<defs><linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>');
const html = `<!doctype html><meta charset=utf-8><style>
html,body{margin:0;width:1920px;height:1080px;background:#1c2126;overflow:hidden;font-family:Inter,'Segoe UI',system-ui,sans-serif}
.bg{position:absolute;inset:0;background:radial-gradient(1100px 700px at 50% 46%,#262e36 0%,#1c2126 62%,#161a1e 100%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:80px 80px;opacity:.5;animation:gridin 1.6s ease-out both}
@keyframes gridin{from{opacity:0}to{opacity:.5}}
.stage{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:64px}
.row{display:flex;align-items:center;gap:72px}
#mark{width:420px;height:420px;display:block;animation:markin 1.5s cubic-bezier(.2,.8,.2,1) .2s both}
@keyframes markin{from{clip-path:inset(100% 0 0 0);transform:scale(.88)}to{clip-path:inset(0 0 0 0);transform:scale(1)}}
.hue{animation:hue 7s linear infinite}
@keyframes hue{from{filter:hue-rotate(0deg) saturate(1.15)}to{filter:hue-rotate(360deg) saturate(1.15)}}
.band{animation:flow 3.2s ease-in-out infinite;animation-delay:calc(var(--i) * -.11s)}
@keyframes flow{0%,100%{transform:translate(0,0)}50%{transform:translate(9px,-14px)}}
.shine{transform-box:fill-box;animation:shine 2.4s ease-in-out 1.5s infinite;transform:skewX(-18deg)}
@keyframes shine{0%{transform:translateX(0) skewX(-18deg)}60%,100%{transform:translateX(900px) skewX(-18deg)}}
.text{display:flex;flex-direction:column;gap:6px}
.name{font-size:132px;font-weight:700;letter-spacing:-3px;color:#f2f5f8;line-height:1.05;animation:rise .9s cubic-bezier(.2,.8,.2,1) 1.1s both}
.name .pro{background:linear-gradient(90deg,#e879f9,#fde047,#4ade80,#5ffbf1,#e879f9);background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:slide 4s linear infinite}
@keyframes slide{from{background-position:0 0}to{background-position:-300% 0}}
.app{font-size:62px;font-weight:500;letter-spacing:1px;color:#b8c2cc;animation:rise .9s cubic-bezier(.2,.8,.2,1) 1.8s both}
.line{height:4px;width:0;background:linear-gradient(90deg,#e879f9,#fde047,#4ade80,#5ffbf1);animation:grow 1.1s cubic-bezier(.2,.8,.2,1) 2.5s both}
@keyframes grow{from{width:0}to{width:1000px}}
.sub{font-size:50px;font-weight:500;color:#eef2f6;letter-spacing:.3px;animation:rise .9s cubic-bezier(.2,.8,.2,1) 3.1s both;text-align:center}
@keyframes rise{from{opacity:0;transform:translateY(26px)}to{opacity:1;transform:translateY(0)}}
.below{display:flex;flex-direction:column;align-items:center;gap:30px}
.fade{position:absolute;inset:0;background:#1c2126;animation:fade .7s ease-in 6.3s both}
@keyframes fade{from{opacity:0}to{opacity:1}}
</style>
<div class=bg></div><div class=grid></div>
<div class=stage><div class=row>${svg}<div class=text><div class=name>Arnout<span class=pro>.pro</span></div><div class=app>Dicommunication</div></div></div>
<div class=below><div class=line></div><div class=sub id=sub></div></div></div><div class=fade></div>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.setContent(html); await p.evaluate(s => document.getElementById('sub').textContent = s, SUB);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  const dir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'intro-'));
  const n = Math.round(DUR * FPS);
  for (let f = 0; f < n; f++) {
    await p.evaluate(t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }), f / FPS * 1000);
    await p.screenshot({ path: path.join(dir, `f${String(f).padStart(4, '0')}.png`) });
  }
  await b.close();
  execFileSync('python3', [path.join(__dirname, 'sound.py'), path.join(dir, 'a.wav'), String(DUR)]);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(dir, 'f%04d.png'), '-i', path.join(dir, 'a.wav'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT]);
  console.log('wrote', OUT);
})();
