// Shared environment building blocks: sky dome, ground, stars, windows of light, trees...
import * as THREE from 'three';
import type { Look, V3 } from '../core/types';
import { rnd, TAU } from '../core/math';
import { Solid, Glow, material } from '../stage/materials';

const domes = new Map<string, THREE.Mesh['geometry']>();
const domeMats = new Map<string, THREE.MeshBasicMaterial>();
export function SkyDome({ top, bottom, radius = 160, tilt = 0 }: { top: string; bottom: string; radius?: number; tilt?: number }) {
  const key = top + bottom;
  let geo = domes.get(key) as THREE.SphereGeometry | undefined;
  if (!geo) {
    geo = new THREE.SphereGeometry(1, 48, 32); const c = new Float32Array(geo.attributes.position.count * 3), a = new THREE.Color(top), b = new THREE.Color(bottom), m = new THREE.Color();
    for (let i = 0; i < geo.attributes.position.count; i++) { const y = geo.attributes.position.getY(i); const k = Math.pow(Math.max(0, Math.min(1, (y + 0.15) / 1.0)), 0.7); m.copy(b).lerp(a, k); c.set([m.r, m.g, m.b], i * 3); }
    geo.setAttribute('color', new THREE.BufferAttribute(c, 3)); domes.set(key, geo);
  }
  let mat = domeMats.get('m'); if (!mat) { mat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false }); domeMats.set('m', mat); }
  return <mesh geometry={geo} material={mat} scale={radius} renderOrder={-10} rotation={[tilt, 0, 0]} dispose={null} />;
}
export function Ground({ color, size = 140, y = 0, look, shadowOnly = false }: { color: string; size?: number; y?: number; look: Look; shadowOnly?: boolean }) {
  return <mesh position={[0, y, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow material={material(color, look, { shading: look.shading === 'flat' ? 'flat' : 'soft', rough: 0.95 })} dispose={null}><circleGeometry args={[size, 64]} /></mesh>;
}
export function Stars({ count = 300, radius = 120, size = 0.5, seed = 1, color = '#ffffff' }: { count?: number; radius?: number; size?: number; seed?: number; color?: string }) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) { const u = rnd(i * 3 + seed) * TAU, v = Math.acos(2 * rnd(i * 5 + seed + 7) - 1) , r = radius * (0.8 + 0.2 * rnd(i + seed)); p.set([r * Math.sin(v) * Math.cos(u), Math.abs(r * Math.cos(v)) * 0.9 + 4, r * Math.sin(v) * Math.sin(u)], i * 3); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  return <points geometry={g} dispose={null}><pointsMaterial color={color} size={size} sizeAttenuation fog={false} transparent opacity={0.9} /></points>;
}
export function Tree({ pos, s = 1, look, color, trunk = '#6b4a2f', kind = 'round' }: { pos: V3; s?: number; look: Look; color: string; trunk?: string; kind?: 'round' | 'pine' }) {
  return (
    <group position={pos} scale={s}>
      <Solid kind="cyl" args={[0.12, 0.17, 1.2, 10]} color={trunk} look={look} pos={[0, 0.6, 0]} />
      {kind === 'pine' ? <>{[0, 1, 2].map((i) => <Solid key={i} kind="cone" args={[0.8 - i * 0.2, 1.1, 10]} color={color} look={look} pos={[0, 1.4 + i * 0.7, 0]} />)}</> :
        <><Solid kind="icosa" args={[0.9, 1]} color={color} look={look} pos={[0, 1.9, 0]} /><Solid kind="icosa" args={[0.6, 1]} color={color} look={look} pos={[0.5, 1.5, 0.2]} /><Solid kind="icosa" args={[0.55, 1]} color={color} look={look} pos={[-0.45, 1.6, -0.15]} /></>}
    </group>
  );
}
export { Glow };
