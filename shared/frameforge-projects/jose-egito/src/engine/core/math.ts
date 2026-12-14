import type { Anim, Ease, Keyframe, V3 } from './types';
export const TAU = Math.PI * 2;
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const seg = (t: number, a: number, b: number) => clamp((t - a) / (b - a || 1e-6));
export const deg = (d: number) => (d * Math.PI) / 180;
export const lerp3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const add3 = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub3 = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const len3 = (a: V3) => Math.hypot(a[0], a[1], a[2]);
export const scale3 = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s];

export const EASE: Record<Ease, (t: number) => number> = {
  linear: (t) => t,
  in: (t) => t * t * t,
  out: (t) => 1 - Math.pow(1 - t, 3),
  inout: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  back: (t) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
  elastic: (t) => (t === 0 || t === 1 ? t : Math.pow(2, -10 * t) * Math.sin(((t * 10 - 0.75) * TAU) / 3) + 1),
  bounce: (t) => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75; if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375; return n * (t -= 2.625 / d) * t + 0.984375; },
  hold: (t) => (t >= 1 ? 1 : 0),
};
export const ease = (name: Ease | undefined, t: number) => (EASE[name || 'inout'] || EASE.inout)(clamp(t));

/** deterministic pseudo-random in [0,1) from a number (same value every render, every frame) */
export const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** smooth 1-D value noise in [-1,1] */
export const noise = (x: number, seed = 0) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(rnd(i + seed * 17.3) * 2 - 1, rnd(i + 1 + seed * 17.3) * 2 - 1, u); };

/** The one transform every placed element goes through. `keys` times are already numbers (seconds in shot) after compile. */
export interface Xf { pos: V3; rot: V3; scale: V3; mood?: string; pose?: string }
const asRot = (r: V3 | number | undefined): V3 => (r == null ? [0, 0, 0] : typeof r === 'number' ? [0, deg(r), 0] : [deg(r[0]), deg(r[1]), deg(r[2])]);
const asScale = (s: V3 | number | undefined): V3 => (s == null ? [1, 1, 1] : typeof s === 'number' ? [s, s, s] : s);
export const baseXf = (el: { pos?: V3; rot?: V3 | number; scale?: V3 | number }): Xf => ({ pos: el.pos ? [...el.pos] as V3 : [0, 0, 0], rot: asRot(el.rot), scale: asScale(el.scale) });

/** Keyframes: motion starts at t=0 from the element's base transform and eases to each key in turn (unset fields inherit). mood/pose switch at the key's time. */
export function evalKeys(base: Xf, keys: Keyframe[] | undefined, t: number): Xf {
  if (!keys || !keys.length) return base;
  const ks = [...keys].sort((a, b) => (a.t as number) - (b.t as number));
  type S = { pos: V3; rot: V3; scale: V3 };
  let prev: S & { t: number } = { t: 0, pos: base.pos, rot: base.rot, scale: base.scale };
  let cur: S = { pos: base.pos, rot: base.rot, scale: base.scale };
  let mood: string | undefined, pose: string | undefined;
  for (const k of ks) {
    const kt = k.t as number;
    const next: S = { pos: k.pos ?? prev.pos, rot: k.rot != null ? asRot(k.rot) : prev.rot, scale: k.scale != null ? asScale(k.scale) : prev.scale };
    if (k.mood && t >= kt) mood = k.mood;
    if (k.pose && t >= kt) pose = k.pose as string;
    if (t < kt) {
      const u = ease(k.ease, (t - prev.t) / (kt - prev.t || 1e-6));
      return { pos: lerp3(prev.pos, next.pos, u), rot: lerp3(prev.rot, next.rot, u), scale: lerp3(prev.scale, next.scale, u), mood, pose };
    }
    prev = { t: kt, ...next }; cur = next;
  }
  return { ...cur, mood, pose };
}

export function evalAnim(el: { pos?: V3; rot?: V3 | number; scale?: V3 | number; anim?: Anim }, t: number, timeScale = 1): Xf {
  const a = el.anim; const tt = t * timeScale;
  let x = evalKeys(baseXf(el), a?.keys, t);
  if (!a) return x;
  x = { ...x, pos: [...x.pos] as V3, rot: [...x.rot] as V3, scale: [...x.scale] as V3 };
  if (a.spin) { x.rot[0] += a.spin[0] * tt; x.rot[1] += a.spin[1] * tt; x.rot[2] += a.spin[2] * tt; }
  if (a.float) x.pos[1] += Math.sin(tt * 1.4) * a.float;
  if (a.bob) x.pos[1] += Math.abs(Math.sin(tt * 4)) * a.bob;
  if (a.sway) x.rot[2] += Math.sin(tt * 1.6) * a.sway;
  if (a.pulse) { const p = 1 + Math.sin(tt * 3) * a.pulse; x.scale = [x.scale[0] * p, x.scale[1] * p, x.scale[2] * p]; }
  if (a.orbit) { const o = a.orbit, c = o.center || [0, 0, 0], ang = tt * o.speed; const ax = o.axis || 'y';
    const [u, v] = [Math.cos(ang) * o.radius, Math.sin(ang) * o.radius];
    if (ax === 'y') { x.pos[0] += c[0] + u; x.pos[2] += c[2] + v; } else if (ax === 'x') { x.pos[1] += c[1] + u; x.pos[2] += c[2] + v; } else { x.pos[0] += c[0] + u; x.pos[1] += c[1] + v; } }
  return x;
}
