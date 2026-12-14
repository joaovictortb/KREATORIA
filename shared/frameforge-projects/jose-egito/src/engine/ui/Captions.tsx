// Captions on the narration clock: short blocks, each word appears as it is spoken (accent = current).
import { useVideoConfig } from 'remotion';
import type { Compiled, Look } from '../core/types';
import { FONT } from './fonts';

export function Captions({ compiled, t, look, size = 46, position = 'bottom', style = 'karaoke' }: { compiled: Compiled; t: number; look: Look; size?: number; position?: 'bottom' | 'center' | 'top'; style?: string }) {
  const { lines, words } = compiled.timing;
  const { width, height } = useVideoConfig();
  const vertical = height > width;
  let li = -1;
  for (let i = 0; i < lines.length; i++) { const next = lines[i + 1]; if (t >= lines[i].start - 0.12 && (!next || t < next.start - 0.12)) li = i; }
  if (li < 0) return null;
  const ln = lines[li];
  if (t > ln.end + 0.7) return null;
  const all = words.filter((w) => w.line === li);
  // Short blocks: vertical shows up to 3 words, horizontal up to 7; punctuation closes a block.
  const max = vertical ? 3 : 7;
  const blocks: (typeof all)[] = [];
  let cur: typeof all = [];
  for (const w of all) { cur.push(w); if (cur.length >= max || /[.!?;:,]$/.test(w.w) && cur.length >= 2 || /[.!?]$/.test(w.w)) { blocks.push(cur); cur = []; } }
  if (cur.length) blocks.push(cur);
  let ws = blocks[0] ?? [];
  for (const b of blocks) if (t >= b[0].s - 0.05) ws = b;
  const a = Math.min(1, (t - (ln.start - 0.12)) / 0.2, (ln.end + 0.7 - t) / 0.25);
  const y = position === 'top' ? { top: '9%' } : position === 'center' ? { top: '50%', transform: 'translateY(-50%)' } : { bottom: vertical ? '24%' : '7.5%' };
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, ...y, display: 'flex', justifyContent: 'center', opacity: Math.max(0, a), transform: `${(y as any).transform || ''} translateY(${(1 - Math.max(0, Math.min(1, a))) * 8}px)` }}>
      <div style={{ maxWidth: '78%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: vertical ? size * 1.35 : size, lineHeight: 1.28, textShadow: '0 2px 14px rgba(0,0,0,0.85), 0 0 3px rgba(0,0,0,0.9)', letterSpacing: 0.2 }}>
        {ws.map((w, i) => {
          const now = t >= w.s && t < w.e + 0.04, spoken = t >= w.s;
          const color = style !== 'minimal' && now ? look.accent : '#ffffff';
          return <span key={i} style={{ color, opacity: spoken ? 1 : 0 }}>{w.w}{i < ws.length - 1 ? ' ' : ''}</span>;
        })}
      </div>
    </div>
  );
}
