// Injected into every page: a visible pointer, a click ripple and a key-press hint.
module.exports = `
(() => {
  if (window.__vc) return; window.__vc = 1;
  const css = document.createElement('style');
  css.textContent = \`
  #vc-cur{position:fixed;left:0;top:0;width:34px;height:34px;z-index:2147483647;pointer-events:none;
    transform:translate(-100px,-100px);filter:drop-shadow(0 2px 3px rgba(0,0,0,.45));transition:none}
  #vc-cur svg{width:34px;height:34px;display:block}
  .vc-rip{position:fixed;z-index:2147483646;pointer-events:none;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;
    border:4px solid #ff3b30;background:rgba(255,59,48,.28);animation:vcr .55s ease-out forwards}
  @keyframes vcr{to{transform:scale(4.2);opacity:0}}\`;
  const mount = () => {
    document.head.appendChild(css);
    const c = document.createElement('div'); c.id = 'vc-cur';
    c.innerHTML = '<svg viewBox="0 0 24 24"><path d="M3 2l7.5 19 2.6-7.9L21 10.5z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.documentElement.appendChild(c);
    let x = window.__vx ?? -100, y = window.__vy ?? -100;
    const place = () => c.style.transform = 'translate('+x+'px,'+y+'px)';
    place();
    addEventListener('mousemove', e => { x = e.clientX; y = e.clientY; window.__vx = x; window.__vy = y; place(); }, true);
    addEventListener('mousedown', e => {
      const r = document.createElement('div'); r.className = 'vc-rip';
      r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
      document.documentElement.appendChild(r); setTimeout(() => r.remove(), 700);
    }, true);
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', mount) : mount();
})();`;
