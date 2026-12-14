// <Placed>: puts any element in the world: position/rotation/scale + keyframes + loops + appear/disappear + enter/exit animation.
import type { ReactNode } from 'react';
import { clamp, ease, evalAnim, seg, Xf } from '../core/math';

export function Placed({ el, t, dur, ts = 1, children }: { el: any; t: number; dur: number; ts?: number; children: (tt: number, xf: Xf) => ReactNode }) {
  const from = el.from ?? 0, until = el.until ?? dur + 1;
  if (t < from - 1e-6 || t > until + 1e-6) return null;
  const xf = evalAnim(el, t, ts);
  let [sx, sy, sz] = xf.scale; const pos: [number, number, number] = [...xf.pos] as any;
  const a = t - from, b = until - t, enter = el.enter || 'none', exit = el.exit || 'none';
  if (enter !== 'none') {
    const k = clamp(a / 0.45);
    if (enter === 'pop') { const e = ease('back', k); sx *= e; sy *= e; sz *= e; }
    if (enter === 'grow') { const e = ease('out', k); sy *= e; }
    if (enter === 'rise') { pos[1] += (1 - ease('out', k)) * -1.2; const e = ease('out', k); sx *= e; sy *= e; sz *= e; }
    if (enter === 'drop') { pos[1] += (1 - ease('bounce', k)) * 3; }
  }
  if (exit !== 'none' && until <= dur) {
    const k = 1 - clamp(b / 0.4);
    if (exit === 'pop') { const e = 1 - ease('in', k); sx *= e; sy *= e; sz *= e; }
    if (exit === 'sink') { pos[1] -= ease('in', k) * 1.2; }
    if (exit === 'fall') { pos[1] -= ease('in', k) * 4; }
  }
  if (sx * sy * sz === 0) return null;
  return <group position={pos} rotation={xf.rot} scale={[sx, sy, sz]}>{children(t * ts, xf)}</group>;
}
