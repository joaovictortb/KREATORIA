// Environments: `env: { type, ...options }` in a shot. Every env takes its colours from the shot's Look, so one env serves every niche.
// studio · room · street · city · landscape · space · void · tunnel · ancient · ocean · lab
import * as THREE from 'three';
import { registerEnv } from '../core/registry';
import { rnd, TAU, lerp } from '../core/math';
import { darken, lighten, mixHex } from '../core/color';
import { Solid, Glow, material } from '../stage/materials';
import { Ground, SkyDome, Stars, Tree } from './common';
import { towerMaterial } from './common2';

// ── studio: a clean stage. options: floor, skyTop, skyBottom, wall (colour: adds a back wall), grid (true: ground grid)
registerEnv('studio', ({ e, look }) => (
  <>
    <SkyDome top={e.skyTop || look.sky[0]} bottom={e.skyBottom || look.sky[1]} />
    <Ground color={e.floor || look.ground} look={look} />
    {e.halo !== false && <Glow color={e.haloColor || look.accent2} size={e.haloSize ?? 18} opacity={e.haloOpacity ?? 0.16} pos={[0, 2.2, e.wall ? (e.wallZ ?? -8) + 0.6 : -6]} />}
    {e.wall && <Solid kind="box" args={[40, 14, 0.4]} color={typeof e.wall === 'string' ? e.wall : darken(look.ground, 0.1)} look={look} pos={[0, 7, e.wallZ ?? -8]} outline={false} />}
    {e.grid && <gridHelper args={[120, 120, look.accent, darken(look.accent, 0.6)]} position={[0, 0.01, 0]} />}
  </>
));

// ── room: back wall + left wall + floor + window + baseboard + rug + shelf. options: wall, floor, time ('night'|'day'), window (default true), rug, lamp
registerEnv('room', ({ e, look, t }) => {
  const night = (e.time ?? 'night') === 'night', wall = e.wall || mixHex(look.hemi.ground, look.paper, 0.18), floor = e.floor || look.palette.wood || '#7a5a3a';
  const paneCol = night ? '#1a2250' : '#bfe6ff', W = e.width ?? 16;
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Solid kind="box" args={[W, 6.4, 0.3]} color={wall} look={look} pos={[0, 3.2, -4.6]} outline={false} />
      <Solid kind="box" args={[0.3, 6.4, 14]} color={darken(wall, 0.12)} look={look} pos={[-W / 2, 3.2, 2]} outline={false} />
      <Solid kind="box" args={[0.3, 6.4, 14]} color={darken(wall, 0.12)} look={look} pos={[W / 2, 3.2, 2]} outline={false} />
      <Solid kind="box" args={[W, 0.3, 14]} color={floor} look={look} pos={[0, -0.15, 2]} outline={false} />
      <Solid kind="box" args={[W, 0.32, 0.1]} color={darken(wall, 0.35)} look={look} pos={[0, 0.16, -4.42]} outline={false} />
      {e.window !== false && <group position={[e.windowX ?? 3.2, 3.1, -4.42]}>
        <Solid kind="box" args={[3.3, 2.7, 0.12]} color={darken(wall, 0.5)} look={look} outline={false} />
        <mesh position={[0, 0, 0.07]}><planeGeometry args={[3.0, 2.4]} /><meshBasicMaterial color={paneCol} /></mesh>
        <Solid kind="box" args={[0.08, 2.4, 0.1]} color={darken(wall, 0.5)} look={look} pos={[0, 0, 0.1]} outline={false} /><Solid kind="box" args={[3.0, 0.08, 0.1]} color={darken(wall, 0.5)} look={look} pos={[0, 0, 0.1]} outline={false} />
        {night && <><Glow color="#cfe0ff" size={1.4} opacity={0.8} pos={[0.7, 0.5, 0.2]} /><Solid kind="sphere" args={[0.2, 20, 14]} color="#f4f1e6" look={look} pos={[0.7, 0.5, 0.16]} outline={false} opts={{ shading: 'flat' }} /></>}
        {!night && <Glow color="#fff3d0" size={7} opacity={0.35} pos={[0, 0, 0.4]} />}
      </group>}
      {e.rug !== false && <Solid kind="cyl" args={[2.6, 2.6, 0.04, 48]} color={e.rugColor || mixHex(look.hemi.ground, look.accent2, 0.38)} look={look} pos={[0, 0.02, 0.6]} outline={false} />}
      {e.shelf !== false && <group position={[-4.8, 0, -4.2]}>{[1.0, 1.9, 2.8].map((y, r) => <group key={r}><Solid kind="box" args={[3.2, 0.1, 0.6]} color={darken(floor, 0.2)} look={look} pos={[0, y, 0]} outline={false} />{[0, 1, 2, 3, 4, 5].map((i) => <Solid key={i} kind="rbox" args={[0.2, 0.55 + rnd(i + r * 9) * 0.25, 0.4, 0.03]} color={[look.accent, look.accent2, look.palette.red || '#c0392b', look.palette.teal || '#2fa4a0', look.paper][Math.floor(rnd(i * 3 + r) * 5)]} look={look} pos={[-1.3 + i * 0.4, y + 0.32, 0]} outline={false} />)}</group>)}</group>}
      {(e.lamp ?? true) && <pointLight position={[e.lampX ?? -2.5, 3.2, 0.5]} color={night ? look.key.color : '#fff4dc'} intensity={night ? 14 : 6} distance={14} decay={2} />}
    </>
  );
});

// ── street: a canyon of lit buildings with lamp posts. options: time, lamps, length
registerEnv('street', ({ e, look }) => {
  const n = e.count ?? 14, night = (e.time ?? 'night') === 'night';
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Ground color={mixHex(look.ground, '#000000', 0.15)} look={look} />
      <Solid kind="box" args={[7, 0.04, 140]} color={mixHex(look.ground, '#000000', 0.35)} look={look} pos={[0, 0.02, -50]} outline={false} />
      {[-1, 1].map((s) => <Solid key={'w' + s} kind="box" args={[2.2, 0.2, 140]} color={lighten(look.ground, 0.12)} look={look} pos={[s * 4.6, 0.1, -50]} outline={false} />)}
      {Array.from({ length: n }).map((_, i) => [-1, 1].map((s) => {
        const h = 5 + rnd(i * 3 + s) * 9, w = 4.5 + rnd(i + s * 9) * 2, z = 4 - i * 6.5, col = mixHex(look.hemi.ground, look.paper, 0.15 + rnd(i * 7 + s) * 0.25);
        return <mesh key={`${i}${s}`} position={[s * (5.7 + w / 2), h / 2, z]} material={towerMaterial(col, night ? look.key.color : '#9fc8ff', i * 2 + (s > 0 ? 1 : 0), night ? 0.5 : 0.2)} castShadow receiveShadow dispose={null}><boxGeometry args={[w, h, 5.6]} /></mesh>;
      }))}
      {(e.lamps ?? true) && Array.from({ length: 6 }).map((_, i) => [-1, 1].map((s) => <group key={`l${i}${s}`} position={[s * 3.8, 0, 2 - i * 9]}><Solid kind="cyl" args={[0.05, 0.07, 3.6, 8]} color="#1b1b24" look={look} pos={[0, 1.8, 0]} outline={false} /><Solid kind="sphere" args={[0.2, 14, 10]} color={look.key.color} look={look} pos={[0, 3.7, 0]} outline={false} opts={{ emissive: look.key.color, glow: 2, shading: 'flat' }} /><Glow color={look.key.color} size={night ? 3.2 : 1.2} opacity={night ? 0.7 : 0.25} pos={[0, 3.7, 0]} /></group>))}
    </>
  );
});

// ── city: a skyline of towers behind a plaza. options: density, height, time, rows
registerEnv('city', ({ e, look }) => {
  const n = e.count ?? 46, night = (e.time ?? 'night') === 'night';
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Ground color={mixHex(look.ground, '#000000', 0.1)} look={look} />
      {Array.from({ length: n }).map((_, i) => {
        const row = Math.floor(i / 14), x = ((i % 14) - 6.5) * 4.2 + (rnd(i) - 0.5) * 2, z = -16 - row * 12 - rnd(i + 3) * 5, h = (6 + rnd(i * 5) * 22) * (e.height ?? 1) * (1 + row * 0.35), w = 2.4 + rnd(i * 9) * 2;
        return <mesh key={i} position={[x, h / 2, z]} material={towerMaterial(mixHex(look.hemi.ground, look.paper, 0.1 + rnd(i * 2) * 0.2), night ? look.accent : '#a8d0ff', i, night ? (e.density ?? 0.5) : 0.2)} castShadow dispose={null}><boxGeometry args={[w, h, w]} /></mesh>;
      })}
      <Glow color={look.accent2} size={60} opacity={0.18} pos={[0, 10, -70]} />
    </>
  );
});

// ── landscape: ground, rolling hills, trees, mountains, clouds, sun. options: trees, mountains, snow
registerEnv('landscape', ({ e, look, t }) => {
  const grass = e.ground || look.palette.olive || mixHex(look.ground, '#6fae5a', 0.55);
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Ground color={grass} look={look} />
      {Array.from({ length: 7 }).map((_, i) => <mesh key={'h' + i} position={[-60 + i * 22 + rnd(i) * 8, -3, -45 - rnd(i + 4) * 30]} scale={[22 + rnd(i * 3) * 14, 7 + rnd(i * 7) * 6, 16]} material={material(mixHex(grass, look.hemi.sky, 0.25 + rnd(i) * 0.2), look, { shading: 'soft' })} receiveShadow dispose={null}><sphereGeometry args={[1, 24, 16]} /></mesh>)}
      {(e.mountains ?? true) && Array.from({ length: 6 }).map((_, i) => <group key={'m' + i} position={[-70 + i * 26, 0, -110 - rnd(i) * 20]}><Solid kind="cone" args={[18 + rnd(i * 4) * 10, 26 + rnd(i * 8) * 18, 6]} color={mixHex(look.hemi.sky, look.ground, 0.4)} look={look} pos={[0, 15, 0]} outline={false} />{(e.snow ?? true) && <Solid kind="cone" args={[6.2, 9, 6]} color="#f4f8ff" look={look} pos={[0, 26 + rnd(i * 8) * 18 - 4, 0]} outline={false} />}</group>)}
      {Array.from({ length: e.trees ?? 26 }).map((_, i) => { const x = (rnd(i * 3) - 0.5) * 60, z = -6 - rnd(i * 5) * 40; if (Math.abs(x) < 3.5 && z > -14) return null; return <Tree key={'t' + i} pos={[x, 0, z]} s={0.8 + rnd(i) * 0.9} look={look} color={mixHex('#3f8f4a', look.hemi.sky, 0.15 + rnd(i * 2) * 0.2)} kind={rnd(i * 6) > 0.7 ? 'pine' : 'round'} />; })}
      {Array.from({ length: 6 }).map((_, i) => <group key={'c' + i} position={[((i * 23 + t * 0.6) % 120) - 60, 16 + rnd(i) * 6, -50 - rnd(i * 3) * 30]}>{[0, 1, 2].map((k) => <Solid key={k} kind="sphere" args={[2.4 - k * 0.3, 16, 12]} color="#ffffff" look={look} pos={[k * 2.2, 0, 0]} outline={false} opts={{ shading: 'soft', opacity: 0.92 }} />)}</group>)}
      <Glow color={look.key.color} size={34} opacity={0.5} pos={[-look.key.dir[0] * 9, look.key.dir[1] * 6 + 12, -90]} />
    </>
  );
});

// ── space: stars, a distant sun glow, planets, drifting rocks. options: planet (colour), rocks, nebula
registerEnv('space', ({ e, look, t }) => (
  <>
    <color attach="background" args={['#02030a']} />
    <SkyDome top="#02030a" bottom={e.nebula || look.sky[1]} />
    <Stars count={500} size={0.55} /><Stars count={200} size={0.9} seed={5} color="#bfd4ff" />
    <Glow color={look.accent} size={90} opacity={0.5} pos={[40, 14, -90]} />
    {(e.planet ?? true) && <group position={[-22, 6, -60]}><Solid kind="sphere" args={[12, 48, 32]} color={typeof e.planet === 'string' ? e.planet : look.accent2} look={look} outline={false} opts={{ shading: 'soft', rough: 0.9 }} /><Solid kind="sphere" args={[12.5, 32, 24]} color="#ffffff" look={look} outline={false} opts={{ shading: 'soft', opacity: 0.08 }} shadow={false} /></group>}
    {Array.from({ length: e.rocks ?? 14 }).map((_, i) => <group key={i} position={[(rnd(i * 3) - 0.5) * 40, (rnd(i * 5) - 0.3) * 14, -8 - rnd(i * 7) * 40]} rotation={[t * 0.2 * rnd(i), t * 0.15 + i, 0]}><Solid kind="dodeca" args={[0.5 + rnd(i * 9) * 1.1, 0]} color="#8a8aa0" look={look} /></group>)}
  </>
));

// ── void: dark stage with a faint grid. for diagrams, UI-style explainers, "nothing" moments. options: grid, color
registerEnv('void', ({ e, look }) => (
  <>
    <color attach="background" args={[e.color || '#04050e']} />
    <SkyDome top={e.color || '#04050e'} bottom={e.horizon || look.sky[0]} />
    <Ground color={e.floor || '#070a18'} look={look} />
    {e.grid !== false && <gridHelper args={[140, 140, look.accent2, darken(look.accent2, 0.7)]} position={[0, 0.01, 0]} />}
    {e.stars && <Stars count={200} />}
  </>
));

// ── tunnel: an organic tube you travel through (blood vessel, intestine, wormhole). options: radius, speed, tint, cells
registerEnv('tunnel', ({ e, look, t }) => {
  const r = e.radius ?? 3.4, wall = e.tint || look.palette.organ || look.accent, sp = e.speed ?? 3;
  return (
    <>
      <color attach="background" args={[darken(wall, 0.7)]} />
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 1.2, -30]} material={material(darken(wall, 0.15), look, { shading: 'soft', rough: 0.55, double: true })} dispose={null}><cylinderGeometry args={[r, r, 90, 40, 1, true]} /></mesh>
      {Array.from({ length: 18 }).map((_, i) => { const z = -((i * 5 + t * sp) % 90) + 10; return <mesh key={i} position={[0, 1.2, z]} material={material(lighten(wall, 0.12), look, { shading: 'soft', rough: 0.5 })} dispose={null}><torusGeometry args={[r - 0.05, 0.22, 10, 36]} /></mesh>; })}
      {Array.from({ length: e.cells ?? 26 }).map((_, i) => { const a = rnd(i * 3) * TAU, rr = rnd(i * 5) * (r - 0.8), z = -(((rnd(i * 7) * 70) + t * sp * 1.4) % 70) + 6; return <group key={'c' + i} position={[Math.cos(a) * rr, 1.2 + Math.sin(a) * rr, z]} rotation={[t * 0.8 + i, t * 0.5, 0]}><Solid kind="torus" args={[0.34, 0.15, 12, 24]} color={look.palette.blood || '#b8283a'} look={look} scale={[1, 1, 0.6]} opts={{ shading: 'soft' }} outline={false} /></group>; })}
      <pointLight position={[0, 1.2, 2]} color={look.key.color} intensity={20} distance={30} />
      <Glow color={look.accent} size={22} opacity={0.35} pos={[0, 1.2, -50]} />
    </>
  );
});

// ── ancient: desert, dunes, pyramids, columns, low sun. options: pyramids, columns
registerEnv('ancient', ({ e, look }) => {
  const sand = e.sand || look.palette.sand || '#d9b777', stone = look.palette.stone || '#b7a58c';
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Ground color={sand} look={look} />
      {Array.from({ length: 8 }).map((_, i) => <mesh key={'d' + i} position={[-70 + i * 20, -2.5, -40 - rnd(i) * 40]} scale={[18 + rnd(i * 2) * 10, 5 + rnd(i * 3) * 4, 14]} material={material(mixHex(sand, '#ffffff', rnd(i) * 0.12), look, { shading: 'soft' })} dispose={null}><sphereGeometry args={[1, 20, 12]} /></mesh>)}
      {(e.pyramids ?? 3) > 0 && Array.from({ length: e.pyramids ?? 3 }).map((_, i) => <group key={'p' + i} position={[-16 + i * 17, 0, -60 - i * 6]} rotation={[0, Math.PI / 4, 0]}><Solid kind="cone" args={[11 - i * 1.6, 12 - i * 2, 4]} color={mixHex(sand, stone, 0.35)} look={look} pos={[0, (12 - i * 2) / 2, 0]} /></group>)}
      {(e.columns ?? 6) > 0 && Array.from({ length: e.columns ?? 6 }).map((_, i) => <group key={'c' + i} position={[-9 + i * 3.6, 0, -14 - (i % 2) * 0.4]}><Solid kind="cyl" args={[0.5, 0.58, 5.2, 18]} color={lighten(stone, 0.25)} look={look} pos={[0, 2.6, 0]} /><Solid kind="box" args={[1.4, 0.35, 1.4]} color={lighten(stone, 0.2)} look={look} pos={[0, 5.35, 0]} /><Solid kind="box" args={[1.3, 0.3, 1.3]} color={lighten(stone, 0.2)} look={look} pos={[0, 0.15, 0]} /></group>)}
      <Glow color={look.key.color} size={40} opacity={0.55} pos={[-look.key.dir[0] * 9, 10, -100]} />
    </>
  );
});

// ── ocean: water surface with sky, or underwater (underwater: true) with light shafts and a sandy floor. options: underwater
registerEnv('ocean', ({ e, look, t }) => {
  if (e.underwater) return (
    <>
      <color attach="background" args={[look.sky[1]]} />
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <Ground color={look.palette.sand || '#e8d6a0'} look={look} y={-0.05} />
      {Array.from({ length: 9 }).map((_, i) => <mesh key={'s' + i} position={[(rnd(i) - 0.5) * 30 + Math.sin(t * 0.3 + i) * 0.4, 7, -6 - rnd(i * 3) * 24]} rotation={[0, 0, (rnd(i * 5) - 0.5) * 0.4]} material={new THREE.MeshBasicMaterial({ color: look.key.color, transparent: true, opacity: 0.06, blending: THREE.AdditiveBlending, depthWrite: false, fog: false })} dispose={null}><cylinderGeometry args={[0.2, 2.4, 14, 14, 1, true]} /></mesh>)}
      {Array.from({ length: 22 }).map((_, i) => <group key={'k' + i} position={[(rnd(i * 3) - 0.5) * 34, 0, -2 - rnd(i * 5) * 22]} rotation={[0, 0, Math.sin(t * 0.9 + i) * 0.06]}><Solid kind="capsule" args={[0.12, 1.6 + rnd(i) * 2.2]} color={look.palette.kelp || '#3fbf7f'} look={look} pos={[0, 1.4, 0]} outline={false} /></group>)}
      {Array.from({ length: 5 }).map((_, i) => <Solid key={'r' + i} kind="dodeca" args={[0.8 + rnd(i) * 1.2, 0]} color={mixHex(look.ground, '#6a7a8a', 0.4)} look={look} pos={[(rnd(i * 4) - 0.5) * 24, 0.5, -4 - rnd(i * 6) * 18]} />)}
    </>
  );
  return (
    <>
      <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.2, 0]} material={material(e.water || mixHex(look.ground, look.hemi.sky, 0.38), look, { shading: 'soft', rough: 0.2 })} receiveShadow dispose={null}><circleGeometry args={[160, 64]} /></mesh>
      {Array.from({ length: 28 }).map((_, i) => <mesh key={i} position={[(rnd(i * 3) - 0.5) * 60, -0.12 + Math.sin(t * 1.4 + i) * 0.05, -3 - rnd(i * 5) * 50]} rotation={[-Math.PI / 2, 0, 0]} material={new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.16, depthWrite: false })} dispose={null}><ringGeometry args={[0.6, 0.7, 24]} /></mesh>)}
      <Glow color={look.key.color} size={30} opacity={0.5} pos={[-look.key.dir[0] * 9, 8, -90]} />
    </>
  );
});

// ── lab: tiled floor, white wall with a window, long bench. options: wall, floor
registerEnv('lab', ({ e, look }) => (
  <>
    <SkyDome top={look.sky[0]} bottom={look.sky[1]} />
    <Solid kind="box" args={[18, 6.4, 0.3]} color={e.wall || lighten(look.hemi.ground, 0.6)} look={look} pos={[0, 3.2, -5]} outline={false} />
    <Solid kind="box" args={[18, 0.3, 14]} color={e.floor || '#e9eef2'} look={look} pos={[0, -0.15, 1.5]} outline={false} />
    {Array.from({ length: 9 }).map((_, i) => <Solid key={i} kind="box" args={[0.03, 0.02, 14]} color={darken('#e9eef2', 0.12)} look={look} pos={[-8 + i * 2, 0.01, 1.5]} outline={false} />)}
    <Solid kind="box" args={[9, 0.12, 1.3]} color={look.palette.navy || '#1c3d5a'} look={look} pos={[0, 1.05, -3.8]} /><Solid kind="box" args={[9, 1.0, 1.2]} color={lighten(look.palette.navy || '#1c3d5a', 0.2)} look={look} pos={[0, 0.5, -3.8]} />
    <group position={[-5.4, 3.1, -4.82]}><Solid kind="box" args={[3.2, 2.5, 0.1]} color="#cfd8dd" look={look} outline={false} /><mesh position={[0, 0, 0.06]}><planeGeometry args={[2.9, 2.2]} /><meshBasicMaterial color="#d8f1ff" /></mesh></group>
    <pointLight position={[0, 5, 2]} color="#ffffff" intensity={18} distance={20} />
  </>
));
