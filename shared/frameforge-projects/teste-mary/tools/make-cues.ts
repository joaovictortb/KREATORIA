// Builds public/data/cues.json (sound-effect cues) from the storyboard: a soft whoosh on every cut + each shot's own cues.
//   npm run cues && python3 tools/audio/mix.py public
import fs from 'node:fs';
import path from 'node:path';
import { load, PUB } from './shared';
const { compiled } = load();
const cues: { t: number; type: string; gain?: number; dur?: number }[] = [];
compiled.shots.forEach((s, i) => {
  if (i > 0 && (s.transition ?? 'dip') !== 'cut') cues.push({ t: +(s.start - 0.04).toFixed(3), type: (s.transition === 'flash' ? 'slam' : 'whoosh'), gain: 0.5 });
  for (const c of s.cues || []) cues.push({ t: +(s.start + (c.at as number)).toFixed(3), type: c.sfx, gain: c.gain, dur: c.dur });
});
cues.sort((a, b) => a.t - b.t);
fs.mkdirSync(path.join(PUB, 'data'), { recursive: true });
fs.writeFileSync(path.join(PUB, 'data/cues.json'), JSON.stringify({ duration: compiled.duration, cues }, null, 1));
console.log(`public/data/cues.json: ${cues.length} cues over ${compiled.duration.toFixed(1)} s`);
