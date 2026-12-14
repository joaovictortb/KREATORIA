// Procedural window-light texture for towers/buildings (canvas → emissive map). Cached per colour.
import * as THREE from 'three';
import { rnd } from '../core/math';
const cache = new Map<string, THREE.CanvasTexture>();
export function windowTexture(lit: string, seed = 1, density = 0.55, cols = 6, rows = 14): THREE.CanvasTexture {
  const key = `${lit}${seed}${density}${cols}${rows}`; const hit = cache.get(key); if (hit) return hit;
  const W = cols * 16, H = rows * 16, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d')!;
  g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) { const on = rnd(x * 13 + y * 7 + seed * 31) < density; g.fillStyle = on ? lit : '#06080f'; g.fillRect(x * 16 + 3, y * 16 + 3, 10, 10); }
  const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.magFilter = THREE.NearestFilter; tx.colorSpace = THREE.SRGBColorSpace; cache.set(key, tx); return tx;
}
const bm = new Map<string, THREE.MeshStandardMaterial>();
export function towerMaterial(body: string, lit: string, seed: number, density = 0.55) {
  const k = body + lit + seed + density; let m = bm.get(k);
  if (!m) { m = new THREE.MeshStandardMaterial({ color: body, roughness: 0.7, metalness: 0.1, emissive: '#ffffff', emissiveMap: windowTexture(lit, seed, density), emissiveIntensity: 1.1 }); bm.set(k, m); }
  return m;
}
