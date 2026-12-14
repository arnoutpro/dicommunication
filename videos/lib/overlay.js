// On-screen aids drawn over the recording: a highlight around one HL7 field, and animated sequence ("waterfall") diagrams.
// Everything is added to <html>, outside the zoomed <body>, so it is placed in viewport pixels.

const CSS = `
#ov-root{position:fixed;inset:0;z-index:2147483000;pointer-events:none;font-family:"Segoe UI",system-ui,Arial,sans-serif;color:#111}
.ov-hl{position:fixed;border:3px solid #e8590c;background:rgba(255,212,59,.38);border-radius:4px;box-shadow:0 0 0 4px rgba(232,89,12,.18);
  animation:ovpulse 1.4s ease-in-out infinite}
.ov-hl b{position:absolute;left:-3px;top:-34px;background:#e8590c;color:#fff;font-size:20px;padding:3px 10px;border-radius:5px;white-space:nowrap;font-weight:600}
@keyframes ovpulse{50%{box-shadow:0 0 0 9px rgba(232,89,12,.08)}}
.ov-dim{position:fixed;inset:0;background:rgba(20,24,33,.55);opacity:0;transition:opacity .5s}
.ov-card{position:fixed;left:50%;top:50%;transform:translate(-50%,-48%);width:1560px;max-height:960px;background:#fff;border-radius:16px;
  box-shadow:0 24px 80px rgba(0,0,0,.4);padding:30px 40px 36px;opacity:0;transition:opacity .5s,transform .5s;box-sizing:border-box}
.ov-show .ov-dim{opacity:1}.ov-show .ov-card{opacity:1;transform:translate(-50%,-50%)}
.ov-title{font-size:34px;font-weight:700;margin:0 0 6px}
.ov-sub{font-size:22px;color:#444;margin:0 0 18px}
.ov-lanes{position:relative}
.ov-head{display:flex}
.ov-head div{flex:1;text-align:center;font-size:24px;font-weight:700;padding:12px 8px;margin:0 14px;background:#f1f3f5;border:2px solid #343a40;border-radius:10px;line-height:1.2}
.ov-head small{display:block;font-weight:400;font-size:19px;color:#444;margin-top:3px}
.ov-body{position:relative}
.ov-line{position:absolute;top:0;bottom:0;width:0;border-left:3px dashed #adb5bd}
.ov-step{position:relative;height:var(--rh);opacity:0;transform:translateY(8px);transition:opacity .45s,transform .45s}
.ov-step.in{opacity:1;transform:none}
.ov-arrow{position:absolute;height:0;border-top:5px solid var(--c)}
.ov-arrow.l::after,.ov-arrow.r::after{content:"";position:absolute;top:-13px;border:10px solid transparent}
.ov-arrow.r::after{right:-4px;border-left:18px solid var(--c);border-right:0}
.ov-arrow.l::after{left:-4px;border-right:18px solid var(--c);border-left:0}
.ov-lab{position:absolute;text-align:center;font-size:23px;font-weight:600;line-height:1.15;transform:translateX(-50%);white-space:nowrap}
.ov-note{position:absolute;transform:translateX(-50%);font-size:21px;line-height:1.2;padding:7px 14px;border-radius:9px;border:2px solid var(--c);background:var(--bg);white-space:nowrap;text-align:center}
.ov-num{position:absolute;width:34px;height:34px;border-radius:50%;background:var(--c);color:#fff;font-weight:700;font-size:21px;text-align:center;line-height:34px;transform:translate(-50%,-50%)}
.tone-ok{--c:#2b8a3e;--bg:#ebfbee}.tone-bad{--c:#c92a2a;--bg:#fff5f5}.tone-warn{--c:#e67700;--bg:#fff9db}.tone-plain{--c:#343a40;--bg:#f1f3f5}
`;

module.exports = {
  CSS,
  async install(p) {
    await p.evaluate((css) => {
      if (document.getElementById('ov-style')) return;
      const s = document.createElement('style'); s.id = 'ov-style'; s.textContent = css; document.head.appendChild(s);
      const r = document.createElement('div'); r.id = 'ov-root'; document.documentElement.appendChild(r);
    }, CSS);
  },

  // Highlight field n of segment `seg` in the segment editor (a textarea, so the box is placed from measured text widths).
  async field(p, seg, n, label) {
    await this.install(p);
    const ok = await p.evaluate(({ seg, n, label }) => {
      document.querySelectorAll('.ov-hl').forEach(e => e.remove());
      const row = [...document.querySelectorAll('.hl7-seg-row')].find(r => r.querySelector('.hl7-seg-id')?.value === seg);
      if (!row) return false;
      const ta = row.querySelector('.hl7-seg-fields');
      ta.scrollIntoView({ block: 'center' });
      const rest = ta.value, parts = rest.split('|');
      const k = seg === 'MSH' ? n - 1 : n;
      const beyond = k >= parts.length;
      const start = beyond ? rest.length + 1 : parts.slice(0, k).join('|').length + 1;   // after the pipe that opens the field
      if (beyond) label += ' (empty)';
      const cs = getComputedStyle(ta);
      const m = document.createElement('span');
      m.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:' + cs.font + ';letter-spacing:' + cs.letterSpacing;
      document.body.appendChild(m);
      m.textContent = beyond ? rest : rest.slice(0, start); const x0 = m.getBoundingClientRect().width;
      m.textContent = beyond ? rest + ' ' : rest.slice(0, start + parts[k].length); const x1 = m.getBoundingClientRect().width;
      m.remove();
      const r = ta.getBoundingClientRect(), z = r.width / ta.offsetWidth || 1;
      const padL = (parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth)) * z;
      const d = document.createElement('div'); d.className = 'ov-hl';
      const w = Math.max(x1 - x0, 14);
      d.style.left = (r.left + padL + x0 - 4) + 'px'; d.style.top = (r.top + 2) + 'px';
      d.style.width = (w + 8) + 'px'; d.style.height = (r.height - 4) + 'px';
      d.innerHTML = '<b>' + label + '</b>';
      document.getElementById('ov-root').appendChild(d);
      const lb = d.querySelector('b');
      if (d.getBoundingClientRect().left + lb.offsetWidth > innerWidth - 20) { lb.style.left = 'auto'; lb.style.right = '-3px'; }
      return true;
    }, { seg, n, label });
    if (!ok) throw new Error('field not found: ' + seg + '-' + n);
  },
  async clearField(p) { await p.evaluate(() => document.querySelectorAll('.ov-hl').forEach(e => e.remove())); },

  // Diagram: lanes = [{name, sub}], rows are added one at a time with step().
  async diagram(p, { title, sub, lanes, rows, rh }) {
    await this.install(p);
    await p.evaluate(({ title, sub, lanes, rows, rh }) => {
      const root = document.getElementById('ov-root'); root.innerHTML = '';
      const RH = rh || 104, n = lanes.length, W = 1480, laneW = W / n;
      const cx = i => laneW * i + laneW / 2;
      const wrap = document.createElement('div'); wrap.id = 'ov-wrap';
      wrap.innerHTML = '<div class="ov-dim"></div><div class="ov-card"><h2 class="ov-title"></h2><p class="ov-sub"></p>' +
        '<div class="ov-lanes"><div class="ov-head"></div><div class="ov-body" style="height:' + (rows * RH + 10) + 'px;--rh:' + RH + 'px"></div></div></div>';
      wrap.querySelector('.ov-title').textContent = title;
      wrap.querySelector('.ov-sub').textContent = sub || '';
      const head = wrap.querySelector('.ov-head'), body = wrap.querySelector('.ov-body');
      lanes.forEach((l, i) => { const d = document.createElement('div'); d.innerHTML = '<span></span><small></small>'; d.firstChild.textContent = l.name; d.lastChild.textContent = l.sub || ''; head.appendChild(d);
        const ln = document.createElement('div'); ln.className = 'ov-line'; ln.style.left = cx(i) + 'px'; body.appendChild(ln); });
      body.style.width = W + 'px';
      window.__ov = { body, RH, cx, count: 0 };
      root.appendChild(wrap);
      requestAnimationFrame(() => requestAnimationFrame(() => wrap.classList.add('ov-show')));
    }, { title, sub, lanes, rows, rh });
  },

  // step: {from, to, label, note, tone, num}. from == to draws a note box on that lane.
  async step(p, s) {
    await p.evaluate((s) => {
      const { body, RH, cx } = window.__ov; const i = window.__ov.count++;
      const el = document.createElement('div'); el.className = 'ov-step tone-' + (s.tone || 'plain'); el.style.top = '0';
      el.style.height = RH + 'px'; el.style.position = 'absolute'; el.style.left = '0'; el.style.right = '0'; el.style.top = (i * RH) + 'px';
      const y = RH / 2 + 8;
      if (s.from === s.to) {
        const n = document.createElement('div'); n.className = 'ov-note'; n.style.left = cx(s.from) + 'px'; n.style.top = (y - 26) + 'px'; n.textContent = s.label; el.appendChild(n);
      } else {
        const a = cx(s.from), b = cx(s.to), x0 = Math.min(a, b), x1 = Math.max(a, b);
        const ar = document.createElement('div'); ar.className = 'ov-arrow ' + (b > a ? 'r' : 'l'); ar.style.left = x0 + 'px'; ar.style.width = (x1 - x0) + 'px'; ar.style.top = y + 'px'; el.appendChild(ar);
        const lab = document.createElement('div'); lab.className = 'ov-lab'; lab.style.left = ((a + b) / 2) + 'px'; lab.style.top = (y - 38) + 'px'; lab.textContent = s.label; el.appendChild(lab);
        if (s.note) { const n = document.createElement('div'); n.className = 'ov-note'; const nx = s.noteAt ?? s.to; n.style.left = cx(nx) + 'px'; n.style.top = (y + 14) + 'px'; n.textContent = s.note; el.appendChild(n); }
        if (s.num) { const m = document.createElement('div'); m.className = 'ov-num'; m.style.left = (x0 - 0) + 'px'; m.style.top = y + 'px'; m.textContent = s.num; el.appendChild(m); }
      }
      body.appendChild(el); requestAnimationFrame(() => requestAnimationFrame(() => el.classList.add('in')));
    }, s);
  },
  async hide(p) {
    await p.evaluate(() => { const w = document.getElementById('ov-wrap'); if (w) w.classList.remove('ov-show'); });
    await new Promise(r => setTimeout(r, 650));
    await p.evaluate(() => { const r = document.getElementById('ov-root'); if (r) r.innerHTML = ''; });
  },
};
