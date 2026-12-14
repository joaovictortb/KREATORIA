// Timing + storyboard compiler: turns every "when" (a line, a spoken word, seconds) into plain seconds on the film clock.
import type { At, Compiled, CompiledShot, Shot, Storyboard, Timing, When, CastSpec, Keyframe } from './types';
import { getLook } from './looks';

const norm = (w: string) => String(w).toLowerCase().replace(/[^a-z0-9']+/g, '');

export class TimingError extends Error {}

/** absolute seconds for an At. Throws (with a helpful message) if the line or word isn't in the narration. */
export function resolveAt(at: At, timing: Timing, ctx = ''): number {
  let t = at.t ?? 0;
  if (at.line != null) {
    const ln = timing.lines[at.line];
    if (!ln) throw new TimingError(`${ctx}: no narration line ${at.line} (script has ${timing.lines.length} lines)`);
    t = at.end ? ln.end : ln.start;
    if (at.word) {
      const n = norm(at.word);
      const hit = timing.words.find((w) => w.line === at.line && norm(w.w).startsWith(n));
      if (!hit) throw new TimingError(`${ctx}: word "${at.word}" is not in line ${at.line}: "${ln.text}"`);
      t = at.end ? hit.e : hit.s;
    }
  } else if (at.word) {
    const n = norm(at.word); const hit = timing.words.find((w) => norm(w.w).startsWith(n));
    if (!hit) throw new TimingError(`${ctx}: word "${at.word}" not found in the narration`);
    t = at.end ? hit.e : hit.s;
  }
  return t + (at.offset ?? 0);
}
const absOf = (w: When, timing: Timing, ctx: string) => (typeof w === 'number' ? w : resolveAt(w, timing, ctx));
/** a When inside a shot → seconds from the shot start. Plain numbers are already local. */
const localOf = (w: When | undefined, start: number, timing: Timing, ctx: string): number | undefined =>
  w == null ? undefined : typeof w === 'number' ? w : resolveAt(w, timing, ctx) - start;

const mergeSet = (shot: Shot, sets: Storyboard['sets']): Shot => {
  if (!shot.set) return shot;
  const base = sets?.[shot.set]; if (!base) throw new TimingError(`shot ${shot.id}: unknown set "${shot.set}"`);
  return { ...base, ...shot, env: shot.env ?? base.env, props: [...(base.props || []), ...(shot.props || [])], fx: [...(base.fx || []), ...(shot.fx || [])], cast: shot.cast ?? base.cast, ui: shot.ui ?? base.ui };
};

export function compile(sb: Storyboard, timing: Timing): Compiled {
  const fps = sb.meta.fps ?? 24, width = sb.meta.width ?? 1920, height = sb.meta.height ?? 1080;
  const tail = sb.meta.tail ?? 0.6;
  const duration = timing.duration + tail;
  const merged = sb.shots.map((s) => mergeSet(s, sb.sets));
  const starts = merged.map((s, i) => {
    if (i === 0) return 0;                                   // the film always opens on the first shot
    if (s.at) return resolveAt(s.at, timing, `shot ${s.id}`);
    throw new TimingError(`shot ${s.id}: needs "at" (a line, a word or seconds)`);
  });
  const shots: CompiledShot[] = merged.map((s, i) => {
    const start = Math.max(0, starts[i]); const end = i < merged.length - 1 ? starts[i + 1] : duration;
    if (end <= start + 0.05) throw new TimingError(`shot ${s.id}: starts at ${start.toFixed(2)} s but the next shot starts at ${end.toFixed(2)} s (shots must be in time order)`);
    const dur = end - start, ctx = `shot ${s.id}`;
    const fixKeys = (keys: Keyframe[] | undefined) => keys?.map((k) => ({ ...k, t: localOf(k.t, start, timing, ctx) as number }));
    const fixEl = <T extends { from?: When; until?: When; anim?: any }>(el: T): T => ({ ...el, from: localOf(el.from, start, timing, ctx), until: localOf(el.until, start, timing, ctx), anim: el.anim ? { ...el.anim, keys: fixKeys(el.anim.keys) } : undefined });
    const cast = (s.cast || []).map((c: CastSpec) => {
      const def = c.ref ? sb.cast?.[c.ref] : undefined;
      if (c.ref && !def) throw new TimingError(`${ctx}: cast "${c.ref}" is not defined in storyboard.cast`);
      const m = { ...(def || {}), ...c, id: c.id || c.ref } as CastSpec;
      const f = fixEl(m);
      if (Array.isArray(m.talk)) f.talk = [localOf(m.talk[0], start, timing, ctx) as number, localOf(m.talk[1], start, timing, ctx) as number];
      return f;
    });
    const flash = s.flash == null ? undefined : ([] as When[]).concat(s.flash).map((w) => localOf(w, start, timing, ctx) as number);
    return {
      ...s, start, end, dur, _look: getLook(s.look || sb.meta.look), cast,
      props: (s.props || []).map(fixEl), fx: (s.fx || []).map(fixEl),
      ui: (s.ui || []).map((u) => ({ ...u, from: localOf(u.from, start, timing, ctx), until: localOf(u.until, start, timing, ctx) })),
      cues: (s.cues || []).map((c) => ({ ...c, at: absOf(c.at, timing, ctx) - start })),
      flash: flash as any,
      camera: s.camera ? { ...s.camera, keys: s.camera.keys?.map((k) => ({ ...k })) } : undefined,
    };
  });
  return { fps, width, height, duration, totalFrames: Math.ceil(duration * fps), shots, storyboard: sb, timing };
}

export const shotAt = (c: Compiled, t: number): CompiledShot => {
  let lo = 0; for (let i = 0; i < c.shots.length; i++) if (c.shots[i].start <= t + 1e-6) lo = i; return c.shots[lo];
};
