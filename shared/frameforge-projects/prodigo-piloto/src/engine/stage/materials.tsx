// Materials + the primitive every prop is built from (`Solid`): geometry + look-aware material + optional ink outline.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import type { Look, V3 } from '../core/types';

let grad: THREE.DataTexture | null = null;
const toonGradient = () => {
  if (!grad) { grad = new THREE.DataTexture(new Uint8Array([85, 150, 215, 255]), 4, 1, THREE.RedFormat); grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true; }
  return grad;
};

export interface MatOpts { emissive?: string; glow?: number; rough?: number; metal?: number; opacity?: number; glass?: boolean; double?: boolean; shading?: Look['shading']; }
const mats = new Map<string, THREE.Material>();
export function material(color: string, look: Look, o: MatOpts = {}): THREE.Material {
  const shading = o.shading || look.shading;
  const key = [color, shading, o.emissive, o.glow, o.rough, o.metal, o.opacity, o.glass, o.double].join('|');
  const hit = mats.get(key); if (hit) return hit;
  const common: any = { color, side: o.double ? THREE.DoubleSide : THREE.FrontSide };
  if (o.opacity != null && o.opacity < 1) { common.transparent = true; common.opacity = o.opacity; common.depthWrite = false; }
  let m: THREE.Material;
  if (o.glass) m = new THREE.MeshStandardMaterial({ ...common, transparent: true, opacity: o.opacity ?? 0.28, roughness: 0.08, metalness: 0.1, depthWrite: false, side: THREE.DoubleSide });
  else if (shading === 'flat') m = new THREE.MeshBasicMaterial(common);
  else if (o.metal || shading === 'soft') {
    // metals have no scene to reflect, so they are self-lit a little (emissive tint) to read as polished gold/steel instead of dark brown
    const metal = o.metal ? Math.min(o.metal, 0.4) : 0;
    m = new THREE.MeshStandardMaterial({ ...common, roughness: o.rough ?? (o.metal ? 0.38 : 0.7), metalness: metal, emissive: o.emissive ?? (o.metal ? color : '#000000'), emissiveIntensity: o.emissive ? (o.glow ?? 1) : o.metal ? 0.38 : 1 });
  }
  else m = new THREE.MeshToonMaterial({ ...common, gradientMap: toonGradient(), emissive: o.emissive ?? '#000000', emissiveIntensity: o.glow ?? 1 });
  mats.set(key, m); return m;
}
const inkMats = new Map<string, THREE.MeshBasicMaterial>();
const inkMat = (c: string) => { let m = inkMats.get(c); if (!m) { m = new THREE.MeshBasicMaterial({ color: c, side: THREE.BackSide }); inkMats.set(c, m); } return m; };

export type Kind = 'sphere' | 'box' | 'rbox' | 'cyl' | 'cone' | 'capsule' | 'torus' | 'plane' | 'circle' | 'ring' | 'dodeca' | 'icosa' | 'octa';
const geos = new Map<string, THREE.BufferGeometry>();
export function geometry(kind: Kind, a: number[] = []): THREE.BufferGeometry {
  const key = kind + ':' + a.join(',');
  const hit = geos.get(key); if (hit) return hit;
  let g: THREE.BufferGeometry;
  switch (kind) {
    case 'sphere': g = new THREE.SphereGeometry(a[0] ?? 0.5, a[1] ?? 32, a[2] ?? 24); break;
    case 'box': g = new THREE.BoxGeometry(a[0] ?? 1, a[1] ?? 1, a[2] ?? 1); break;
    case 'rbox': g = new RoundedBoxGeometry(a[0] ?? 1, a[1] ?? 1, a[2] ?? 1, 4, a[3] ?? 0.08); break;
    case 'cyl': g = new THREE.CylinderGeometry(a[0] ?? 0.5, a[1] ?? a[0] ?? 0.5, a[2] ?? 1, a[3] ?? 32, 1); break;
    case 'cone': g = new THREE.ConeGeometry(a[0] ?? 0.5, a[1] ?? 1, a[2] ?? 32); break;
    case 'capsule': g = new THREE.CapsuleGeometry(a[0] ?? 0.25, a[1] ?? 0.5, 8, a[2] ?? 20); break;
    case 'torus': g = new THREE.TorusGeometry(a[0] ?? 0.5, a[1] ?? 0.1, 16, a[2] ?? 48, a[3] ?? Math.PI * 2); break;
    case 'plane': g = new THREE.PlaneGeometry(a[0] ?? 1, a[1] ?? 1); break;
    case 'circle': g = new THREE.CircleGeometry(a[0] ?? 0.5, a[1] ?? 40); break;
    case 'ring': g = new THREE.RingGeometry(a[0] ?? 0.4, a[1] ?? 0.5, a[2] ?? 48); break;
    case 'dodeca': g = new THREE.DodecahedronGeometry(a[0] ?? 0.5, a[1] ?? 0); break;
    case 'icosa': g = new THREE.IcosahedronGeometry(a[0] ?? 0.5, a[1] ?? 1); break;
    case 'octa': g = new THREE.OctahedronGeometry(a[0] ?? 0.5, a[1] ?? 0); break;
  }
  geos.set(key, g); return g;
}

export interface SolidProps {
  kind: Kind; args?: number[]; color: string; look: Look; pos?: V3; rot?: V3; scale?: V3 | number;
  outline?: boolean; opts?: MatOpts; shadow?: boolean; children?: any;
}
/** One mesh: shape + toon/soft/flat material from the Look + an inverted-hull ink outline when the Look has one. */
export function Solid({ kind, args, color, look, pos, rot, scale, outline = true, opts, shadow = true, children }: SolidProps) {
  const g = geometry(kind, args), m = material(color, look, opts);
  const sc: V3 | undefined = typeof scale === 'number' ? [scale, scale, scale] : scale;
  const showOutline = outline && look.outline && kind !== 'plane' && kind !== 'circle' && kind !== 'ring' && !(opts?.glass) && !(opts?.opacity != null && opts.opacity < 1);
  const k = 1 + (look.outline?.width ?? 0.02) * 2.2;
  return (
    <group position={pos} rotation={rot} scale={sc}>
      <mesh geometry={g} material={m} castShadow={shadow} receiveShadow dispose={null} />
      {showOutline && <mesh geometry={g} material={inkMat(look.outline!.color)} scale={[k, k, k]} dispose={null} />}
      {children}
    </group>
  );
}

// soft additive glow (billboard sprite with a radial gradient), used for lamps, magic, eyes, screens, sparks
let glowTex: THREE.CanvasTexture | null = null;
const glowTexture = () => {
  if (glowTex) return glowTex;
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); glowTex = new THREE.CanvasTexture(c); return glowTex;
};
const glowMats = new Map<string, THREE.SpriteMaterial>();
export function Glow({ color = '#ffb36b', size = 2, opacity = 0.6, pos, blend = 'add' }: { color?: string; size?: number; opacity?: number; pos?: V3; blend?: 'add' | 'normal' }) {
  const key = color + opacity + blend; let m = glowMats.get(key);
  if (!m) { m = new THREE.SpriteMaterial({ map: glowTexture(), color, transparent: true, opacity, blending: blend === 'add' ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: false, fog: false }); glowMats.set(key, m); }
  return <sprite position={pos} scale={[size, size, 1]} material={m} />;
}
