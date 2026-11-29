/**
 * The double helix in the privacy section (Design Plan 06, M11). One strand stands for what
 * sits on the public ledger, the other for what stays in the vault; the rungs are the salted
 * pairing between them. Adapted from the "DNA strand" handoff (docs/reference/design-handoffs/
 * dna-helix): ghost geometry, MediChain tokens, no scroll boost, no hover label, no per-frame
 * allocation of draw closures and no depth sort.
 */

export const HELIX_SPACING = 40; // px between rungs
const TWIST = 0.36; // radians of turn per rung
const MAX_RADIUS = 110;
const SPHERE = 32; // sprite radius, drawn scaled
const LEVELS = 7; // depth-blur steps

export interface HelixRung {
  y: number;
  /** 0–1: fades the strand out over the top and bottom of the band. */
  alpha: number;
  x1: number;
  z1: number;
  x2: number;
  z2: number;
}

/** Rungs for a band of w×h px. `phase` turns the strands, `flow` slides them down, `bend` offsets the axis per y. */
export function helixRungs(w: number, h: number, phase: number, flow: number, bend: (y: number) => number = () => 0): HelixRung[] {
  const radius = Math.min(w * 0.32, MAX_RADIUS);
  const fade = Math.min(80, h * 0.18);
  const base = Math.floor(flow / HELIX_SPACING);
  const frac = flow - base * HELIX_SPACING;
  const out: HelixRung[] = [];
  for (let k = -1; k * HELIX_SPACING + frac < h; k++) {
    const y = k * HELIX_SPACING + frac;
    const alpha = Math.min(1, y / fade, (h - y) / fade);
    if (alpha <= 0) continue;
    const a = (k - base) * TWIST + phase;
    const cx = w / 2 + bend(y);
    const dx = Math.cos(a) * radius;
    out.push({ y, alpha, x1: cx + dx, z1: Math.sin(a), x2: cx - dx, z2: -Math.sin(a) });
  }
  return out;
}

type Rgb = [number, number, number];
const mix = (a: Rgb, b: Rgb, t: number) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(' ')})`;

/**
 * Draws the helix into `canvas` and animates it only while useful: it turns for a few seconds
 * when it scrolls into view and while a mouse is over it, then rests (WCAG 2.2.2 needs no pause
 * control for motion that stops within 5 s). Off-screen it does no work. Returns a cleanup.
 */
export function mountHelix(canvas: HTMLCanvasElement): () => void {
  const ctx = canvas.getContext('2d');
  if (!ctx) return () => {};

  // Colours come from the design tokens, so the helix follows any theme change on reload.
  // On an ink band it takes the on-dark tokens.
  const css = getComputedStyle(canvas);
  const channel = (name: string) => css.getPropertyValue(`--color-${name}-rgb`).trim().split(/\s+/).map(Number) as Rgb;
  const dark = canvas.closest('.mk-on-dark') !== null;
  const ledger = channel(dark ? 'mist' : 'muted'); // left strand: what the public ledger holds
  const vault = channel(dark ? 'verdigris-bright' : 'verdigris'); // right strand: what stays in the vault
  const rungInk = `rgb(${channel(dark ? 'paper' : 'ink-950').join(' ')})`;
  const ledgerCss = `rgb(${ledger.join(' ')})`;
  const vaultCss = `rgb(${vault.join(' ')})`;

  // Safari before 18 has no canvas `filter`: fall back to depth by size and opacity only. [VERIFY]
  const canBlur = typeof ctx.filter === 'string';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const sprites = new Map<string, HTMLCanvasElement>(); // bounded: 2 colours × 7 levels
  const sprite = (rgb: Rgb, level: number) => {
    const key = rgb.join() + level;
    let s = sprites.get(key);
    if (s) return s;
    const blur = canBlur ? level * 2.2 : 0;
    const size = (SPHERE + Math.ceil(blur * 2.5 + 2)) * 2;
    s = document.createElement('canvas');
    s.width = s.height = size;
    const c = s.getContext('2d')!;
    const o = size / 2;
    if (blur) c.filter = `blur(${blur}px)`;
    const g = c.createRadialGradient(o - SPHERE * 0.38, o - SPHERE * 0.42, SPHERE * 0.05, o, o, SPHERE);
    g.addColorStop(0, mix(rgb, [255, 255, 255], 0.7));
    g.addColorStop(0.35, `rgb(${rgb.join(' ')})`);
    g.addColorStop(1, mix(rgb, [0, 0, 0], 0.3));
    c.fillStyle = g;
    c.beginPath();
    c.arc(o, o, SPHERE, 0, Math.PI * 2);
    c.fill();
    sprites.set(key, s);
    return s;
  };

  let w = 0;
  let h = 0;
  let dpr = 1;
  let phase = 0;
  let flow = 0;
  let speed = 0;
  let spinUntil = 0;
  let hovering = false;
  let visible = false;
  let raf = 0;
  let prev = 0;
  const pointer = { x: 0, y: 0, k: 0, target: 0 };
  const bend = (y: number) => pointer.k * (pointer.x - w / 2) * 0.3 * Math.exp(-(((y - pointer.y) / 170) ** 2));

  const level = (z: number) => Math.round((1 - (z + 1) / 2) * 0.9 * (LEVELS - 1));
  const line = (x1: number, y1: number, x2: number, y2: number, z: number, alpha: number, color: string, width: number) => {
    ctx.globalAlpha = alpha * (0.18 + 0.5 * (z + 1) / 2);
    ctx.strokeStyle = color;
    ctx.lineWidth = width * (1 + z * 0.3);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  };
  let sphere = 13; // css px; follows the helix radius so narrow columns don't crowd
  const ball = (x: number, y: number, z: number, alpha: number, rgb: Rgb) => {
    const lv = level(z);
    const s = sprite(rgb, lv);
    const k = (sphere * (1 + z * 0.3)) / SPHERE;
    ctx.globalAlpha = alpha * (lv ? 0.55 + 0.45 * (1 - lv / LEVELS) : 1);
    ctx.drawImage(s, x - (s.width / 2) * k, y - (s.height / 2) * k, s.width * k, s.height * k);
  };

  const draw = () => {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    sphere = Math.min(13, Math.min(w * 0.32, MAX_RADIUS) * 0.2);
    const rungs = helixRungs(w, h, phase, flow, bend);
    // Two passes, back half then front half, replace a per-frame depth sort.
    for (const front of [false, true]) {
      for (let i = 0; i < rungs.length; i++) {
        const r = rungs[i];
        const n = rungs[i + 1];
        const mid = (r.x1 + r.x2) / 2;
        if (r.z1 >= 0 === front) line(r.x1, r.y, mid, r.y, r.z1 * 0.5, r.alpha, rungInk, 0.8);
        if (r.z2 >= 0 === front) line(mid, r.y, r.x2, r.y, r.z2 * 0.5, r.alpha, rungInk, 0.8);
        if (n) {
          const z1 = (r.z1 + n.z1) / 2;
          const z2 = (r.z2 + n.z2) / 2;
          if (z1 >= 0 === front) line(r.x1, r.y, n.x1, n.y, z1, Math.min(r.alpha, n.alpha), ledgerCss, 1.6);
          if (z2 >= 0 === front) line(r.x2, r.y, n.x2, n.y, z2, Math.min(r.alpha, n.alpha), vaultCss, 1.6);
        }
      }
      for (const r of rungs) {
        if (r.z1 >= 0 === front) ball(r.x1, r.y, r.z1, r.alpha, ledger);
        if (r.z2 >= 0 === front) ball(r.x2, r.y, r.z2, r.alpha, vault);
      }
    }
    ctx.globalAlpha = 1;
  };

  const tick = (now: number) => {
    const dt = Math.min(0.05, (now - prev) / 1000);
    prev = now;
    const target = hovering || now < spinUntil ? 1 : 0;
    speed += (target - speed) * Math.min(1, dt * 3);
    phase += dt * speed * 1.1;
    flow += dt * speed * 34;
    pointer.k += (pointer.target - pointer.k) * Math.min(1, dt * 4);
    draw();
    const settling = speed > 0.002 || target > 0 || Math.abs(pointer.k - pointer.target) > 0.01;
    raf = visible && settling ? requestAnimationFrame(tick) : 0;
  };
  const start = () => {
    if (reduced || raf || !visible) return;
    prev = performance.now();
    raf = requestAnimationFrame(tick);
  };

  const resize = () => {
    const r = canvas.getBoundingClientRect();
    w = Math.max(1, r.width);
    h = Math.max(1, r.height);
    dpr = Math.min(window.innerWidth < 768 ? 1.5 : 2, window.devicePixelRatio || 1);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    draw(); // a still frame at rest, and the only frame under reduced motion
  };
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);

  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) {
      spinUntil = performance.now() + 4000;
      start();
    }
  });
  io.observe(canvas);

  // Mouse only: on touch, bending would fight the page scroll.
  const onMove = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse') return;
    pointer.x = e.offsetX;
    pointer.y = e.offsetY;
    pointer.target = 1;
    hovering = true;
    start();
  };
  const onLeave = () => {
    hovering = false;
    pointer.target = 0;
    spinUntil = performance.now() + 1200; // settle gently instead of stopping dead
    start();
  };
  if (!reduced) {
    canvas.addEventListener('pointermove', onMove);
    canvas.addEventListener('pointerleave', onLeave);
  }

  return () => {
    cancelAnimationFrame(raf);
    ro.disconnect();
    io.disconnect();
    canvas.removeEventListener('pointermove', onMove);
    canvas.removeEventListener('pointerleave', onLeave);
  };
}
