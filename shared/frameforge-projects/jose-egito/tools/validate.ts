// Validates the storyboard against the engine: every type, preset, pose, mood, look, camera rig and narration reference must exist.
//   npm run validate        (exit code 1 on errors; warnings don't fail)
import { load, suggest } from './shared';
import { ENVS, FX, PROPS, SCENES } from '../src/engine/core/registry';
import '../src/engine/index-registry';
import { PRESETS, POSES, MOODS } from '../src/engine/characters/presets';
import { lookNames } from '../src/engine/core/looks';
import { UI_TYPES } from '../src/engine/ui/Overlays';

const RIGS = ['static', 'push', 'pull', 'orbit', 'pan', 'crane', 'track', 'fly', 'whip', 'handheld', 'topdown', 'pov', 'dutch'];
const errors: string[] = [], warns: string[] = [];
const err = (m: string) => errors.push(m), warn = (m: string) => warns.push(m);
const check = (kind: string, name: string | undefined, table: Record<string, unknown> | string[], where: string) => {
  if (name == null) return; const opts = Array.isArray(table) ? table : Object.keys(table);
  if (!opts.includes(name)) err(`${where}: unknown ${kind} "${name}".${suggest(name, opts)}  (available: ${opts.join(', ')})`);
};

let compiled;
try { ({ compiled } = load()); } catch (e: any) { console.error('ERROR:', e.message); process.exit(1); }
const sb = compiled.storyboard;
check('look', sb.meta.look, lookNames(), 'meta.look');
for (const [id, c] of Object.entries(sb.cast || {})) { check('preset', c.preset, PRESETS, `cast.${id}`); }
const seen = new Set<string>();
for (const s of compiled.shots) {
  const w = `shot "${s.id}"`;
  if (seen.has(s.id)) err(`${w}: duplicate shot id`); seen.add(s.id);
  if (s.look) check('look', s.look, lookNames(), w);
  check('env', s.env?.type || 'studio', ENVS, `${w} env`);
  (s.props || []).forEach((p: any, i) => check('prop', p.type, PROPS, `${w} props[${i}]`));
  (s.fx || []).forEach((f: any, i) => check('fx', f.type, FX, `${w} fx[${i}]`));
  (s.ui || []).forEach((u: any, i) => check('ui', u.type, UI_TYPES, `${w} ui[${i}]`));
  if (s.custom) check('custom scene', s.custom, SCENES, w);
  (s.cast || []).forEach((c: any, i) => {
    const ww = `${w} cast[${i}] (${c.id || c.preset || '?'})`;
    if (c.preset) check('preset', c.preset, PRESETS, ww);
    if (typeof c.pose === 'string') check('pose', c.pose, POSES, ww);
    if (typeof c.mood === 'string') check('mood', c.mood, MOODS, ww);
    for (const k of c.anim?.keys || []) { if (k.mood) check('mood', k.mood, MOODS, `${ww} key`); if (k.pose) check('pose', k.pose, POSES, `${ww} key`); }
    if (!c.id) warn(`${ww}: no "id" (give every character an id so the camera and other shots can refer to it)`);
  });
  const rig = s.camera?.rig || (s.camera?.keys ? 'fly' : 'static'); check('camera rig', rig, RIGS, `${w} camera`);
  if (!s.camera) warn(`${w}: no camera (default static camera). Every shot should have a deliberate camera move.`);
  const ids = new Set([...(s.cast || []).map((c: any) => c.id), ...(s.props || []).map((p: any) => p.id)].filter(Boolean));
  const ref = (v: any, label: string) => { if (typeof v === 'string' && !ids.has(v.split('.')[0])) err(`${w} ${label}: "${v}" is not the id of any cast member or prop in this shot (ids here: ${[...ids].join(', ') || 'none'})`); };
  ref(s.camera?.target, 'camera.target'); ref(s.camera?.lookTo, 'camera.lookTo'); ref(s.focus, 'focus');
  (s.cast || []).forEach((c: any) => { if (c.lookAt && c.lookAt !== 'camera') ref(c.lookAt, 'cast.lookAt'); });
  if (s.dur < 1.2) warn(`${w}: only ${s.dur.toFixed(1)} s long (very fast cut)`);
  if (s.dur > 14) warn(`${w}: ${s.dur.toFixed(1)} s long. Break it into 2-3 shots or add camera movement/keyframes so it stays alive.`);
  if (!(s.cast || []).length && !(s.props || []).length && !s.custom && !(s.ui || []).length) warn(`${w}: empty shot (no cast, props or ui)`);
}
console.log(`storyboard: ${compiled.shots.length} shots, ${compiled.duration.toFixed(1)} s, ${compiled.fps} fps, ${compiled.width}x${compiled.height}, look "${sb.meta.look || 'warm-night'}"`);
for (const w of warns) console.log('  warn  ' + w);
for (const e of errors) console.log('  ERROR ' + e);
console.log(errors.length ? `\nVALIDATION FAILED: ${errors.length} error(s), ${warns.length} warning(s)` : `\nVALIDATION OK (${warns.length} warning${warns.length === 1 ? '' : 's'})`);
process.exit(errors.length ? 1 : 0);
