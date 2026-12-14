// `npm run doctor`: checks everything this machine needs and says exactly how to fix what's missing.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';

const say = (k: string, v: string) => console.log(k.padEnd(14) + v);
let ok = true; const bad = (k: string, v: string) => { ok = false; say(k, 'PROBLEM: ' + v); };
const nodeMajor = Number(process.versions.node.split('.')[0]);
nodeMajor >= 18 ? say('node', `ok (v${process.versions.node})`) : bad('node', `Node 18+ needed (have ${process.versions.node}); Node 22 recommended`);
for (const [bin, hint] of [['ffmpeg', 'needed for contact sheets and the audio mixer: apt install ffmpeg / brew install ffmpeg']] as const) { spawnSync(bin, ['-version']).status === 0 ? say(bin, 'ok') : say(bin, `not found (optional). ${hint}`); }
for (const dep of ['three', '@react-three/fiber', 'remotion', '@remotion/three']) { try { const v = JSON.parse(fs.readFileSync(path.join('node_modules', dep, 'package.json'), 'utf8')).version; say(dep, `ok (${v})`); } catch { bad(dep, `not installed. Run: npm install`); } }
const py = spawnSync('python3', ['-c', 'import numpy, scipy; print("ok")']); py.status === 0 ? say('python+numpy', 'ok (sound effects/music mixer)') : say('python+numpy', 'missing (optional): pip install numpy scipy. Needed only for tools/audio/mix.py');
const home = process.env.FRAMEFORGE_HOME || path.join(os.homedir(), '.frameforge');
fs.existsSync(path.join(home, 'kokoro')) ? say('voice', 'ok (Kokoro voice installed)') : say('voice', 'not installed (optional). Without it you can still use your own recording or captions-only timing. Install: bash <skill>/scripts/setup.sh');
const chrome = process.env.FF_CHROME; say('browser', chrome ? `custom: ${chrome}` : 'Remotion will download Chrome Headless Shell on first render (needs internet)');
(async () => {
  try {
    console.log('\nrendering a 3D test frame (bundle + browser + WebGL)…');
    const serveUrl = await bundle({ entryPoint: path.join(process.cwd(), 'src/index.ts') });
    const common: any = { browserExecutable: chrome, chromiumOptions: { gl: (process.env.FF_GL as any) || (chrome ? 'swiftshader' : 'angle') }, timeoutInMilliseconds: 90000, logLevel: 'error' };
    const comp = await selectComposition({ serveUrl, id: 'GLTest', ...common });
    fs.mkdirSync('out', { recursive: true });
    await renderStill({ composition: comp, serveUrl, output: 'out/doctor.png', frame: 3, ...common });
    const size = fs.statSync('out/doctor.png').size; size > 3000 ? say('webgl', `ok: Three.js renders (out/doctor.png, ${(size / 1024).toFixed(0)} KB)`) : bad('webgl', 'rendered an empty image');
  } catch (e: any) {
    bad('webgl', String(e?.message || e).split('\n')[0]);
    console.log('\nHow to fix:\n  · no internet for the browser download → install Chrome/Chromium and set FF_CHROME=/path/to/chrome\n  · "Could not create a WebGL context" in a container/VM → FF_GL=swiftshader, and if it still fails run the browser through the wrapper:\n      FF_REAL_CHROME=/path/to/chrome FF_CHROME=<skill>/scripts/chrome-wrap.sh FF_GL=swiftshader npm run doctor\n  · on a machine with a real GPU none of this is needed.');
  }
  console.log(ok ? '\nDOCTOR: all good. You can render.' : '\nDOCTOR: fix the PROBLEM lines above, then run it again.');
  process.exit(ok ? 0 : 1);
})();
