import { Composition, staticFile } from 'remotion';
import { Film } from './engine/stage/Film';
import { compile } from './engine/core/timing';
import { GLTest } from './engine/stage/GLTest';
import type { Compiled, Storyboard, Timing } from './engine/core/types';

const getJson = async (f: string) => { const r = await fetch(staticFile(f)); if (!r.ok) throw new Error(`missing ${f} (${r.status}). Run the voice/timing step first.`); return r.json(); };
const exists = async (f: string) => { try { const r = await fetch(staticFile(f), { method: 'HEAD' }); return r.ok; } catch { return false; } };

export const Root: React.FC = () => (
  <>
  <Composition id="GLTest" component={GLTest} width={640} height={360} fps={24} durationInFrames={10} />
  <Composition
    id="Video" component={Film as any}
    width={1920} height={1080} fps={24} durationInFrames={90}
    defaultProps={{ compiled: null as unknown as Compiled, audio: null as string | null }}
    calculateMetadata={async () => {
      const sb: Storyboard = await getJson('storyboard.json');
      const lines = await getJson('data/lines.json'), words = await getJson('data/words.json');
      const timing: Timing = { duration: lines.duration, lines: lines.lines, words };
      const compiled = compile(sb, timing);
      const aud = sb.meta.audio ?? 'data/mix.wav';
      const audio = (await exists(aud)) ? aud : null;
      return { durationInFrames: compiled.totalFrames, fps: compiled.fps, width: compiled.width, height: compiled.height, props: { compiled, audio } };
    }}
  />
  </>
);
