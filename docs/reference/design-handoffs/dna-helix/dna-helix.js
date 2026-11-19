(() => {
if (customElements.get('dna-helix')) return;
const hex = h => { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)); };
const mix = (a, b, t) => { const A = hex(a), B = hex(b); return 'rgb(' + A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',') + ')'; };
const PAIRS = [['A', 'T'], ['T', 'A'], ['G', 'C'], ['C', 'G']];
const hash = i => { let x = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b); x ^= x >>> 13; x = Math.imul(x, 0xc2b2ae35); return (x ^ (x >>> 16)) >>> 0; };
const THEMES = {
  light: { s1: '#b68235', s2: '#605d5d', A: '#e1ad66', T: '#7d5411', G: '#bab6b6', C: '#444141', rung: '#201f1d', hi: '#b68235', ink: '#201f1d', sub: '#605d5d', glow: false },
  dark: { s1: '#e1ad66', s2: '#d7d3d3', A: '#facb8d', T: '#c28d41', G: '#9b9797', C: '#eae7e7', rung: '#f3f2f2', hi: '#facb8d', ink: '#f3f2f2', sub: '#bab6b6', glow: true }
};
const SR = 32, LEVELS = 7;
class DnaHelix extends HTMLElement {
  connectedCallback() {
    this.style.display = 'block'; this.style.position = 'relative';
    if (!this.style.width) this.style.width = '100%';
    if (!this.style.height) this.style.height = '100%';
    this.cv = document.createElement('canvas');
    this.cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';
    this.appendChild(this.cv);
    this.ctx = this.cv.getContext('2d');
    this.sprites = new Map();
    this.t = 0; this.flow = 0; this.boost = 0; this.tilt = 0;
    this.m = null; this.ms = { x: 0, y: 0, k: 0 }; this.hov = null; this.hovA = 0;
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(this); this.resize();
    this.onMove = e => { const r = this.getBoundingClientRect(); this.m = { x: (e.clientX - r.left) * this.w / r.width, y: (e.clientY - r.top) * this.h / r.height }; };
    this.onLeave = () => { this.m = null; };
    this.addEventListener('pointermove', this.onMove); this.addEventListener('pointerleave', this.onLeave);
    this.lastY = window.scrollY;
    this.onScroll = () => { const d = Math.abs(window.scrollY - this.lastY); this.lastY = window.scrollY; this.kick(d); };
    this.onWheel = e => this.kick(Math.abs(e.deltaY) + Math.abs(e.deltaX) * 0.5);
    window.addEventListener('scroll', this.onScroll, { passive: true });
    window.addEventListener('wheel', this.onWheel, { passive: true });
    this.prev = performance.now();
    const loop = now => { this.raf = requestAnimationFrame(loop); const dt = Math.min(0.05, (now - this.prev) / 1000); this.prev = now; this.frame(dt); };
    this.raf = requestAnimationFrame(loop);
  }
  disconnectedCallback() {
    cancelAnimationFrame(this.raf); this.ro && this.ro.disconnect();
    window.removeEventListener('scroll', this.onScroll); window.removeEventListener('wheel', this.onWheel);
  }
  kick(d) { if (this.getAttribute('scroll-boost') === 'false') return; this.boost = Math.min(6, this.boost + d * 0.012); }
  resize() {
    const r = this.getBoundingClientRect(); this.w = Math.max(1, r.width); this.h = Math.max(1, r.height);
    this.dpr = Math.min(2, window.devicePixelRatio || 1);
    this.cv.width = Math.round(this.w * this.dpr); this.cv.height = Math.round(this.h * this.dpr);
  }
  sprite(color, lvl, glow) {
    const key = color + lvl + (glow ? 'g' : '');
    let s = this.sprites.get(key); if (s) return s;
    const blur = lvl * 2.2, pad = Math.ceil(blur * 2.5 + (glow ? SR * 1.2 : 2)), size = (SR + pad) * 2;
    s = document.createElement('canvas'); s.width = s.height = size;
    const c = s.getContext('2d'), o = size / 2;
    if (blur) c.filter = 'blur(' + blur + 'px)';
    if (glow) {
      const g = c.createRadialGradient(o, o, 0, o, o, SR * 2.1);
      g.addColorStop(0, color); g.addColorStop(1, 'rgba(0,0,0,0)');
      c.globalAlpha = 0.35; c.fillStyle = g; c.beginPath(); c.arc(o, o, SR * 2.1, 0, 7); c.fill(); c.globalAlpha = 1;
    }
    const g = c.createRadialGradient(o - SR * 0.38, o - SR * 0.42, SR * 0.05, o, o, SR);
    const hx = color.startsWith('#') ? color : '#888888';
    g.addColorStop(0, mix(hx, '#ffffff', 0.7)); g.addColorStop(0.35, hx); g.addColorStop(1, mix(hx, '#000000', 0.45));
    c.fillStyle = g; c.beginPath(); c.arc(o, o, SR, 0, 7); c.fill();
    s.half = o; this.sprites.set(key, s); return s;
  }
  frame(dt) {
    const { ctx, w, h, dpr } = this;
    const theme = THEMES[this.getAttribute('theme')] || THEMES.light;
    const ghost = this.getAttribute('variant') === 'ghost';
    const speed = parseFloat(this.getAttribute('speed') ?? '1') || 0;
    const depth = parseFloat(this.getAttribute('depth-blur') ?? '0.7');
    const react = this.getAttribute('mouse') !== 'false';
    this.boost *= Math.exp(-dt * 1.6);
    const v = speed * (1 + this.boost);
    this.t += dt * v; this.flow += dt * v * 34;
    const m = react ? this.m : null, ms = this.ms;
    if (m) { ms.x += (m.x - ms.x) * Math.min(1, dt * 8); ms.y += (m.y - ms.y) * Math.min(1, dt * 8); }
    ms.k += ((m ? 1 : 0) - ms.k) * Math.min(1, dt * 4);
    const tiltT = m ? (ms.x / w - 0.5) * 1.6 : 0; this.tilt += (tiltT - this.tilt) * Math.min(1, dt * 3);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    const sp = ghost ? 46 : 30, R = Math.min(w * 0.32, ghost ? 150 : 110), twist = ghost ? 0.32 : 0.42;
    const r1 = ghost ? 15 : 9.5, rb = ghost ? 0 : 4.2;
    const rot = this.t * 1.1 + this.tilt;
    const iBase = Math.floor(this.flow / sp), frac = this.flow - iBase * sp;
    const items = [], rungs = [];
    let hov = null, best = 1e9;
    const n = Math.ceil(h / sp) + 3;
    for (let k = -2; k < n; k++) {
      const idx = k - iBase, y = k * sp + frac - sp;
      const a = idx * twist + rot;
      const bend = ms.k * (ms.x - w / 2) * 0.3 * Math.exp(-(((y - ms.y) / 170) ** 2));
      const cx = w / 2 + bend;
      const edge = Math.min(1, Math.max(0, y / 90), Math.max(0, (h - y) / 90));
      if (edge <= 0) continue;
      const P = PAIRS[hash(idx) % 4];
      const p1 = { x: cx + Math.cos(a) * R, z: Math.sin(a) }, p2 = { x: cx + Math.cos(a + Math.PI) * R, z: Math.sin(a + Math.PI) };
      const pr = { idx, y, p1, p2, P, edge, cx };
      rungs.push(pr);
      if (m) {
        const lo = Math.min(p1.x, p2.x) - 18, hi = Math.max(p1.x, p2.x) + 18, dy = Math.abs(m.y - y);
        if (dy < sp * 0.55 && m.x > lo && m.x < hi && dy < best) { best = dy; hov = idx; }
      }
    }
    if (hov !== this.hov) { this.hov = hov; this.cv.style.cursor = hov != null ? 'pointer' : 'default'; }
    if (hov != null) { this.hovIdx = hov; this.hovA = Math.min(1, this.hovA + dt * 6); } else this.hovA = Math.max(0, this.hovA - dt * 4);
    const lvlOf = z => Math.max(0, Math.min(LEVELS - 1, Math.round((1 - (z + 1) / 2) * depth * (LEVELS - 1))));
    const scl = z => 1 + z * 0.3;
    for (let i = 0; i < rungs.length; i++) {
      const r = rungs[i], isH = r.idx === this.hovIdx ? this.hovA : 0;
      // rung halves
      const mx = (r.p1.x + r.p2.x) / 2;
      items.push({ z: (r.p1.z) * 0.5 - 0.01, d: () => this.line(r.p1.x, r.y, mx, r.y, isH ? theme.hi : theme.rung, r.edge, r.p1.z, isH, ghost) });
      items.push({ z: (r.p2.z) * 0.5 - 0.01, d: () => this.line(mx, r.y, r.p2.x, r.y, isH ? theme.hi : theme.rung, r.edge, r.p2.z, isH, ghost) });
      if (rb) for (const f of [0.22, 0.4, 0.6, 0.78]) {
        const z = r.p1.z + (r.p2.z - r.p1.z) * f, x = r.p1.x + (r.p2.x - r.p1.x) * f;
        const col = f < 0.5 ? theme[r.P[0]] : theme[r.P[1]];
        items.push({ z, d: () => this.ball(x, r.y, rb * scl(z) * (1 + isH * 0.5), isH ? theme.hi : col, lvlOf(z), r.edge, false) });
      }
      items.push({ z: r.p1.z, d: () => this.ball(r.p1.x, r.y, r1 * scl(r.p1.z) * (1 + isH * 0.3), theme.s1, lvlOf(r.p1.z), r.edge, theme.glow) });
      items.push({ z: r.p2.z, d: () => this.ball(r.p2.x, r.y, r1 * scl(r.p2.z) * (1 + isH * 0.3), theme.s2, lvlOf(r.p2.z), r.edge, theme.glow) });
      const nx = rungs[i + 1];
      if (nx) {
        items.push({ z: (r.p1.z + nx.p1.z) / 2 - 0.02, d: () => this.line(r.p1.x, r.y, nx.p1.x, nx.y, theme.s1, Math.min(r.edge, nx.edge), (r.p1.z + nx.p1.z) / 2, 0, ghost, 1.6) });
        items.push({ z: (r.p2.z + nx.p2.z) / 2 - 0.02, d: () => this.line(r.p2.x, r.y, nx.p2.x, nx.y, theme.s2, Math.min(r.edge, nx.edge), (r.p2.z + nx.p2.z) / 2, 0, ghost, 1.6) });
      }
    }
    items.sort((a, b) => a.z - b.z);
    for (const it of items) it.d();
    ctx.globalAlpha = 1;
    if (this.hovA > 0) {
      const r = rungs.find(q => q.idx === this.hovIdx);
      if (r) this.label(r, theme, R);
    }
  }
  line(x1, y1, x2, y2, col, edge, z, hi, ghost, wBase) {
    const c = this.ctx; c.globalAlpha = edge * (0.18 + 0.5 * (z + 1) / 2 + hi * 0.4);
    c.strokeStyle = col; c.lineWidth = (wBase || (ghost ? 0.8 : 1.2)) * (1 + z * 0.3) + hi * 1.2;
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
  }
  ball(x, y, r, col, lvl, edge, glow) {
    const s = this.sprite(col, lvl, glow), k = r / SR, c = this.ctx;
    c.globalAlpha = edge * (lvl ? 0.55 + 0.45 * (1 - lvl / LEVELS) : 1);
    c.drawImage(s, x - s.half * k, y - s.half * k, s.width * k, s.height * k);
  }
  label(r, theme, R) {
    const c = this.ctx, a = this.hovA * r.edge;
    const right = Math.max(r.p1.x, r.p2.x), left = Math.min(r.p1.x, r.p2.x);
    const toRight = r.cx < this.w * 0.62;
    const lx = toRight ? Math.min(this.w - 180, r.cx + R + 44) : Math.max(12, r.cx - R - 190);
    const ex = toRight ? right + 16 : left - 16;
    c.globalAlpha = a; c.strokeStyle = theme.hi; c.lineWidth = 1;
    c.beginPath(); c.moveTo(ex, r.y); c.lineTo(toRight ? lx - 8 : lx + 176, r.y); c.stroke();
    c.fillStyle = theme.ink; c.textBaseline = 'alphabetic';
    c.font = '400 26px "Cormorant Garamond", serif';
    c.fillText(r.P[0] + ' \u2014 ' + r.P[1], lx, r.y - 6);
    c.fillStyle = theme.sub; c.font = '400 11px "Lora", serif';
    const n = String(((r.idx % 10000) + 10000) % 10000).padStart(4, '0');
    const kind = (r.P[0] === 'A' || r.P[0] === 'T') ? 'adenine \u00b7 thymine' : 'guanine \u00b7 cytosine';
    c.fillText('BP ' + n + '  \u00b7  ' + kind, lx, r.y + 16);
  }
}
customElements.define('dna-helix', DnaHelix);
})();
