// Camera rigs: pure functions (no React, no WebGL) so the renderer AND tools/frame-check.ts use exactly the same maths.
import type { CameraSpec, CompiledShot, V3 } from '../core/types';
import { add3, clamp, deg, ease, evalAnim, lerp, lerp3, len3, noise, scale3, sub3 } from '../core/math';

export interface CamState { pos: V3; look: V3; fov: number; roll: number }

const norm3 = (a: V3): V3 => { const l = len3(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

/** world position of a cast member / prop referenced as "id", "id.head", "id.chest", "id.feet" at shot-time t */
export function resolveTarget(shot: CompiledShot, ref: string | V3 | undefined, t: number): V3 | undefined {
  if (ref == null) return undefined;
  if (Array.isArray(ref)) return ref as V3;
  const [id, part] = String(ref).split('.');
  const c = shot.cast?.find((x) => x.id === id);
  if (c) { const x = evalAnim(c as any, t, shot.timeScale ?? 1), s = (c.height ?? 1.8) / 1.8 * (x.scale[1] || 1); const y = part === 'feet' ? 0 : part === 'head' ? 1.62 * s : 1.12 * s; return [x.pos[0], x.pos[1] + y, x.pos[2]]; }
  const p = shot.props?.find((x) => x.id === id);
  if (p) { const x = evalAnim(p as any, t, shot.timeScale ?? 1); return [x.pos[0], x.pos[1] + (part === 'feet' ? 0 : 0.4 * (x.scale[1] || 1)), x.pos[2]]; }
  throw new Error(`camera target "${ref}": no cast or prop with that id in shot ${shot.id}`);
}

const DEF_POS: V3 = [0.6, 1.7, 6.2];
export function evalCamera(shot: CompiledShot, t: number): CamState {
  const c: CameraSpec = shot.camera || {};
  const dur = shot.dur, k = ease(c.ease ?? 'inout', t / dur);
  const rig = c.rig || (c.keys ? 'fly' : c.target || c.pos ? 'static' : 'static');
  const T0 = add3(resolveTarget(shot, c.target, t) ?? [0, 1.1, 0], c.offset ?? [0, 0, 0]);
  const fov = lerp(c.fov ?? 40, c.fovTo ?? c.fov ?? 40, k);
  let pos: V3 = c.pos ?? add3(T0, [0.7, 0.55, c.dist ?? 5.6]), look: V3 = T0, roll = deg(c.roll ?? 0);
  const dirFrom = (p: V3) => norm3(sub3(p, T0));
  const distFrom = (p: V3) => len3(sub3(p, T0));
  switch (rig) {
    case 'static': case 'dutch': case 'pov': case 'handheld': if (rig === 'dutch' && c.roll == null) roll = deg(8); break;
    case 'push': case 'pull': {
      const p0 = c.pos ?? add3(T0, [0.7, 0.45, c.dist ?? (rig === 'push' ? 6.4 : 3.6)]), d0 = distFrom(p0), dir = dirFrom(p0);
      const d1 = c.distTo ?? (rig === 'push' ? d0 * 0.55 : d0 * 1.7);
      pos = add3(T0, scale3(dir, lerp(d0, d1, k))); break;
    }
    case 'orbit': {
      const r = c.radius ?? c.dist ?? 5.5, a0 = deg(c.from ?? -28), a1 = deg(c.angle != null ? (c.from ?? -28) + c.angle : (c.from ?? -28) + 56), a = lerp(a0, a1, k), h = c.height ?? 0.7;
      pos = add3(T0, [Math.sin(a) * r, h, Math.cos(a) * r]); break;
    }
    case 'pan': {
      pos = c.pos ?? DEF_POS; const L1 = add3(resolveTarget(shot, c.lookTo, t) ?? add3(T0, [3, 0, 0]), c.offset ?? [0, 0, 0]); look = lerp3(T0, L1, k); break;
    }
    case 'crane': {
      const p0 = c.pos ?? add3(T0, [1.2, 0.3, c.dist ?? 6]), p1 = c.to ?? add3(p0, [0, 3.2, 0.6]); pos = lerp3(p0, p1, k); break;
    }
    case 'track': {
      const p0 = c.pos ?? add3(T0, [-2.5, 0.5, c.dist ?? 5]), p1 = c.to ?? add3(p0, [5, 0, 0]); pos = lerp3(p0, p1, k);
      const L1 = resolveTarget(shot, c.lookTo, t); look = L1 ? lerp3(T0, L1, k) : add3(T0, sub3(pos, p0)); break;
    }
    case 'whip': {
      const kk = ease('out', clamp(t / Math.min(dur, 0.7))); const p0 = c.pos ?? add3(T0, [0.4, 0.5, c.dist ?? 5]); pos = p0;
      look = lerp3(add3(T0, [-6, 0.4, 0]), T0, kk); break;
    }
    case 'topdown': pos = add3(T0, [0.001, c.dist ?? 9, 0.001]); break;
    case 'fly': {
      const ks = (c.keys || []).map((q) => ({ ...q, look: resolveTarget(shot, q.look as any, t) ?? [0, 1, 0] }));
      if (ks.length < 2) throw new Error(`camera.keys needs 2+ keys in shot ${shot.id}`);
      const times = ks.map((q, i) => (q.t != null ? q.t : (dur * i) / (ks.length - 1)));
      let i = 0; while (i < ks.length - 2 && t > times[i + 1]) i++;
      const u = ease(c.ease ?? 'inout', clamp((t - times[i]) / (times[i + 1] - times[i] || 1)));
      const p = (j: number) => ks[Math.max(0, Math.min(ks.length - 1, j))].pos;
      const cr = (a: V3, b: V3, cc: V3, d: V3, s: number): V3 => [0, 1, 2].map((n) => 0.5 * ((2 * b[n]) + (-a[n] + cc[n]) * s + (2 * a[n] - 5 * b[n] + 4 * cc[n] - d[n]) * s * s + (-a[n] + 3 * b[n] - 3 * cc[n] + d[n]) * s * s * s)) as V3;
      pos = cr(p(i - 1), p(i), p(i + 1), p(i + 2), u); look = lerp3(ks[i].look as V3, ks[i + 1].look as V3, u);
      return finish({ pos, look, fov: lerp(ks[i].fov ?? c.fov ?? 40, ks[i + 1].fov ?? c.fov ?? 40, u), roll }, c, t, rig);
    }
    default: throw new Error(`unknown camera rig "${rig}" in shot ${shot.id}. Use: static push pull orbit pan crane track fly whip handheld topdown pov dutch`);
  }
  return finish({ pos, look, fov, roll }, c, t, rig);
}

function finish(s: CamState, c: CameraSpec, t: number, rig: string): CamState {
  const sh = (c.shake ?? (rig === 'handheld' ? 0.35 : 0));
  if (sh > 0) {
    const n = (seed: number, f: number) => noise(t * f, seed) * sh * 0.06;
    s = { ...s, pos: add3(s.pos, [n(1, 1.7), n(2, 2.1), n(3, 1.3)]), look: add3(s.look, [n(4, 1.9), n(5, 2.3), 0]), roll: s.roll + n(6, 1.1) * 0.5 };
  }
  return s;
}
