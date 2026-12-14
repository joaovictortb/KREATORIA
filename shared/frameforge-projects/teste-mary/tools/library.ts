// `npm run library`: prints everything the storyboard can use, straight from the engine (always up to date).
import '../src/engine/index-registry';
import { ENVS, FX, PROPS, SCENES } from '../src/engine/core/registry';
import { LOOKS } from '../src/engine/core/looks';
import { PRESETS, POSES, MOODS } from '../src/engine/characters/presets';
import { UI_TYPES } from '../src/engine/ui/Overlays';
const list = (t: string, a: string[]) => console.log(`\n${t} (${a.length})\n  ${a.join(', ')}`);
list('LOOKS (meta.look / shot.look)', Object.keys(LOOKS));
for (const [k, l] of Object.entries(LOOKS)) console.log(`    ${k.padEnd(13)} ${l.description}`);
list('ENVIRONMENTS (shot.env.type)', Object.keys(ENVS));
list('PROPS (props[].type)', Object.keys(PROPS));
list('EFFECTS (fx[].type)', Object.keys(FX));
list('UI OVERLAYS (ui[].type)', UI_TYPES);
list('CHARACTER PRESETS (cast preset)', Object.keys(PRESETS));
list('POSES / CLIPS (cast pose)', Object.keys(POSES));
list('MOODS (cast mood)', Object.keys(MOODS));
list('CAMERA RIGS', ['static', 'push', 'pull', 'orbit', 'pan', 'crane', 'track', 'fly', 'whip', 'handheld', 'topdown', 'pov', 'dutch']);
list('CUSTOM SCENES (shot.custom)', Object.keys(SCENES));
