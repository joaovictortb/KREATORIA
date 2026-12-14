// Render tool (Remotion Node API).
//   tsx tools/render.ts still  [t1,t2,...|--n=6]  [--scale=0.5] [--out=out/stills]      stills at those seconds (or N evenly spaced)
//   tsx tools/render.ts sheet  [--step=2] [--cols=5] [--scale=0.35]                        contact sheet of the whole film → out/sheet.jpg
//   tsx tools/render.ts video  [--draft] [--from=s --to=s] [--out=out/video.mp4] [--scale=1]
// Env: FF_CHROME (browser path), FF_GL (angle|swiftshader|egl), FF_CONCURRENCY, FF_CHROME_MODE (headless-shell|chrome-for-testing)
import path from 'node:path';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { bundle } from '@remotion/bundler';
import { renderMedia, renderStill, selectComposition } from '@remotion/renderer';

const args = process.argv.slice(2), mode = args[0];
const opt = (k: string, d?: string) => { const a = args.find((x) => x.startsWith(`--${k}=`)); return a ? a.split('=')[1] : d; };
const flag = (k: string) => args.includes(`--${k}`);
const pos = args.slice(1).filter((a) => !a.startsWith('--'));
const ROOT = process.cwd();
const draft = flag('draft');
const scale = Number(opt('scale', mode === 'sheet' ? '0.35' : draft ? '0.5' : '1'));
const chrome = process.env.FF_CHROME || undefined;
const chromiumOptions: any = { gl: (process.env.FF_GL as any) || (chrome ? 'swiftshader' : 'angle'), enableMultiProcessOnLinux: process.env.FF_MULTIPROCESS !== "0", ignoreCertificateErrors: true };
const chromeMode: any = process.env.FF_CHROME_MODE || undefined;
const common: any = { browserExecutable: chrome, chromiumOptions, ...(chromeMode ? { chromeMode } : {}), timeoutInMilliseconds: 180000, logLevel: 'warn' };

async function main() {
  if (!['still', 'sheet', 'video'].includes(mode)) { console.log('usage: tsx tools/render.ts still|sheet|video …'); process.exit(1); }
  for (const f of ['public/storyboard.json', 'public/data/lines.json', 'public/data/words.json']) if (!fs.existsSync(path.join(ROOT, f))) { console.error(`missing ${f}. Write the storyboard, then run the timing step (docs/01-workflow.md).`); process.exit(1); }
  console.log('bundling…');
  const serveUrl = await bundle({ entryPoint: path.join(ROOT, 'src/index.ts'), publicDir: path.join(ROOT, 'public') });
  const composition = await selectComposition({ serveUrl, id: 'Video', ...common });
  const { fps, durationInFrames: total, width, height } = composition;
  const dur = total / fps;
  console.log(`composition: ${width}x${height} @ ${fps} fps, ${dur.toFixed(2)} s (${total} frames)`);
  fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });

  if (mode === 'still' || mode === 'sheet') {
    const outDir = path.join(ROOT, opt('out', mode === 'sheet' ? 'out/sheet-frames' : 'out/stills')!); fs.mkdirSync(outDir, { recursive: true });
    let times: number[];
    if (mode === 'sheet') { const step = Number(opt('step', '2')); times = []; for (let t = step / 2; t < dur; t += step) times.push(+t.toFixed(2)); }
    else if (pos[0]) times = pos[0].split(',').map(Number);
    else { const n = Number(opt('n', '6')); times = Array.from({ length: n }, (_, i) => +(((i + 0.5) * dur) / n).toFixed(2)); }
    const files: string[] = [];
    for (const t of times) {
      const frame = Math.min(total - 1, Math.max(0, Math.round(t * fps))), out = path.join(outDir, `t${t.toFixed(2).padStart(6, '0')}.jpg`);
      await renderStill({ composition, serveUrl, output: out, frame, imageFormat: 'jpeg', jpegQuality: 88, scale, ...common });
      files.push(out); process.stdout.write(`\r${files.length}/${times.length} stills`);
    }
    console.log('');
    if (mode === 'sheet') {
      const cols = Number(opt('cols', '5')), rows = Math.ceil(files.length / cols), outSheet = path.join(ROOT, 'out/sheet.jpg');
      const list = path.join(outDir, 'list.txt'); fs.writeFileSync(list, files.map((f) => `file '${f}'\nduration 1`).join('\n'));
      const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-vf', `scale=480:-1,tile=${cols}x${rows}:padding=4:color=black`, '-frames:v', '1', '-q:v', '3', outSheet]);
      console.log(r.status === 0 ? `contact sheet: ${outSheet} (${files.length} frames, one every ${opt('step', '2')} s)` : 'ffmpeg not available; frames are in ' + outDir);
    } else console.log('stills in ' + outDir);
    return;
  }
  // video
  const from = Number(opt('from', '0')), to = Number(opt('to', String(dur)));
  const out = path.join(ROOT, opt('out', draft ? 'out/draft.mp4' : 'out/video.mp4')!);
  const t0 = Date.now(); let last = 0;
  await renderMedia({
    composition, serveUrl, outputLocation: out, codec: 'h264', crf: draft ? 28 : 18, scale,
    frameRange: [Math.round(from * fps), Math.min(total - 1, Math.round(to * fps) - 1)], concurrency: Number(process.env.FF_CONCURRENCY || 2),
    onProgress: ({ renderedFrames, encodedFrames }) => { const now = Date.now(); if (now - last > 1500) { last = now; process.stdout.write(`\rrendered ${renderedFrames} · encoded ${encodedFrames} · ${((now - t0) / 1000).toFixed(0)} s`); } }, ...common,
  });
  console.log(`\n${out} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
}
main().catch((e) => { console.error('\nRENDER FAILED:', e?.message || e); process.exit(1); });
