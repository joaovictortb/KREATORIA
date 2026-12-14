// Off-screen framing check: projects every character through each shot's real camera path and reports problems BEFORE you render.
//   npm run check     (no browser, no GPU: pure maths on the same camera rigs the renderer uses)
import * as THREE from 'three';
import { load } from './shared';
import { evalCamera, resolveTarget } from '../src/engine/stage/rigs';
import { evalAnim } from '../src/engine/core/math';

const { compiled } = load();
const aspect = compiled.width / compiled.height;
const out: string[] = []; let issues = 0;
const note = (s: string) => { out.push('  ' + s); issues++; };
const proj = (cam: THREE.PerspectiveCamera, p: [number, number, number]) => { const v = new THREE.Vector3(...p).project(cam); return { x: v.x, y: v.y, z: v.z }; };

for (const s of compiled.shots) {
  out.push(`${s.id.padEnd(12)} ${s.start.toFixed(1).padStart(6)}–${s.end.toFixed(1).padEnd(6)} (${s.dur.toFixed(1)} s)  ${s.camera?.rig || 'static'}`);
  const samples = [0.02, 0.25, 0.5, 0.75, 0.98].map((k) => k * s.dur);
  const cast = (s.cast || []) as any[];
  for (const c of cast) {
    const id = c.id || c.preset || 'cast'; let off = 0, tiny = 0, big = 0, capHit = 0, behind = 0;
    for (const t of samples) {
      if (c.from != null && t < c.from) continue; if (c.until != null && t > c.until) continue;
      const cs = evalCamera(s, t), cam = new THREE.PerspectiveCamera(cs.fov, aspect, 0.1, 400);
      cam.position.set(...cs.pos); cam.up.set(0, 1, 0); cam.lookAt(new THREE.Vector3(...cs.look)); if (cs.roll) cam.rotateZ(cs.roll); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      const x = evalAnim(c, t, s.timeScale ?? 1), sc = (c.height ?? 1.8) / 1.8 * (x.scale[1] || 1);
      const head = proj(cam, [x.pos[0], x.pos[1] + 1.6 * sc, x.pos[2]]), feet = proj(cam, [x.pos[0], x.pos[1], x.pos[2]]), chest = proj(cam, [x.pos[0], x.pos[1] + 1.1 * sc, x.pos[2]]);
      if (head.z > 1 || chest.z > 1) { behind++; continue; }
      if (Math.abs(head.x) > 0.97 || head.y > 0.98 || head.y < -0.9) off++;
      const h = Math.abs(head.y - feet.y) / 2;                       // fraction of frame height
      if (feet.y > -0.9 && h < 0.1) tiny++;                           // whole body visible but very small
      if (h > 1.9) big++;
      if (head.y < -0.58 && head.y > -1) capHit++;                    // face sits in the caption zone
    }
    if (behind) note(`${id}: behind the camera in ${behind}/5 samples`);
    if (off) note(`${id}: head leaves the frame in ${off}/5 samples. Move the camera target/pos or the character.`);
    if (capHit) note(`${id}: head sits in the bottom caption zone in ${capHit}/5 samples. Raise the camera target or lower the framing.`);
    if (tiny && (s.focus === c.id || cast.length === 1)) note(`${id}: very small in frame (under 10% of frame height) in ${tiny}/5 samples. Push in (smaller camera distance).`);
    if (big) note(`${id}: extreme close-up in ${big}/5 samples (fills >190% of frame height).`);
  }
  // camera inside a prop?
  for (const t of samples) { const cs = evalCamera(s, t); for (const p of (s.props || []) as any[]) { const x = evalAnim(p, t, s.timeScale ?? 1), r = 0.6 * (x.scale[0] || 1) * (p.r ?? (p.w ?? 1) / 2); const d = Math.hypot(cs.pos[0] - x.pos[0], cs.pos[1] - (x.pos[1] + 0.5), cs.pos[2] - x.pos[2]); if (d < Math.min(0.9, r)) { note(`camera passes through prop "${p.id || p.type}" at ${t.toFixed(1)} s`); break; } } }
  if (cast.length === 0 && !s.focus && !(s.props || []).length && !s.custom) note('nothing to look at (no cast/props)');
}
console.log(out.join('\n'));
console.log(issues ? `\nFRAME CHECK: ${issues} thing(s) to look at (they are warnings; confirm with stills)` : '\nFRAME CHECK OK: every character stays in frame');
