// Text in the 3D world (canvas texture on a plane): signs, screens, chart labels, evidence notes.
import * as THREE from 'three';
import type { V3 } from '../core/types';

const cache = new Map<string, THREE.CanvasTexture>();
const fontReady = () => typeof document !== 'undefined' && (document.fonts as any)?.check?.('800 40px Inter');
export function textTexture(text: string, color: string, bg: string | null, aspect: number, weight = 800, align: CanvasTextAlign = 'center', radius = 0): THREE.CanvasTexture {
  const key = [text, color, bg, aspect.toFixed(2), weight, align, radius, fontReady()].join('|'); const hit = cache.get(key); if (hit) return hit;
  const H = 256, W = Math.round(H * aspect), c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d')!;
  if (bg) { g.fillStyle = bg; if (radius) { g.beginPath(); (g as any).roundRect(0, 0, W, H, radius * H); g.fill(); } else g.fillRect(0, 0, W, H); }
  const lines = String(text).split('\n'), fs = Math.min(H / (lines.length * 1.18), (W * 0.9) / Math.max(4, Math.max(...lines.map((l) => l.length)) * 0.62));
  g.font = `${weight} ${fs}px Inter, Arial, sans-serif`; g.textAlign = align; g.textBaseline = 'middle'; g.fillStyle = color;
  lines.forEach((l, i) => g.fillText(l, align === 'center' ? W / 2 : align === 'left' ? W * 0.06 : W * 0.94, H / 2 + (i - (lines.length - 1) / 2) * fs * 1.18));
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; cache.set(key, t); return t;
}
export function TextPlane({ text, w = 2, h = 0.6, color = '#ffffff', bg = null, pos, rot, weight = 800, align = 'center', radius = 0, bright = true }: { text: string; w?: number; h?: number; color?: string; bg?: string | null; pos?: V3; rot?: V3; weight?: number; align?: CanvasTextAlign; radius?: number; bright?: boolean }) {
  const map = textTexture(text, color, bg, w / h, weight, align, radius);
  return <mesh position={pos} rotation={rot} dispose={null}><planeGeometry args={[w, h]} /><meshBasicMaterial map={map} transparent toneMapped={!bright} side={THREE.DoubleSide} /></mesh>;
}
