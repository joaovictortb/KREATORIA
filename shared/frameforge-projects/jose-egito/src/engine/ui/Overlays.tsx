// 2D overlays that explain: titles, chapter cards, counters, big stats, lower thirds, quotes, lists, bars, callouts, timelines, timers.
// In storyboard: ui: [{ type, from, until, ...params }]  (from/until in seconds in the shot, or {line, word})
import type { CSSProperties, ReactNode } from 'react';
import type { Look } from '../core/types';
import { clamp, ease, lerp, seg } from '../core/math';
import { FONT } from './fonts';

const pos = (u: any): CSSProperties => {
  const x = u.x ?? 50, y = u.y ?? (u.where === 'top' ? 14 : u.where === 'bottom' ? 80 : 50);
  return { position: 'absolute', left: `${x}%`, top: `${y}%`, transform: 'translate(-50%, -50%)' };
};
const hi = (text: string, accent: string, base: string): ReactNode[] =>
  String(text).split(/(\*[^*]+\*)/).filter(Boolean).map((p, i) => (p.startsWith('*') ? <span key={i} style={{ color: accent }}>{p.slice(1, -1)}</span> : <span key={i} style={{ color: base }}>{p}</span>));
const fmt = (v: number, f?: string, cur = '$') => {
  if (f === 'money') return cur + Math.round(v).toLocaleString('en-US');
  if (f === 'compact') { const a = Math.abs(v); return a >= 1e12 ? (v / 1e12).toFixed(1) + ' trillion' : a >= 1e9 ? (v / 1e9).toFixed(1) + ' billion' : a >= 1e6 ? (v / 1e6).toFixed(1) + ' million' : a >= 1e3 ? (v / 1e3).toFixed(1) + 'K' : String(Math.round(v)); }
  if (f === 'percent') return v.toFixed(1).replace(/\.0$/, '') + '%';
  if (f === 'decimal') return v.toFixed(2);
  return Math.round(v).toLocaleString('en-US');
};
const glass: CSSProperties = { background: 'rgba(8,10,26,0.72)', border: '2px solid rgba(255,255,255,0.14)', borderRadius: 26, backdropFilter: 'blur(6px)' };

export function UiItem({ u, lt, dur, look }: { u: any; lt: number; dur: number; look: Look }) {
  const from = u.from ?? 0, until = u.until ?? dur;
  if (lt < from || lt > until) return null;
  const k = ease('out', seg(lt, from, from + 0.35)) * (1 - ease('in', seg(lt, until - 0.3, until)));
  const accent = u.accent || look.accent, text = u.color || '#ffffff';
  const base: CSSProperties = { ...pos(u), opacity: k, fontFamily: FONT };
  const shift = (1 - k) * 18;
  switch (u.type) {
    case 'title':
      return <div style={{ ...base, top: `calc(${u.y ?? 14}% + ${shift}px)`, fontWeight: 800, fontSize: u.size ?? 64, letterSpacing: 2, textTransform: u.upper === false ? 'none' : 'uppercase', textAlign: 'center', width: '80%', textShadow: '0 3px 18px rgba(0,0,0,0.7)', lineHeight: 1.15 }}>{hi(u.text, accent, text)}</div>;
    case 'chapter':
      return <div style={{ ...base, textAlign: 'center' }}><div style={{ fontWeight: 800, fontSize: 26, letterSpacing: 8, color: accent, marginBottom: 10 }}>{u.label ?? 'CHAPTER'}</div><div style={{ fontWeight: 900, fontSize: u.size ?? 92, color: text, textShadow: '0 4px 24px rgba(0,0,0,0.7)', transform: `scale(${0.94 + 0.06 * k})` }}>{u.text}</div></div>;
    case 'counter': case 'stat': {
      const v = lerp(u.start ?? 0, u.value ?? 100, ease(u.ease || 'out', seg(lt, from + 0.2, from + 0.2 + (u.over ?? 2))));
      return <div style={{ ...base, ...glass, padding: '18px 44px', textAlign: 'center', minWidth: 320, transform: `translate(-50%, -50%) scale(${0.9 + 0.1 * k})` }}><div style={{ fontSize: 20, letterSpacing: 4, fontWeight: 800, color: 'rgba(255,255,255,0.62)', textTransform: 'uppercase' }}>{u.label}</div><div style={{ fontSize: u.size ?? 72, fontWeight: 900, color: accent, fontVariantNumeric: 'tabular-nums' }}>{u.prefix ?? ''}{fmt(v, u.format, u.currency)}{u.suffix ?? ''}</div></div>;
    }
    case 'lowerthird':
      return <div style={{ ...base, left: '4%', top: '6%', bottom: undefined, maxWidth: '72%', transform: `translateX(${-shift * 3}px)`, ...glass, padding: '14px 34px', borderLeft: `8px solid ${accent}`, borderRadius: 14 }}><div style={{ fontWeight: 900, fontSize: 40, color: text }}>{u.text}</div>{u.sub && <div style={{ fontWeight: 700, fontSize: 24, color: 'rgba(255,255,255,0.7)', marginTop: 4 }}>{u.sub}</div>}</div>;
    case 'quote':
      return <div style={{ ...base, width: '62%', textAlign: 'center' }}><div style={{ fontFamily: 'Georgia, serif', fontStyle: 'italic', fontWeight: 700, fontSize: u.size ?? 54, color: text, lineHeight: 1.3, textShadow: '0 3px 18px rgba(0,0,0,0.7)' }}>“{u.text}”</div>{u.by && <div style={{ marginTop: 18, fontWeight: 800, fontSize: 26, letterSpacing: 4, color: accent }}>{u.by}</div>}</div>;
    case 'list':
      return <div style={{ ...base, ...glass, padding: '26px 44px', minWidth: 460 }}>{u.title && <div style={{ fontWeight: 900, fontSize: 34, color: accent, marginBottom: 12 }}>{u.title}</div>}{(u.items as string[]).map((it, i) => { const ik = ease('out', seg(lt, from + 0.3 + i * (u.step ?? 0.5), from + 0.6 + i * (u.step ?? 0.5))); return <div key={i} style={{ fontWeight: 800, fontSize: 34, color: text, margin: '8px 0', opacity: ik, transform: `translateX(${(1 - ik) * -24}px)` }}><span style={{ color: accent }}>{u.bullet ?? '●'}</span>&nbsp; {it}</div>; })}</div>;
    case 'bar': {
      const p = clamp(lerp(0, (u.value ?? 50) / (u.max ?? 100), ease('out', seg(lt, from + 0.2, from + 1.6))));
      return <div style={{ ...base, ...glass, padding: '18px 30px', width: u.width ?? 620 }}><div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 800, fontSize: 26, color: text, marginBottom: 10 }}><span>{u.label}</span><span style={{ color: accent }}>{fmt(p * (u.max ?? 100), u.format)}{u.suffix ?? ''}</span></div><div style={{ height: 20, borderRadius: 10, background: 'rgba(255,255,255,0.14)', overflow: 'hidden' }}><div style={{ width: `${p * 100}%`, height: '100%', background: accent, borderRadius: 10 }} /></div></div>;
    }
    case 'callout':
      return <div style={{ ...base, ...glass, padding: '10px 24px', borderRadius: 40, fontWeight: 800, fontSize: 30, color: text, whiteSpace: 'nowrap' }}><span style={{ color: accent }}>● </span>{u.text}</div>;
    case 'timeline': {
      const items: { label: string; at?: number }[] = u.items, p = ease('inout', seg(lt, from + 0.2, from + (u.over ?? 3)));
      return <div style={{ ...base, width: '76%' }}><div style={{ position: 'relative', height: 8, borderRadius: 4, background: 'rgba(255,255,255,0.18)' }}><div style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: `${p * 100}%`, background: accent, borderRadius: 4 }} />{items.map((it, i) => { const x = (it.at ?? i / (items.length - 1)) * 100, on = p * 100 >= x - 0.5; return <div key={i} style={{ position: 'absolute', left: `${x}%`, top: -9, transform: 'translateX(-50%)', textAlign: 'center' }}><div style={{ width: 26, height: 26, borderRadius: 13, background: on ? accent : '#2a2f55', border: '3px solid #fff', margin: '0 auto' }} /><div style={{ marginTop: 14, fontWeight: 800, fontSize: 24, color: on ? text : 'rgba(255,255,255,0.5)', whiteSpace: 'nowrap' }}>{it.label}</div></div>; })}</div></div>;
    }
    case 'timer': {
      const total = u.seconds ?? 60, p = seg(lt, from + (u.delay ?? 0.2), from + (u.delay ?? 0.2) + (u.over ?? total)), left = Math.ceil(total * (1 - p)), R = 150, C = 2 * Math.PI * R;
      return <div style={{ ...base, width: 360, height: 360, ...glass, borderRadius: 200 }}><svg width="360" height="360" viewBox="0 0 360 360" style={{ position: 'absolute' }}><circle cx="180" cy="180" r={R} stroke="rgba(255,255,255,0.12)" strokeWidth="16" fill="none" /><circle cx="180" cy="180" r={R} stroke={accent} strokeWidth="16" fill="none" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - p)} transform="rotate(-90 180 180)" /></svg><div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}><div style={{ fontWeight: 900, fontSize: 120, color: text, lineHeight: 1 }}>{left}</div><div style={{ fontWeight: 800, fontSize: 22, letterSpacing: 4, color: 'rgba(255,255,255,0.6)' }}>{u.unit ?? 'SECONDS'}</div></div></div>;
    }
    case 'label':
      return <div style={{ ...base, fontWeight: 800, fontSize: u.size ?? 40, color: text, textShadow: '0 3px 14px rgba(0,0,0,0.8)', textAlign: 'center' }}>{hi(u.text, accent, text)}</div>;
    default: throw new Error(`unknown ui type "${u.type}". Use: title chapter counter stat lowerthird quote list bar callout timeline timer label`);
  }
}
export const UI_TYPES = ['title', 'chapter', 'counter', 'stat', 'lowerthird', 'quote', 'list', 'bar', 'callout', 'timeline', 'timer', 'label'];
