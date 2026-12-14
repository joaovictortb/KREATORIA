// <Figure>: one parametric rigged character. Everything is a pure function of time `t` (seconds in the shot): poses, blinks, moods, talking.
// Presets give a whole person in one word ("scientist", "hoodie", "king"...); every field can be overridden per cast member.
import type { Look, V3 } from '../core/types';
import { clamp, lerp } from '../core/math';
import { Solid, material, Glow } from '../stage/materials';
import { PROPS } from '../core/registry';
import { BASE_POSE, FigureSpec, MOODS, POSES, PRESETS, Pose, faceAt, mergePose } from './presets';

const INK = '#0b0b12';
const PI = Math.PI;

function lerpPose(a: Pose, b: Pose, k: number): Pose {
  const o: any = {};
  for (const key of Object.keys(a) as (keyof Pose)[]) {
    const x: any = a[key], y: any = b[key];
    if (typeof x === 'number') o[key] = lerp(x, y, k);
    else if (typeof x === 'boolean') o[key] = k > 0.5 ? y : x;
    else { o[key] = {}; for (const f of Object.keys(x)) o[key][f] = lerp(x[f], y[f], k); }
  }
  return o;
}
export function resolveSpec(spec: any): Required<Pick<FigureSpec, 'headStyle' | 'limbs' | 'build'>> & FigureSpec {
  const pre = PRESETS[spec.preset || 'hoodie'] || PRESETS.hoodie;
  const s: any = { ...pre };
  for (const k of Object.keys(spec)) if (spec[k] !== undefined && !['pos', 'rot', 'scale', 'anim', 'from', 'until', 'enter', 'exit', 'id', 'ref'].includes(k)) s[k] = spec[k];
  if (s.color) { s.top = s.color; }
  s.headStyle ||= 'skin'; s.limbs ||= 'tube'; s.build ||= 'bean';
  return s;
}
/** events (t, value) from keyframes for a field such as mood/pose, plus the base value at t=0 */
function timeline(spec: any, field: 'mood' | 'pose', base: any, t: number) {
  const ev: { t: number; v: any }[] = [{ t: -1e9, v: base }];
  for (const k of spec.anim?.keys || []) if (k[field] != null) ev.push({ t: k.t as number, v: k[field] });
  ev.sort((a, b) => a.t - b.t);
  let i = 0; while (i < ev.length - 1 && ev[i + 1].t <= t) i++;
  return { cur: ev[i].v, prev: i > 0 ? ev[i - 1].v : ev[i].v, since: t - ev[i].t };
}
const poseOf = (p: any, t: number): Pose => {
  if (p && typeof p === 'object') return mergePose(POSES.idle(t), p);
  const fn = POSES[p || 'idle']; if (!fn) throw new Error(`unknown pose "${p}". Use: ${Object.keys(POSES).join(', ')}`);
  return mergePose(fn(t));
};

export function Figure({ spec, t, look, aim }: { spec: any; t: number; look: Look; aim?: [number, number] }) {
  const s = resolveSpec(spec);
  const ink = s.headStyle === 'ink', blob = s.headStyle === 'blob', box = s.headStyle === 'box';
  const R = blob ? 0.5 : ink ? 0.27 : box ? 0.24 : 0.23, skin = ink ? INK : s.skin || '#e8b896';
  const hipY = 0.9, torsoLen = 0.5, headY = torsoLen + R * 0.9, H0 = hipY + torsoLen + R * 1.9, sc = (s.height ?? 1.8) / H0;
  const w = ({ bean: 1, slim: 0.85, broad: 1.25, round: 1.35 } as any)[s.build] ?? 1;
  const top = s.top || '#d9342b', bottom = s.bottom || INK, shoes = s.shoes || INK, stick = s.limbs === 'stick';
  const hairColor = s.hairColor || '#2a1d14';

  // pose + mood timelines (cross-faded)
  const pt = timeline(spec, 'pose', spec.pose, t), mt = timeline(spec, 'mood', spec.mood, t);
  const pose = lerpPose(poseOf(pt.prev, t), poseOf(pt.cur, t), clamp(pt.since / 0.25));
  const talking = spec.talk === true || (Array.isArray(spec.talk) && t >= spec.talk[0] && t <= spec.talk[1]);
  const face = faceAt(mt.cur, mt.prev, mt.since);
  const blinkP = (t + (spec.seed ?? 0) * 1.7) % 3.7, blink = blinkP < 0.14 ? Math.sin((blinkP / 0.14) * PI) : 0;
  const breath = Math.sin(t * 1.9) * 0.012;

  // where the eyes point: explicit [x,y] (-1..1), or computed from a look-at target (aim = yaw,pitch in the character's frame)
  const lk = Array.isArray(spec.look) ? (spec.look as number[]) : [0, 0];
  const yaw = aim ? clamp(aim[0], -1.2, 1.2) : 0, pitch = aim ? clamp(aim[1], -0.6, 0.6) : 0;
  const headYaw = clamp(pose.headY + yaw * 0.6, -0.75, 0.75), headPitch = pose.headX - pitch * 0.5;   // never turn the face past ~43° so the eyes stay readable
  const pup: [number, number] = [clamp(lk[0] + (yaw - headYaw) * 1.5, -1, 1), clamp((lk[1] || 0) - pitch * 0.5 * 1.4, -1, 1)];

  const limbCol = stick ? INK : s.sleeves === 'short' ? skin : top, legCol = stick ? INK : bottom;
  const handCol = ink || stick ? INK : skin;

  const Arm = ({ side, a }: { side: 1 | -1; a: Pose['armL'] }) => {
    const hold = side === 1 && s.holding?.type ? PROPS[s.holding.type] : undefined;
    return (
      <group position={[side * (0.17 * w + 0.045), torsoLen * 0.9, 0]} rotation={[-a.fwd, 0, side * a.out]}>
        {stick ? <Solid kind="cyl" args={[0.026, 0.026, 0.3]} color={INK} look={look} pos={[0, -0.15, 0]} outline={false} /> : <Solid kind="capsule" args={[0.05, 0.2]} color={top} look={look} pos={[0, -0.15, 0]} outline={false} />}
        <group position={[0, -0.3, 0]} rotation={[-a.el, 0, 0]}>
          {stick ? <Solid kind="cyl" args={[0.026, 0.026, 0.28]} color={INK} look={look} pos={[0, -0.14, 0]} outline={false} /> : <Solid kind="capsule" args={[0.045, 0.19]} color={limbCol} look={look} pos={[0, -0.14, 0]} outline={false} />}
          <Solid kind="sphere" args={[stick ? 0.06 : 0.055, 16, 12]} color={handCol} look={look} pos={[0, -0.3, 0]} outline={false} />
          {hold && <group position={s.holding.pos || [0, -0.3, 0.07]} rotation={s.holding.rot ? s.holding.rot.map((d: number) => (d * PI) / 180) : [0, 0, 0]} scale={s.holding.scale ?? 0.5}>{hold({ p: s.holding, t, dur: 1, look })}</group>}
        </group>
      </group>
    );
  };
  const Leg = ({ side, l }: { side: 1 | -1; l: Pose['legL'] }) => (
    <group position={[side * 0.1 * w, hipY, 0]} rotation={[-l.fwd, 0, side * l.out]}>
      {stick ? <Solid kind="cyl" args={[0.03, 0.03, 0.42]} color={INK} look={look} pos={[0, -0.21, 0]} outline={false} /> : <Solid kind="capsule" args={[0.058, 0.3]} color={legCol} look={look} pos={[0, -0.21, 0]} outline={false} />}
      <group position={[0, -0.42, 0]} rotation={[l.knee, 0, 0]}>
        {stick ? <Solid kind="cyl" args={[0.03, 0.03, 0.42]} color={INK} look={look} pos={[0, -0.21, 0]} outline={false} /> : <Solid kind="capsule" args={[0.052, 0.3]} color={legCol} look={look} pos={[0, -0.21, 0]} outline={false} />}
        <Solid kind="sphere" args={[1, 16, 12]} color={shoes} look={look} pos={[0, -0.435, 0.045]} scale={[0.07, 0.045, 0.12]} outline={false} />
      </group>
    </group>
  );

  return (
    <group scale={[sc, sc, sc]}>
      <group position={[0, pose.bodyY - (pose.sit ? 0.4 : 0) + breath * 0.2, 0]} rotation={[0, pose.twist, pose.sway]}>
        {!blob && s.legs !== false && <><Leg side={-1} l={pose.legL} /><Leg side={1} l={pose.legR} /></>}
        {blob && <><Solid kind="sphere" args={[1, 12, 10]} color={top} look={look} pos={[-0.18, 0.05, 0.05]} scale={[0.12, 0.07, 0.16]} outline={false} /><Solid kind="sphere" args={[1, 12, 10]} color={top} look={look} pos={[0.18, 0.05, 0.05]} scale={[0.12, 0.07, 0.16]} outline={false} /></>}
        {!blob && <Solid kind="rbox" args={[0.3 * w, 0.22, 0.22, 0.08]} color={bottom} look={look} pos={[0, hipY, 0]} />}
        <group position={[0, hipY, 0]} rotation={[pose.lean + breath, 0, 0]}>
          {!blob && <Solid kind="capsule" args={[0.17 * w, 0.28]} color={top} look={look} pos={[0, torsoLen / 2, 0]} scale={[1, 1, 0.82]} />}
          {!blob && <Arm side={-1} a={pose.armL} />}
          {!blob && <Arm side={1} a={pose.armR} />}
          {blob && <><group position={[-0.5, 0.45, 0]}><Arm side={-1} a={pose.armL} /></group><group position={[0.5, 0.45, 0]}><Arm side={1} a={pose.armR} /></group></>}
          <Torsoware s={s} w={w} top={top} look={look} t={t} hipY={hipY} torsoLen={torsoLen} />
          <group position={[0, blob ? 0.55 : headY, 0]} rotation={[headPitch, headYaw, pose.headZ]}>
            <Head s={s} R={R} skin={skin} ink={ink} look={look} face={face} talking={talking} t={t} blink={blink} pup={pup} hairColor={hairColor} blob={blob} box={box} top={top} />
          </group>
        </group>
      </group>
    </group>
  );
}

function Torsoware({ s, w, top, look, t, hipY, torsoLen }: any) {
  const ex: string[] = ([] as string[]).concat(s.extra || []);
  const c = s.extraColor;
  return (
    <>
      {ex.includes('labcoat') && <><Solid kind="capsule" args={[0.19 * w, 0.3]} color={c || '#fbfbfd'} look={look} pos={[0, torsoLen / 2, 0]} scale={[1, 1, 0.9]} /><Solid kind="rbox" args={[0.42 * w, 0.5, 0.26, 0.06]} color={c || '#fbfbfd'} look={look} pos={[0, -0.12, 0]} /></>}
      {ex.includes('coat') && <><Solid kind="capsule" args={[0.19 * w, 0.3]} color={c || '#7a5a38'} look={look} pos={[0, torsoLen / 2, 0]} scale={[1, 1, 0.9]} /><Solid kind="rbox" args={[0.44 * w, 0.58, 0.27, 0.06]} color={c || '#7a5a38'} look={look} pos={[0, -0.16, 0]} /></>}
      {ex.includes('apron') && <Solid kind="rbox" args={[0.3 * w, 0.62, 0.05, 0.02]} color={c || '#f4efe3'} look={look} pos={[0, 0.12, 0.16 * w]} />}
      {ex.includes('tie') && <><Solid kind="rbox" args={[0.045, 0.2, 0.03, 0.01]} color={c || '#c0392b'} look={look} pos={[0, 0.3, 0.16 * w]} /><Solid kind="cone" args={[0.04, 0.07, 4]} color={c || '#c0392b'} look={look} pos={[0, 0.42, 0.16 * w]} rot={[0, 0, PI]} outline={false} /></>}
      {ex.includes('scarf') && <><Solid kind="torus" args={[0.14, 0.05, 12, 24]} color={c || '#f2b33d'} look={look} pos={[0, torsoLen + 0.02, 0]} rot={[PI / 2, 0, 0]} /><Solid kind="rbox" args={[0.08, 0.3, 0.03, 0.01]} color={c || '#f2b33d'} look={look} pos={[0.08, 0.3, 0.17 * w]} /></>}
      {ex.includes('backpack') && <Solid kind="rbox" args={[0.3 * w, 0.4, 0.16, 0.06]} color={c || '#8a5a3a'} look={look} pos={[0, 0.28, -0.2]} />}
      {ex.includes('cape') && <Solid kind="box" args={[0.46 * w, 0.95, 0.025]} color={c || '#b22b3a'} look={look} pos={[0, 0.0, -0.17 * w]} rot={[0.12 + Math.sin(t * 2) * 0.05, 0, 0]} opts={{ double: true }} outline={false} />}
      {ex.includes('hood') && <><Solid kind="torus" args={[0.16, 0.06, 12, 24]} color={top} look={look} pos={[0, torsoLen + 0.01, 0]} rot={[PI / 2, 0, 0]} outline={false} /></>}
      {ex.includes('beard') && null}
    </>
  );
}

function Head({ s, R, skin, ink, look, face, talking, t, blink, pup, hairColor, blob, box, top }: any) {
  const ex: string[] = ([] as string[]).concat(s.extra || []);
  const flat = { shading: 'flat' as const };
  const eyeX = (ink ? 0.4 : 0.38) * R, eyeY = 0.08 * R;
  const ew = (ink ? 0.3 : 0.21) * R * face.eyeW, eh = (ink ? 0.4 : 0.27) * R * face.eyeH;
  const surf = (x: number, y: number) => Math.sqrt(Math.max(0.05, R * R - x * x - y * y)) * 0.985;
  const lid = clamp(Math.max(face.lid, blink));
  const talk = talking ? clamp(0.3 + Math.abs(Math.sin(t * 17)) * Math.abs(Math.sin(t * 5.3 + 1)) * 0.9) : 0;
  const feat = ink ? '#f6f6f6' : '#7a2f33', browCol = ink ? '#f6f6f6' : hairColor;
  const headCol = box ? skin : skin;
  const mz = surf(0, -0.38 * R);
  const mouthKind = talking ? 'open' : face.mouth;
  const mw = (0.17 * R) * face.mouthW;
  return (
    <group>
      {/* skull */}
      {box ? <Solid kind="rbox" args={[R * 1.9, R * 1.7, R * 1.7, R * 0.4]} color={skin} look={look} /> :
        <Solid kind="sphere" args={[R, 40, 28]} color={skin} look={look} scale={[1, s.headShape === 'egg' ? 1.1 : 1, 1]} />}
      {/* rim catch-light for the ink head, as in the reference look: a thin warm arc hugging the upper-right silhouette */}
      {ink && look.outline && <group rotation={[0, 0, 0.1]}><Solid kind="torus" args={[R * 1.035, R * 0.022, 6, 48, PI * 0.5]} color={look.accent} look={look} pos={[0, 0, -R * 0.05]} outline={false} opts={{ shading: 'flat' }} shadow={false} /></group>}
      {/* eyes */}
      {[-1, 1].map((sg) => {
        const x = sg * eyeX, z = surf(x, eyeY) + 0.005;
        const pw = ew * (ink ? 0.38 : 0.55) * face.pupil, ph = eh * (ink ? 0.38 : 0.55) * face.pupil;
        const px = x + pup[0] * (ew - pw) * 0.85, py = eyeY + pup[1] * (eh - ph) * 0.8;
        const brow = sg > 0 ? face.browR : face.browL;
        const lidH = lid * eh * 2.05;
        return (
          <group key={sg}>
            <Solid kind="sphere" args={[1, 20, 14]} color="#ffffff" look={look} pos={[x, eyeY, z]} scale={[ew, eh, R * 0.1]} outline={false} opts={flat} shadow={false} />
            <Solid kind="sphere" args={[1, 14, 10]} color={ink ? INK : '#1b1b26'} look={look} pos={[px, py, z + R * 0.085]} scale={[pw, ph, R * 0.03]} outline={false} opts={flat} shadow={false} />
            {ink && <Solid kind="sphere" args={[1, 8, 6]} color="#ffffff" look={look} pos={[px - pw * 0.3, py + ph * 0.35, z + R * 0.115]} scale={[pw * 0.28, ph * 0.28, R * 0.01]} outline={false} opts={flat} shadow={false} />}
            {lid > 0.01 && <Solid kind="box" args={[ew * 2.5, 1, R * 0.03]} color={skin} look={look} pos={[x, eyeY + eh - lidH / 2 + 0.002, z + R * 0.11]} scale={[1, Math.max(0.001, lidH), 1]} outline={false} opts={flat} shadow={false} />}
            <Solid kind="capsule" args={[R * 0.022, R * 0.3]} color={browCol} look={look} pos={[x, eyeY + eh + R * 0.17 + face.browY * R, surf(x, eyeY + eh + R * 0.17) + 0.005]} rot={[0, 0, PI / 2 + sg * -brow]} outline={false} opts={flat} shadow={false} />
            {face.blush && !ink && <Solid kind="sphere" args={[1, 10, 8]} color="#ff8fa0" look={look} pos={[sg * R * 0.58, -0.12 * R, surf(sg * R * 0.58, -0.12 * R)]} scale={[R * 0.13, R * 0.08, R * 0.02]} outline={false} opts={{ shading: 'flat', opacity: 0.55 }} shadow={false} />}
          </group>
        );
      })}
      {/* mouth */}
      <group position={[0, -0.38 * R, mz]}>
        {(mouthKind === 'flat') && <Solid kind="capsule" args={[R * 0.022, mw * 1.6]} color={feat} look={look} rot={[0, 0, PI / 2]} outline={false} opts={flat} shadow={false} />}
        {(mouthKind === 'smile' || mouthKind === 'laugh') && mouthKind === 'smile' && <Solid kind="torus" args={[mw, R * 0.024, 6, 20, PI]} color={feat} look={look} pos={[0, mw * 0.55, 0]} rot={[0, 0, PI]} outline={false} opts={flat} shadow={false} />}
        {mouthKind === 'frown' && <Solid kind="torus" args={[mw, R * 0.024, 6, 20, PI]} color={feat} look={look} pos={[0, -mw * 0.5, 0]} outline={false} opts={flat} shadow={false} />}
        {mouthKind === 'smirk' && <Solid kind="torus" args={[mw * 0.9, R * 0.024, 6, 20, PI * 0.7]} color={feat} look={look} pos={[R * 0.05, mw * 0.4, 0]} rot={[0, 0, PI * 1.15]} outline={false} opts={flat} shadow={false} />}
        {(mouthKind === 'open' || mouthKind === 'o' || mouthKind === 'laugh') && <Solid kind="sphere" args={[1, 16, 12]} color={ink ? '#f6f6f6' : '#3a0f16'} look={look} pos={[0, -0.01, 0]} scale={mouthKind === 'laugh' ? [R * 0.2, R * 0.16, R * 0.03] : mouthKind === 'o' ? [R * 0.08, R * 0.11, R * 0.03] : [R * 0.13 * (talking ? 1 : face.mouthW), R * (0.05 + (talking ? talk * 0.13 : 0.07)), R * 0.03]} outline={false} opts={flat} shadow={false} />}
        {mouthKind === 'grit' && <Solid kind="rbox" args={[mw * 2.1, R * 0.11, R * 0.03, R * 0.04]} color={ink ? '#f6f6f6' : '#fdfdfd'} look={look} outline={false} opts={flat} shadow={false} />}
      </group>
      {face.sweat && <Solid kind="sphere" args={[1, 10, 8]} color="#7fd6e8" look={look} pos={[R * 0.82, R * 0.35 + Math.sin(t * 3) * 0.01, R * 0.25]} scale={[R * 0.1, R * 0.16, R * 0.1]} outline={false} opts={flat} />}
      <HeadGear s={s} R={R} look={look} hairColor={hairColor} ex={ex} top={top} eyeX={eyeX} eyeY={eyeY} surf={surf} t={t} />
    </group>
  );
}

function HeadGear({ s, R, look, hairColor, ex, top, eyeX, eyeY, surf, t }: any) {
  const hat = s.hat, hc = s.hatColor || '#c0392b', hair = s.hair;
  const hs: V3 = [1, 1, 1];
  return (
    <>
      {hair && hair !== 'none' && s.headStyle !== 'ink' && s.headStyle !== 'box' && (
        <>
          <Solid kind="sphere" args={[R * 1.06, 32, 20]} color={hairColor} look={look} pos={[0, R * 0.3, -R * 0.14]} scale={[1, 0.82, 1.02]} />
          {hair === 'long' && <Solid kind="sphere" args={[R * 1.0, 24, 16]} color={hairColor} look={look} pos={[0, -R * 0.35, -R * 0.4]} scale={[1.02, 1.5, 0.75]} />}
          {hair === 'bun' && <Solid kind="sphere" args={[R * 0.36, 16, 12]} color={hairColor} look={look} pos={[0, R * 1.08, -R * 0.3]} />}
          {hair === 'spiky' && [-0.6, -0.3, 0, 0.3, 0.6].map((a, i) => <Solid key={i} kind="cone" args={[R * 0.2, R * 0.55, 8]} color={hairColor} look={look} pos={[Math.sin(a) * R * 0.85, R * (0.85 + (i % 2) * 0.1), -R * 0.1]} rot={[0, 0, -a]} />)}
          {hair === 'curly' && [0, 1, 2, 3, 4, 5, 6, 7].map((i) => <Solid key={i} kind="sphere" args={[R * 0.3, 12, 10]} color={hairColor} look={look} pos={[Math.cos(i * 0.8) * R * 0.78, R * (0.62 + (i % 3) * 0.14), Math.sin(i * 0.8) * R * 0.55 - R * 0.1]} />)}
        </>
      )}
      {ex.includes('beard') && <Solid kind="sphere" args={[R * 0.6, 20, 14]} color={hairColor} look={look} pos={[0, -R * 0.55, R * 0.42]} scale={[1, 0.9, 0.7]} />}
      {hat === 'cap' && <><Solid kind="sphere" args={[R * 1.07, 28, 16]} color={hc} look={look} pos={[0, R * 0.52, 0]} scale={[1, 0.58, 1.02]} /><Solid kind="cyl" args={[R * 0.72, R * 0.72, R * 0.06, 24]} color={hc} look={look} pos={[0, R * 0.46, R * 0.78]} rot={[0.1, 0, 0]} scale={[1, 1, 0.7]} /></>}
      {hat === 'beanie' && <><Solid kind="sphere" args={[R * 1.08, 28, 16]} color={hc} look={look} pos={[0, R * 0.45, 0]} scale={[1, 0.82, 1.02]} /><Solid kind="torus" args={[R * 0.98, R * 0.14, 10, 30]} color={top} look={look} pos={[0, R * 0.3, 0]} rot={[PI / 2, 0, 0]} /></>}
      {hat === 'tophat' && <><Solid kind="cyl" args={[R * 0.62, R * 0.62, R * 1.1, 28]} color={hc} look={look} pos={[0, R * 1.5, 0]} /><Solid kind="cyl" args={[R * 1.1, R * 1.1, R * 0.07, 32]} color={hc} look={look} pos={[0, R * 0.95, 0]} /></>}
      {hat === 'fedora' && <><Solid kind="cyl" args={[R * 0.6, R * 0.68, R * 0.55, 28]} color={hc} look={look} pos={[0, R * 1.2, 0]} /><Solid kind="cyl" args={[R * 1.22, R * 1.22, R * 0.06, 32]} color={hc} look={look} pos={[0, R * 0.95, 0]} rot={[0.08, 0, 0]} /></>}
      {hat === 'hardhat' && <><Solid kind="sphere" args={[R * 1.1, 28, 16]} color={hc} look={look} pos={[0, R * 0.5, 0]} scale={[1, 0.7, 1.05]} /><Solid kind="cyl" args={[R * 1.05, R * 1.05, R * 0.06, 28]} color={hc} look={look} pos={[0, R * 0.38, R * 0.1]} /></>}
      {hat === 'crown' && <><Solid kind="cyl" args={[R * 0.7, R * 0.78, R * 0.35, 24]} color={hc} look={look} pos={[0, R * 1.02, 0]} opts={{ metal: 0.7, rough: 0.3 }} />{[0, 1, 2, 3, 4].map((i) => <Solid key={i} kind="cone" args={[R * 0.14, R * 0.34, 6]} color={hc} look={look} pos={[Math.cos(i * 1.2566) * R * 0.62, R * 1.34, Math.sin(i * 1.2566) * R * 0.62]} opts={{ metal: 0.7, rough: 0.3 }} />)}</>}
      {hat === 'chef' && <><Solid kind="cyl" args={[R * 0.7, R * 0.72, R * 0.5, 24]} color={hc} look={look} pos={[0, R * 1.05, 0]} /><Solid kind="sphere" args={[R * 0.82, 20, 14]} color={hc} look={look} pos={[0, R * 1.5, 0]} scale={[1, 0.7, 1]} /></>}
      {hat === 'headband' && <Solid kind="torus" args={[R * 1.0, R * 0.07, 8, 30]} color={hc} look={look} pos={[0, R * 0.42, 0]} rot={[PI / 2, 0, 0]} />}
      {ex.includes('hood') && <Solid kind="sphere" args={[R * 1.06, 28, 20]} color={top} look={look} pos={[0, R * 0.02, -R * 0.42]} scale={[1.02, 1.03, 0.7]} />}
      {ex.includes('helmet') && <Solid kind="sphere" args={[R * 1.42, 32, 24]} color="#bfe3f2" look={look} outline={false} opts={{ glass: true, opacity: 0.22 }} shadow={false} />}
      {ex.includes('helmet') && <Solid kind="torus" args={[R * 1.1, R * 0.16, 10, 30]} color="#dfe3ee" look={look} pos={[0, -R * 1.0, 0]} rot={[PI / 2, 0, 0]} />}
      {s.glasses === 'round' && <>{[-1, 1].map((sg) => <Solid key={sg} kind="torus" args={[R * 0.25, R * 0.028, 8, 28]} color="#2a2a35" look={look} pos={[sg * eyeX, eyeY, surf(sg * eyeX, eyeY) + R * 0.1]} outline={false} />)}<Solid kind="box" args={[R * 0.2, R * 0.03, R * 0.03]} color="#2a2a35" look={look} pos={[0, eyeY, surf(0, eyeY) + R * 0.1]} outline={false} /></>}
      {s.glasses === 'shades' && <>{[-1, 1].map((sg) => <Solid key={sg} kind="rbox" args={[R * 0.5, R * 0.34, R * 0.05, R * 0.1]} color="#0b0b12" look={look} pos={[sg * eyeX, eyeY, surf(sg * eyeX, eyeY) + R * 0.12]} outline={false} />)}</>}
      {s.glasses === 'goggles' && <>{[-1, 1].map((sg) => <Solid key={sg} kind="cyl" args={[R * 0.27, R * 0.27, R * 0.12, 20]} color="#7fd6e8" look={look} pos={[sg * eyeX, eyeY, surf(sg * eyeX, eyeY) + R * 0.1]} rot={[PI / 2, 0, 0]} opts={{ glass: true, opacity: 0.5 }} />)}<Solid kind="torus" args={[R * 1.0, R * 0.05, 8, 30]} color="#3a2a1c" look={look} pos={[0, eyeY, 0]} rot={[PI / 2, 0, 0]} outline={false} /></>}
    </>
  );
}
