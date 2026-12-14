import fs from 'node:fs';
import path from 'node:path';
import { compile } from '../src/engine/core/timing';
import type { Storyboard, Timing } from '../src/engine/core/types';

export const ROOT = process.cwd();
export const PUB = path.join(ROOT, 'public');
export const readJson = (f: string) => JSON.parse(fs.readFileSync(path.join(PUB, f), 'utf8'));
export const has = (f: string) => fs.existsSync(path.join(PUB, f));
export function load(): { sb: Storyboard; timing: Timing; compiled: ReturnType<typeof compile> } {
  const sb: Storyboard = readJson('storyboard.json');
  if (!has('data/lines.json') || !has('data/words.json')) throw new Error('missing public/data/lines.json or words.json. Run the timing step first: python3 tools/audio/estimate.py public   (or voice.py + words.py for the real voice)');
  const L = readJson('data/lines.json'), words = readJson('data/words.json');
  const timing: Timing = { duration: L.duration, lines: L.lines, words };
  return { sb, timing, compiled: compile(sb, timing) };
}
/** "did you mean" helper */
export function suggest(name: string, options: string[]): string {
  const d = (a: string, b: string) => { const m = a.length, n = b.length, dp = Array.from({ length: m + 1 }, (_, i) => [i, ...Array(n).fill(0)]); for (let j = 1; j <= n; j++) dp[0][j] = j; for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); return dp[m][n]; };
  const best = [...options].sort((x, y) => d(name, x) - d(name, y))[0];
  return best && d(name, best) <= Math.max(3, name.length / 2) ? ` Did you mean "${best}"?` : '';
}
