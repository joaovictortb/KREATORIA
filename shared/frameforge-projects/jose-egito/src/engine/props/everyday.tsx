// Everyday objects: furniture, devices, kitchen, office. Each draws around its own origin, sitting on y=0.
import * as THREE from 'three';
import { registerProp, PROPS } from '../core/registry';
import { Solid, Glow, material } from '../stage/materials';
import { darken, lighten, mixHex } from '../core/color';
import { rnd, TAU, clamp, seg } from '../core/math';
import { TextPlane } from './text';
const PI = Math.PI;
const wood = (p: any, look: any) => p.color || look.palette.wood || '#8a5a3a';

registerProp('box', ({ p, look }) => <Solid kind="rbox" args={[p.w ?? 1, p.h ?? 1, p.d ?? 1, p.r ?? 0.06]} color={p.color || look.accent} look={look} pos={[0, (p.h ?? 1) / 2, 0]} opts={p.opts} />);
registerProp('sphere', ({ p, look }) => <Solid kind="sphere" args={[p.r ?? 0.5, 40, 28]} color={p.color || look.accent} look={look} pos={[0, p.lift ?? p.r ?? 0.5, 0]} opts={p.opts} />);
registerProp('cylinder', ({ p, look }) => <Solid kind="cyl" args={[p.r ?? 0.4, p.r2 ?? p.r ?? 0.4, p.h ?? 1, 32]} color={p.color || look.accent} look={look} pos={[0, (p.h ?? 1) / 2, 0]} opts={p.opts} />);
registerProp('cone', ({ p, look }) => <Solid kind="cone" args={[p.r ?? 0.5, p.h ?? 1, 32]} color={p.color || look.accent} look={look} pos={[0, (p.h ?? 1) / 2, 0]} opts={p.opts} />);

registerProp('table', ({ p, look }) => {
  const c = wood(p, look), h = p.h ?? 0.78;
  return p.shape === 'round' ? (
    <group><Solid kind="cyl" args={[p.r ?? 0.7, p.r ?? 0.7, 0.07, 40]} color={c} look={look} pos={[0, h, 0]} /><Solid kind="cyl" args={[0.07, 0.07, h, 12]} color={darken(c, 0.25)} look={look} pos={[0, h / 2, 0]} /><Solid kind="cyl" args={[0.34, 0.38, 0.05, 28]} color={darken(c, 0.25)} look={look} pos={[0, 0.025, 0]} /></group>
  ) : (
    <group><Solid kind="rbox" args={[p.w ?? 1.8, 0.08, p.d ?? 0.9, 0.03]} color={c} look={look} pos={[0, h, 0]} />{[-1, 1].flatMap((x) => [-1, 1].map((z) => <Solid key={`${x}${z}`} kind="rbox" args={[0.08, h, 0.08, 0.02]} color={darken(c, 0.25)} look={look} pos={[x * ((p.w ?? 1.8) / 2 - 0.08), h / 2, z * ((p.d ?? 0.9) / 2 - 0.08)]} />))}</group>
  );
});
registerProp('chair', ({ p, look }) => {
  const c = wood(p, look), s = p.seat || darken(c, 0.1);
  return (
    <group>
      <Solid kind="rbox" args={[0.5, 0.07, 0.5, 0.03]} color={s} look={look} pos={[0, 0.46, 0]} />
      <Solid kind="rbox" args={[0.5, 0.55, 0.06, 0.03]} color={s} look={look} pos={[0, 0.8, -0.23]} />
      {[-1, 1].flatMap((x) => [-1, 1].map((z) => <Solid key={`${x}${z}`} kind="cyl" args={[0.025, 0.025, 0.45, 8]} color={darken(c, 0.3)} look={look} pos={[x * 0.21, 0.225, z * 0.21]} outline={false} />))}
    </group>
  );
});
registerProp('desk', ({ p, look }) => {
  const c = wood(p, look);
  return <group><Solid kind="rbox" args={[p.w ?? 2.0, 0.07, p.d ?? 0.9, 0.025]} color={c} look={look} pos={[0, 0.76, 0]} /><Solid kind="rbox" args={[0.55, 0.7, (p.d ?? 0.9) - 0.1, 0.03]} color={darken(c, 0.2)} look={look} pos={[(p.w ?? 2) / 2 - 0.35, 0.37, 0]} /><Solid kind="rbox" args={[0.06, 0.74, (p.d ?? 0.9) - 0.1, 0.02]} color={darken(c, 0.3)} look={look} pos={[-(p.w ?? 2) / 2 + 0.1, 0.37, 0]} /></group>;
});
registerProp('sofa', ({ p, look }) => {
  const c = p.color || look.palette.mustard || look.accent, d = darken(c, 0.18);
  return <group><Solid kind="rbox" args={[2.2, 0.4, 0.95, 0.12]} color={c} look={look} pos={[0, 0.3, 0]} /><Solid kind="rbox" args={[2.2, 0.7, 0.28, 0.12]} color={c} look={look} pos={[0, 0.72, -0.4]} />{[-1, 1].map((x) => <Solid key={x} kind="rbox" args={[0.26, 0.55, 0.95, 0.1]} color={d} look={look} pos={[x * 1.05, 0.45, 0]} />)}{[-0.5, 0.5].map((x) => <Solid key={x} kind="rbox" args={[0.9, 0.18, 0.7, 0.08]} color={lighten(c, 0.08)} look={look} pos={[x, 0.58, 0.05]} />)}</group>;
});
registerProp('bed', ({ p, look }) => <group><Solid kind="rbox" args={[2.1, 0.35, 1.5, 0.05]} color={look.palette.wood || '#8a5a3a'} look={look} pos={[0, 0.2, 0]} /><Solid kind="rbox" args={[2.0, 0.22, 1.4, 0.1]} color="#f4f0ea" look={look} pos={[0, 0.5, 0]} /><Solid kind="rbox" args={[1.2, 0.2, 1.42, 0.08]} color={p.color || look.accent2} look={look} pos={[0.4, 0.62, 0]} /><Solid kind="rbox" args={[0.55, 0.14, 0.9, 0.06]} color="#ffffff" look={look} pos={[-0.7, 0.68, 0]} /></group>);
registerProp('lamp', ({ p, look }) => {
  const c = p.color || look.key.color, floor = (p.kind ?? 'floor') === 'floor', h = floor ? 1.6 : 0.5;
  return (
    <group>
      <Solid kind="cyl" args={[floor ? 0.2 : 0.14, floor ? 0.24 : 0.17, 0.05, 20]} color="#1b1b24" look={look} pos={[0, 0.025, 0]} outline={false} />
      <Solid kind="cyl" args={[0.025, 0.025, h, 8]} color="#1b1b24" look={look} pos={[0, h / 2, 0]} outline={false} />
      <Solid kind="cyl" args={[floor ? 0.22 : 0.17, floor ? 0.32 : 0.24, floor ? 0.38 : 0.26, 24]} color={lighten(c, 0.2)} look={look} pos={[0, h + 0.1, 0]} opts={{ emissive: c, glow: 1.3 }} outline={false} />
      <Glow color={c} size={floor ? 3.2 : 1.8} opacity={0.65} pos={[0, h + 0.1, 0]} />
      {p.light !== false && <pointLight position={[0, h + 0.2, 0.2]} color={c} intensity={p.intensity ?? 9} distance={9} decay={2} />}
    </group>
  );
});
registerProp('cup', ({ p, t, look }) => {
  const c = p.color || '#f1eee8', liquid = p.liquid || '#6a3e22';
  return (
    <group>
      <Solid kind="cyl" args={[0.07, 0.055, 0.11, 24]} color={c} look={look} pos={[0, 0.055, 0]} />
      <Solid kind="torus" args={[0.04, 0.012, 8, 16, PI]} color={c} look={look} pos={[0.075, 0.055, 0]} rot={[0, 0, -PI / 2]} outline={false} />
      <Solid kind="cyl" args={[0.06, 0.06, 0.005, 24]} color={liquid} look={look} pos={[0, 0.1, 0]} outline={false} />
      {p.steam !== false && [0, 1, 2, 3].map((i) => { const ph = ((t * 0.5 + i / 4) % 1); return <Solid key={i} kind="sphere" args={[0.025 + ph * 0.03, 8, 6]} color="#ffffff" look={look} pos={[Math.sin(ph * 6 + i) * 0.03, 0.14 + ph * 0.28, 0]} outline={false} opts={{ shading: 'flat', opacity: 0.35 * (1 - ph) }} shadow={false} />; })}
    </group>
  );
});
registerProp('mug', PROPS.cup);
registerProp('bottle', ({ p, look }) => <group><Solid kind="cyl" args={[0.07, 0.07, 0.26, 20]} color={p.color || '#3fbf7f'} look={look} pos={[0, 0.13, 0]} opts={{ glass: true, opacity: 0.6 }} /><Solid kind="cyl" args={[0.025, 0.035, 0.12, 14]} color={p.color || '#3fbf7f'} look={look} pos={[0, 0.32, 0]} opts={{ glass: true, opacity: 0.6 }} /><Solid kind="cyl" args={[0.03, 0.03, 0.03, 12]} color="#d9d9d9" look={look} pos={[0, 0.4, 0]} outline={false} /></group>);
registerProp('book', ({ p, look }) => <group rotation={[0, p.angle ?? 0, 0]}><Solid kind="rbox" args={[0.3, 0.05, 0.22, 0.01]} color={p.color || look.accent} look={look} pos={[0, 0.025, 0]} /><Solid kind="box" args={[0.28, 0.035, 0.2]} color="#f4efe3" look={look} pos={[0.01, 0.025, 0]} outline={false} /></group>);
registerProp('laptop', ({ p, look }) => {
  const sc = p.screen || look.accent2;
  return <group><Solid kind="rbox" args={[0.42, 0.02, 0.3, 0.01]} color="#c9ced8" look={look} pos={[0, 0.01, 0]} opts={{ metal: 0.6 }} /><group position={[0, 0.02, -0.14]} rotation={[-0.35, 0, 0]}><Solid kind="rbox" args={[0.42, 0.28, 0.015, 0.01]} color="#c9ced8" look={look} pos={[0, 0.14, 0]} opts={{ metal: 0.6 }} /><mesh position={[0, 0.14, 0.009]}><planeGeometry args={[0.38, 0.24]} /><meshBasicMaterial color={sc} toneMapped={false} /></mesh>{p.text && <TextPlane text={p.text} w={0.34} h={0.2} pos={[0, 0.14, 0.011]} color="#ffffff" />}</group><Glow color={sc} size={0.9} opacity={0.35} pos={[0, 0.3, 0.1]} /></group>;
});
registerProp('phone', ({ p, look }) => <group><Solid kind="rbox" args={[0.07, 0.012, 0.145, 0.012]} color="#15151c" look={look} pos={[0, 0.006, 0]} outline={false} /><mesh position={[0, 0.0125, 0]} rotation={[-PI / 2, 0, 0]}><planeGeometry args={[0.062, 0.13]} /><meshBasicMaterial color={p.screen || look.accent2} toneMapped={false} /></mesh>{p.text && <TextPlane text={p.text} w={0.055} h={0.1} pos={[0, 0.013, 0]} rot={[-PI / 2, 0, 0]} color="#fff" />}<Glow color={p.screen || look.accent2} size={0.5} opacity={0.4} pos={[0, 0.06, 0]} /></group>);
registerProp('screen', ({ p, look }) => {
  const w = p.w ?? 1.6, h = p.h ?? 0.9, c = p.screen || look.accent2;
  return <group><Solid kind="rbox" args={[w + 0.1, h + 0.1, 0.06, 0.03]} color="#15151c" look={look} pos={[0, h / 2 + (p.lift ?? 0.6), 0]} outline={false} /><mesh position={[0, h / 2 + (p.lift ?? 0.6), 0.035]}><planeGeometry args={[w, h]} /><meshBasicMaterial color={p.bg || mixHex(c, '#000000', 0.55)} toneMapped={false} /></mesh>{p.text && <TextPlane text={p.text} w={w * 0.92} h={h * 0.8} pos={[0, h / 2 + (p.lift ?? 0.6), 0.04]} color={p.textColor || '#ffffff'} />}{p.stand !== false && <><Solid kind="cyl" args={[0.05, 0.05, p.lift ?? 0.6, 10]} color="#15151c" look={look} pos={[0, (p.lift ?? 0.6) / 2, -0.02]} outline={false} /><Solid kind="cyl" args={[0.3, 0.32, 0.03, 20]} color="#15151c" look={look} pos={[0, 0.015, 0]} outline={false} /></>}<Glow color={c} size={w * 2.2} opacity={0.25} pos={[0, h / 2 + (p.lift ?? 0.6), 0.3]} /></group>;
});
registerProp('clock', ({ p, t, look }) => {
  const sp = p.speed ?? 1, mins = ((p.start ?? 10 * 60) + t * 60 * sp) % 720, ha = -(mins / 720) * TAU, ma = -((mins % 60) / 60) * TAU, r = p.r ?? 0.5;
  return <group rotation={p.wall === false ? [-PI / 2, 0, 0] : [0, 0, 0]} position={[0, p.wall === false ? 0.03 : r, 0]}><Solid kind="cyl" args={[r, r, 0.08, 40]} color={p.color || '#f4efe3'} look={look} rot={[PI / 2, 0, 0]} /><Solid kind="torus" args={[r, r * 0.07, 12, 40]} color={p.rim || '#2a2a35'} look={look} outline={false} />{Array.from({ length: 12 }).map((_, i) => <Solid key={i} kind="box" args={[r * 0.04, r * 0.1, 0.02]} color="#2a2a35" look={look} pos={[Math.sin((i / 12) * TAU) * r * 0.82, Math.cos((i / 12) * TAU) * r * 0.82, 0.05]} rot={[0, 0, -(i / 12) * TAU]} outline={false} />)}<Solid kind="box" args={[r * 0.05, r * 0.5, 0.02]} color="#15151c" look={look} pos={[Math.sin(-ha) * r * 0.22, Math.cos(-ha) * r * 0.22, 0.06]} rot={[0, 0, ha]} outline={false} /><Solid kind="box" args={[r * 0.035, r * 0.78, 0.02]} color="#15151c" look={look} pos={[Math.sin(-ma) * r * 0.36, Math.cos(-ma) * r * 0.36, 0.07]} rot={[0, 0, ma]} outline={false} /><Solid kind="sphere" args={[r * 0.06, 10, 8]} color={look.accent} look={look} pos={[0, 0, 0.08]} outline={false} /></group>;
});
registerProp('door', ({ p, t, look }) => {
  const c = p.color || look.palette.wood || '#8a5a3a', k = p.swing ? clamp(seg(t, p.openStart ?? 0, p.openEnd ?? 1)) : p.open ?? 0;
  return <group><Solid kind="box" args={[1.3, 2.3, 0.18]} color={darken(c, 0.35)} look={look} pos={[0, 1.15, -0.03]} outline={false} /><group position={[-0.55, 0, 0.02]} rotation={[0, -k * 1.7, 0]}><Solid kind="rbox" args={[1.1, 2.15, 0.07, 0.02]} color={c} look={look} pos={[0.55, 1.08, 0]} /><Solid kind="sphere" args={[0.05, 12, 8]} color="#d9b34a" look={look} pos={[0.95, 1.05, 0.06]} outline={false} opts={{ metal: 0.7 }} /></group>{k > 0.02 && <><mesh position={[0, 1.08, -0.04]}><planeGeometry args={[1.1, 2.15]} /><meshBasicMaterial color={p.light || '#ffe9b8'} toneMapped={false} /></mesh><Glow color={p.light || '#ffe9b8'} size={4.2} opacity={0.6 * k} pos={[0, 1.2, 0.3]} /></>}</group>;
});
registerProp('window', ({ p, look }) => { const w = p.w ?? 1.6, h = p.h ?? 1.5, fr = darken(look.palette.wood || '#8a5a3a', 0.2); return <group><Solid kind="box" args={[w + 0.2, h + 0.2, 0.1]} color={fr} look={look} pos={[0, h / 2 + 1, 0]} outline={false} /><mesh position={[0, h / 2 + 1, 0.06]}><planeGeometry args={[w, h]} /><meshBasicMaterial color={p.pane || '#bfe6ff'} toneMapped={false} /></mesh><Solid kind="box" args={[0.05, h, 0.06]} color={fr} look={look} pos={[0, h / 2 + 1, 0.08]} outline={false} /><Solid kind="box" args={[w, 0.05, 0.06]} color={fr} look={look} pos={[0, h / 2 + 1, 0.08]} outline={false} /></group>; });
registerProp('plant', ({ p, t, look }) => <group><Solid kind="cyl" args={[0.2, 0.15, 0.3, 16]} color={p.pot || look.palette.terracotta || '#c8643c'} look={look} pos={[0, 0.15, 0]} />{Array.from({ length: 7 }).map((_, i) => <group key={i} rotation={[0, i * 0.9, Math.sin(t * 1.3 + i) * 0.03]}><Solid kind="sphere" args={[1, 12, 8]} color={p.color || '#3f9f55'} look={look} pos={[0.12 + (i % 3) * 0.04, 0.55 + (i % 4) * 0.12, 0]} scale={[0.07, 0.2, 0.04]} rot={[0, 0, -0.4 - (i % 3) * 0.2]} outline={false} /></group>)}</group>);
registerProp('frame', ({ p, look }) => <group><Solid kind="rbox" args={[p.w ?? 0.8, p.h ?? 0.6, 0.05, 0.02]} color={darken(look.palette.wood || '#8a5a3a', 0.1)} look={look} pos={[0, (p.h ?? 0.6) / 2 + (p.lift ?? 1.4), 0]} outline={false} /><mesh position={[0, (p.h ?? 0.6) / 2 + (p.lift ?? 1.4), 0.03]}><planeGeometry args={[(p.w ?? 0.8) - 0.1, (p.h ?? 0.6) - 0.1]} /><meshBasicMaterial color={p.color || look.accent2} /></mesh></group>);
registerProp('mirror', ({ p, look }) => <group><Solid kind="rbox" args={[0.9, 1.7, 0.06, 0.04]} color={look.accent} look={look} pos={[0, 1.05, 0]} opts={{ metal: 0.6 }} outline={false} /><mesh position={[0, 1.05, 0.04]}><planeGeometry args={[0.78, 1.58]} /><meshStandardMaterial color="#dfeaf2" metalness={1} roughness={0.05} /></mesh></group>);
registerProp('rug', ({ p, look }) => <Solid kind="cyl" args={[p.r ?? 1.4, p.r ?? 1.4, 0.03, 48]} color={p.color || look.accent2} look={look} pos={[0, 0.015, 0]} outline={false} />);
registerProp('bench', ({ p, look }) => <group><Solid kind="rbox" args={[p.w ?? 1.6, 0.08, 0.45, 0.03]} color={wood(p, look)} look={look} pos={[0, 0.5, 0]} />{[-1, 1].map((x) => <Solid key={x} kind="rbox" args={[0.08, 0.5, 0.4, 0.02]} color={darken(wood(p, look), 0.25)} look={look} pos={[x * ((p.w ?? 1.6) / 2 - 0.1), 0.25, 0]} />)}</group>);
registerProp('shelf', ({ p, look }) => <group>{[0.2, 0.8, 1.4, 2.0].map((y, r) => <group key={r}><Solid kind="box" args={[p.w ?? 1.6, 0.06, 0.35]} color={wood(p, look)} look={look} pos={[0, y, 0]} outline={false} />{Array.from({ length: 6 }).map((_, i) => <Solid key={i} kind="rbox" args={[0.14, 0.3 + rnd(i + r * 7) * 0.15, 0.24, 0.02]} color={[look.accent, look.accent2, look.palette.red || '#c0392b', look.paper][Math.floor(rnd(i * 3 + r) * 4)]} look={look} pos={[-0.62 + i * 0.25, y + 0.2, 0]} outline={false} />)}</group>)}<Solid kind="box" args={[0.06, 2.1, 0.35]} color={darken(wood(p, look), 0.2)} look={look} pos={[-(p.w ?? 1.6) / 2, 1.05, 0]} outline={false} /><Solid kind="box" args={[0.06, 2.1, 0.35]} color={darken(wood(p, look), 0.2)} look={look} pos={[(p.w ?? 1.6) / 2, 1.05, 0]} outline={false} /></group>);
registerProp('lightbulb', ({ p, t, look }) => { const on = p.on ?? true, c = p.color || '#ffd86b'; return <group><Solid kind="sphere" args={[0.28, 28, 20]} color={on ? c : '#d8dde6'} look={look} pos={[0, 0.45, 0]} opts={{ emissive: on ? c : '#000000', glow: on ? 1.6 : 0, glass: !on, opacity: on ? 1 : 0.5 }} outline={false} /><Solid kind="cyl" args={[0.13, 0.11, 0.22, 16]} color="#9aa0ad" look={look} pos={[0, 0.1, 0]} opts={{ metal: 0.7 }} />{on && <Glow color={c} size={3.4 + Math.sin(t * 4) * 0.2} opacity={0.7} pos={[0, 0.45, 0]} />}{on && <pointLight position={[0, 0.5, 0.3]} color={c} intensity={8} distance={8} />}</group>; });
registerProp('balloon', ({ p, t, look }) => <group position={[0, Math.sin(t * 1.2) * 0.05, 0]}><Solid kind="sphere" args={[0.32, 24, 18]} color={p.color || look.accent} look={look} pos={[0, 1.6, 0]} scale={[1, 1.15, 1]} /><Solid kind="cone" args={[0.05, 0.08, 8]} color={p.color || look.accent} look={look} pos={[0, 1.2, 0]} rot={[PI, 0, 0]} outline={false} /><Solid kind="cyl" args={[0.005, 0.005, 1.2, 4]} color="#e8e8e8" look={look} pos={[0, 0.6, 0]} outline={false} /></group>);
