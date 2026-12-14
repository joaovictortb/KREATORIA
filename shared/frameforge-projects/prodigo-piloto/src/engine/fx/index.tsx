// Effects: `fx: [{ type, ...options }]` (also placeable with pos/rot/scale/from/until like props). Always deterministic.
// dust · snow · embers · bubbles · sparkles · rain · confetti · beam · godrays · shockwave · glow · lightning · orbitRing · fog
import * as THREE from 'three';
import { registerFx } from '../core/registry';
import { Glow, Solid, material } from '../stage/materials';
import { rnd, TAU, seg, ease, clamp } from '../core/math';

const mats = new Map<string, THREE.Material>();
const basic = (c: string, o = 0.6, add = true) => { const k = c + o + add; let m = mats.get(k); if (!m) { m = new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }); mats.set(k, m); } return m; };

/** a field of drifting specks inside a box. mode: 'float' | 'fall' | 'rise' */
function Field({ f, t, look, mode, color, size, count, speed, spread, shape = 'sphere', op = 0.7 }: any) {
  const [W, H, D] = spread || [14, 8, 12];
  const n = f.count ?? count;
  return <group position={[0, f.y ?? (mode === 'fall' ? 0 : 0), f.z ?? -2]}>{Array.from({ length: n }).map((_, i) => {
    const r1 = rnd(i * 3 + 1), r2 = rnd(i * 5 + 2), r3 = rnd(i * 7 + 3), sp = (f.speed ?? speed) * (0.5 + r1);
    let x = (r1 - 0.5) * W + Math.sin(t * 0.6 + i) * 0.35, y = r2 * H, z = (r3 - 0.5) * D;
    if (mode === 'fall') y = H - ((r2 * H + t * sp) % H); else if (mode === 'rise') y = (r2 * H + t * sp) % H; else y = r2 * H + Math.sin(t * 0.5 + i) * 0.3;
    const s = (f.size ?? size) * (0.5 + r2), tw = 0.5 + 0.5 * Math.sin(t * 2.4 + i * 3);
    return <mesh key={i} position={[x, y, z]} material={basic(f.color || color, op * (f.twinkle ? 0.3 + 0.7 * tw : 1), f.add !== false)} dispose={null}>{shape === 'quad' ? <planeGeometry args={[s, s * 1.6]} /> : <sphereGeometry args={[s, 6, 5]} />}</mesh>;
  })}</group>;
}
registerFx('dust', (a) => <Field {...a} mode="float" color="#ffe2b0" size={0.025} count={70} speed={0.2} op={0.5} />);
registerFx('snow', (a) => <Field {...a} mode="fall" color="#ffffff" size={0.04} count={160} speed={0.6} spread={[18, 10, 14]} op={0.9} />);
registerFx('embers', (a) => <Field {...a} mode="rise" color="#ff9a3a" size={0.03} count={70} speed={0.8} op={0.9} />);
registerFx('bubbles', (a) => <Field {...a} mode="rise" color="#cfefff" size={0.06} count={50} speed={0.7} spread={[10, 9, 10]} op={0.45} />);
registerFx('sparkles', (a) => <Field {...a} mode="float" color="#fff2b0" size={0.035} count={60} speed={0.2} op={0.95} f={{ ...a.f, twinkle: true }} />);
registerFx('rain', (a) => <Field {...a} mode="fall" color="#bcd4ff" size={0.012} count={260} speed={9} spread={[18, 12, 14]} op={0.5} shape="quad" />);
registerFx('confetti', ({ f, t, look }) => <group position={[0, 0, f.z ?? -1]}>{Array.from({ length: f.count ?? 90 }).map((_, i) => { const r1 = rnd(i * 3), r2 = rnd(i * 5 + 1), r3 = rnd(i * 7 + 2), y = 7 - ((r2 * 7 + t * (1.3 + r1)) % 8); return <mesh key={i} position={[(r1 - 0.5) * 11 + Math.sin(t * 2 + i) * 0.4, y, (r3 - 0.5) * 7]} rotation={[t * 3 * r1 + i, t * 2 * r2, i]} material={basic([look.accent, look.accent2, look.palette.red || '#ff5a67', look.palette.green || '#3ddc97', '#ffffff'][i % 5], 0.95, false)} dispose={null}><planeGeometry args={[0.1, 0.16]} /></mesh>; })}</group>);
registerFx('beam', ({ f, t, look }) => <mesh position={[0, (f.h ?? 8) / 2, 0]} material={basic(f.color || look.key.color, f.opacity ?? 0.12)} dispose={null}><cylinderGeometry args={[f.r1 ?? 0.15, f.r2 ?? 1.4, f.h ?? 8, 28, 1, true]} /></mesh>);
registerFx('godrays', ({ f, t, look }) => <group>{Array.from({ length: f.n ?? 6 }).map((_, i) => <mesh key={i} position={[(i - 2.5) * 1.2, 5, (i % 2) * -1]} rotation={[0, 0, 0.35 + (i % 3) * 0.05]} material={basic(f.color || look.key.color, 0.05 + 0.03 * Math.sin(t * 0.8 + i), true)} dispose={null}><planeGeometry args={[0.7 + (i % 3) * 0.5, 16]} /></mesh>)}</group>);
registerFx('shockwave', ({ f, t, look }) => { const k = clamp(t / (f.over ?? 1)); const r = ease('out', k) * (f.r ?? 6); return k >= 1 ? null : <mesh rotation={[-PI2, 0, 0]} position={[0, 0.06, 0]} material={basic(f.color || look.accent, 0.8 * (1 - k))} dispose={null}><ringGeometry args={[Math.max(0.01, r - 0.18), r, 64]} /></mesh>; });
const PI2 = Math.PI / 2;
registerFx('glow', ({ f, t, look }) => <Glow color={f.color || look.accent} size={(f.size ?? 3) * (1 + (f.pulse ?? 0) * Math.sin(t * 3))} opacity={f.opacity ?? 0.6} />);
registerFx('lightning', ({ f, t, look }) => { const on = ((t * (f.rate ?? 2)) % 1) < 0.18; if (!on) return null; const seed = Math.floor(t * (f.rate ?? 2)); const pts = Array.from({ length: 9 }).map((_, i) => new THREE.Vector3((rnd(seed * 9 + i) - 0.5) * 1.2, 9 - i * 1.1, 0)); return <group>{pts.slice(0, -1).map((a, i) => { const b = pts[i + 1], d = b.clone().sub(a), L = d.length(); return <group key={i} position={a.clone().add(b).multiplyScalar(0.5).toArray()} rotation={[0, 0, Math.atan2(d.y, d.x) - PI2]}><mesh material={basic(f.color || '#e8f0ff', 1)} dispose={null}><cylinderGeometry args={[0.04, 0.04, L, 4]} /></mesh></group>; })}<Glow color="#bcd4ff" size={8} opacity={0.6} pos={[0, 5, -1]} /></group>; });
registerFx('orbitRing', ({ f, t, look }) => <group rotation={[f.tilt ?? 1.2, t * (f.speed ?? 0.6), 0]}><mesh material={basic(f.color || look.accent, 0.55)} dispose={null}><ringGeometry args={[(f.r ?? 1.5) - 0.025, f.r ?? 1.5, 64]} /></mesh><Glow color={f.color || look.accent} size={0.5} opacity={0.9} pos={[f.r ?? 1.5, 0, 0]} /></group>);
registerFx('fog', ({ f, t, look }) => <group>{Array.from({ length: f.n ?? 12 }).map((_, i) => <Glow key={i} blend="normal" color={f.color || '#8d98b8'} size={4 + rnd(i * 7) * 4} opacity={f.opacity ?? 0.16} pos={[(rnd(i * 3) - 0.5) * 18 + Math.sin(t * 0.2 + i) * 1.4, 0.5 + rnd(i) * 1.4, -1 - rnd(i * 5) * 9]} />)}</group>);
