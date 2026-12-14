// YOUR OWN building blocks live here (this file is imported automatically). Nothing in src/engine needs to change.
//
//   registerProp('name', ({ p, t, dur, look }) => <JSX/>)     then use  { "type": "name", ... }  in a shot's props
//   registerEnv ('name', ({ e, t, look }) => <JSX/>)          then use  "env": { "type": "name" }
//   registerFx  ('name', ({ f, t, dur, look }) => <JSX/>)     then use  { "type": "name" } in fx
//   registerScene('Name', ({ t, dur, look, data }) => <JSX/>) then use  "custom": "Name", "customProps": {...}  on a shot
//
// Rules for everything you write: (1) draw only from `t` (seconds in the shot): no useFrame, no Math.random, no Date.now,
// no state; same t → same picture. (2) build from <Solid kind=… color=… look={look} /> so toon/soft/flat shading and outlines
// follow the Look. (3) sit objects on y = 0 around their own origin.
import { registerProp, registerScene } from '../engine/core/registry';
import { Solid, Glow } from '../engine/stage/materials';
import { TextPlane } from '../engine/props/text';

// Example prop: a wind turbine whose blades turn with time.   { "type": "windTurbine", "pos": [3,0,-4], "speed": 1.5 }
registerProp('windTurbine', ({ p, t, look }) => (
  <group>
    <Solid kind="cyl" args={[0.08, 0.16, 3.4, 12]} color="#eef1f6" look={look} pos={[0, 1.7, 0]} />
    <Solid kind="sphere" args={[0.16, 14, 10]} color="#eef1f6" look={look} pos={[0, 3.45, 0.1]} />
    <group position={[0, 3.45, 0.2]} rotation={[0, 0, -t * (p.speed ?? 1.2)]}>
      {[0, 1, 2].map((i) => <group key={i} rotation={[0, 0, (i * Math.PI * 2) / 3]}><Solid kind="rbox" args={[0.12, 1.5, 0.03, 0.01]} color="#ffffff" look={look} pos={[0, 0.8, 0]} /></group>)}
    </group>
  </group>
));

// Example custom scene: a full-shot special you design from scratch.   "custom": "bigNumber", "customProps": { "text": "42" }
registerScene('bigNumber', ({ t, look, data }) => (
  <group position={[0, 1.6, 0]} scale={0.8 + Math.min(1, t / 0.6) * 0.2}>
    <TextPlane text={String(data.text ?? '42')} w={5} h={2.4} weight={900} color={look.accent} />
    <Glow color={look.accent} size={9} opacity={0.25} pos={[0, 0, -0.3]} />
  </group>
));
