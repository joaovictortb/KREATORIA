// Karaoke captions on the narration clock: white = spoken, accent = being spoken, dim = still to come.
import type { Compiled, Look } from '../core/types';
import { FONT } from './fonts';

export function Captions({ compiled, t, look, size = 46, position = 'bottom', style = 'karaoke' }: { compiled: Compiled; t: number; look: Look; size?: number; position?: 'bottom' | 'center' | 'top'; style?: string }) {
  const { lines, words } = compiled.timing;
  let li = -1;
  for (let i = 0; i < lines.length; i++) { const next = lines[i + 1]; if (t >= lines[i].start - 0.12 && (!next || t < next.start - 0.12)) li = i; }
  if (li < 0) return null;
  const ln = lines[li];
  if (t > ln.end + 0.7) return null;
  const ws = words.filter((w) => w.line === li);
  const a = Math.min(1, (t - (ln.start - 0.12)) / 0.2, (ln.end + 0.7 - t) / 0.25);
  const y = position === 'top' ? { top: '9%' } : position === 'center' ? { top: '50%', transform: 'translateY(-50%)' } : { bottom: '7.5%' };
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, ...y, display: 'flex', justifyContent: 'center', opacity: Math.max(0, a), transform: `${(y as any).transform || ''} translateY(${(1 - Math.max(0, Math.min(1, a))) * 8}px)` }}>
      <div style={{ maxWidth: '78%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: size, lineHeight: 1.28, textShadow: '0 2px 14px rgba(0,0,0,0.85), 0 0 3px rgba(0,0,0,0.9)', letterSpacing: 0.2 }}>
        {ws.map((w, i) => {
          const now = t >= w.s && t < w.e + 0.04, spoken = t >= w.s;
          const color = style === 'minimal' ? '#ffffff' : now ? look.accent : spoken ? '#ffffff' : 'rgba(255,255,255,0.4)';
          return <span key={i} style={{ color }}>{w.w}{i < ws.length - 1 ? ' ' : ''}</span>;
        })}
      </div>
    </div>
  );
}
