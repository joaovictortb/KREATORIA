// Character data: presets (who), poses/clips (how they move), moods (how they feel). All pure data/functions of time.
import { TAU, clamp } from '../core/math';

export interface FigureSpec {
  preset?: string; height?: number;
  headStyle?: 'ink' | 'skin' | 'box' | 'blob'; skin?: string; headShape?: 'sphere' | 'egg';
  top?: string; bottom?: string; shoes?: string; limbs?: 'stick' | 'tube'; build?: 'bean' | 'slim' | 'broad' | 'round'; sleeves?: 'long' | 'short';
  hair?: string; hairColor?: string; hat?: string; hatColor?: string; glasses?: string; extra?: string | string[]; extraColor?: string;
  holding?: any; legs?: boolean;
}
const SKIN = { fair: '#f1c9a5', light: '#e8b896', tan: '#c68642', brown: '#8d5524', deep: '#5c3a21' };
export const SKIN_TONES = SKIN;

export const PRESETS: Record<string, FigureSpec> = {
  hoodie:      { headStyle: 'ink', top: '#d9342b', bottom: '#0b0b12', shoes: '#0b0b12', limbs: 'stick', build: 'bean', extra: 'hood' },
  explorer:    { headStyle: 'ink', top: '#b08a4a', bottom: '#0b0b12', limbs: 'stick', build: 'bean', hat: 'cap', hatColor: '#6b8f4e', extra: 'backpack' },
  scientist:   { headStyle: 'skin', skin: SKIN.light, top: '#ffffff', bottom: '#4a5a78', shoes: '#2a2a35', limbs: 'tube', build: 'slim', hair: 'short', hairColor: '#4a3426', glasses: 'round', extra: 'labcoat' },
  doctor:      { headStyle: 'skin', skin: SKIN.tan, top: '#2fb5b0', bottom: '#2fb5b0', shoes: '#ffffff', limbs: 'tube', build: 'bean', hair: 'short', hairColor: '#1a1410', extra: 'labcoat' },
  detective:   { headStyle: 'skin', skin: SKIN.fair, top: '#8a6a44', bottom: '#4a3a2a', shoes: '#241a12', limbs: 'tube', build: 'broad', hat: 'fedora', hatColor: '#6a4a2a', extra: 'coat' },
  businessman: { headStyle: 'skin', skin: SKIN.light, top: '#1f2f5a', bottom: '#1f2f5a', shoes: '#15151c', limbs: 'tube', build: 'broad', hair: 'short', hairColor: '#2a1d14', extra: 'tie' },
  businesswoman:{ headStyle: 'skin', skin: SKIN.brown, top: '#8b2f4a', bottom: '#3a3548', shoes: '#15151c', limbs: 'tube', build: 'slim', hair: 'bun', hairColor: '#1a1410' },
  astronaut:   { headStyle: 'skin', skin: SKIN.light, top: '#f2f2f5', bottom: '#f2f2f5', shoes: '#c9ccd8', limbs: 'tube', build: 'round', hair: 'short', hairColor: '#3a2a1c', extra: ['helmet', 'backpack'] },
  student:     { headStyle: 'skin', skin: SKIN.tan, top: '#3a7bd5', bottom: '#2a2f45', shoes: '#f2f2f2', limbs: 'tube', build: 'bean', hair: 'curly', hairColor: '#1a1410', extra: 'backpack' },
  kid:         { headStyle: 'skin', skin: SKIN.light, top: '#ffc93c', bottom: '#3a5bd5', shoes: '#ef4b4b', limbs: 'tube', build: 'round', hair: 'spiky', hairColor: '#7a4a22', height: 1.15 },
  king:        { headStyle: 'skin', skin: SKIN.fair, top: '#7a1f4a', bottom: '#3a1030', shoes: '#241a12', limbs: 'tube', build: 'round', hat: 'crown', hatColor: '#f5c04a', extra: ['cape', 'beard'], hairColor: '#c9c9c9' },
  athlete:     { headStyle: 'skin', skin: SKIN.deep, top: '#ef4b4b', bottom: '#1b2238', shoes: '#ffffff', limbs: 'tube', build: 'broad', hair: 'short', hairColor: '#0b0b12' },
  worker:      { headStyle: 'skin', skin: SKIN.tan, top: '#ff8a1f', bottom: '#2a3550', shoes: '#3a2a1c', limbs: 'tube', build: 'broad', hat: 'hardhat', hatColor: '#ffd23c' },
  chef:        { headStyle: 'skin', skin: SKIN.light, top: '#ffffff', bottom: '#2a2a35', shoes: '#15151c', limbs: 'tube', build: 'round', hat: 'chef', hatColor: '#ffffff', extra: 'apron' },
  elder:       { headStyle: 'skin', skin: SKIN.fair, top: '#6a7f6a', bottom: '#4a4a55', shoes: '#3a2a1c', limbs: 'tube', build: 'slim', hair: 'short', hairColor: '#d8d8d8', glasses: 'round', height: 1.7 },
  robot:       { headStyle: 'box', skin: '#b9c2d6', top: '#8d98b3', bottom: '#6a7590', shoes: '#4a5368', limbs: 'tube', build: 'broad' },
  blob:        { headStyle: 'blob', skin: '#7fe0b0', top: '#7fe0b0', bottom: '#7fe0b0', limbs: 'stick', build: 'round', legs: false },
  pharaoh:     { headStyle: 'skin', skin: SKIN.tan, top: '#f5e6c0', bottom: '#f5e6c0', shoes: '#c99a2e', limbs: 'tube', build: 'slim', hat: 'crown', hatColor: '#2d5a6e' },
  pirate:      { headStyle: 'skin', skin: SKIN.light, top: '#8a2f2f', bottom: '#2a2a35', shoes: '#241a12', limbs: 'tube', build: 'broad', hat: 'fedora', hatColor: '#1b1b22', hairColor: '#241a12', extra: 'beard' },
  knight:      { headStyle: 'box', skin: '#b9c2d6', top: '#9aa4bd', bottom: '#7a8499', shoes: '#5a6378', limbs: 'tube', build: 'broad' },
};

export interface Pose {
  bodyY: number; lean: number; twist: number; sway: number; headX: number; headY: number; headZ: number; sit: boolean;
  armL: Arm; armR: Arm; legL: Leg; legR: Leg;
}
interface Arm { out: number; fwd: number; el: number }
interface Leg { fwd: number; out: number; knee: number }
export type PosePartial = { [K in keyof Pose]?: Pose[K] extends boolean ? boolean : Pose[K] extends number ? number : Partial<Pose[K]> };

export const BASE_POSE: Pose = {
  bodyY: 0, lean: 0, twist: 0, sway: 0, headX: 0, headY: 0, headZ: 0, sit: false,
  armL: { out: 0.12, fwd: 0, el: 0.1 }, armR: { out: 0.12, fwd: 0, el: 0.1 },
  legL: { fwd: 0, out: 0.03, knee: 0 }, legR: { fwd: 0, out: 0.03, knee: 0 },
};

type PoseFn = (t: number) => PosePartial;
const S = Math.sin;
export const POSES: Record<string, PoseFn> = {
  idle: () => ({}), stand: () => ({}),
  talk: (t) => ({ headX: S(t * 3.1) * 0.05, headY: S(t * 1.3) * 0.1, armR: { out: 0.55 + S(t * 2.2) * 0.25, fwd: 0.45 + S(t * 1.7) * 0.2, el: 0.9 + S(t * 2.9) * 0.25 }, armL: { out: 0.25, fwd: 0.1, el: 0.4 + S(t * 2.3 + 1) * 0.2 } }),
  walk: (t) => { const p = t * 5.6; return { bodyY: Math.abs(S(p)) * 0.035, lean: 0.05, sway: S(p) * 0.04, legL: { fwd: S(p) * 0.6, out: 0.03, knee: Math.max(0, -S(p - 0.7)) * 0.9 }, legR: { fwd: -S(p) * 0.6, out: 0.03, knee: Math.max(0, S(p - 0.7)) * 0.9 }, armL: { out: 0.1, fwd: -S(p) * 0.55, el: 0.3 }, armR: { out: 0.1, fwd: S(p) * 0.55, el: 0.3 } }; },
  run: (t) => { const p = t * 9; return { bodyY: Math.abs(S(p)) * 0.08, lean: 0.28, sway: S(p) * 0.06, legL: { fwd: S(p) * 0.95, out: 0.03, knee: Math.max(0, -S(p - 0.9)) * 1.6 }, legR: { fwd: -S(p) * 0.95, out: 0.03, knee: Math.max(0, S(p - 0.9)) * 1.6 }, armL: { out: 0.1, fwd: -S(p) * 0.9, el: 1.5 }, armR: { out: 0.1, fwd: S(p) * 0.9, el: 1.5 } }; },
  wave: (t) => ({ armR: { out: 2.5, fwd: 0, el: 0.5 + S(t * 9) * 0.45 }, headZ: 0.08 }),
  point: () => ({ armR: { out: 0.1, fwd: 1.5, el: 0.05 }, lean: 0.04 }),
  'point-up': () => ({ armR: { out: 0.3, fwd: 2.6, el: 0.05 }, headX: -0.15 }),
  think: (t) => ({ armR: { out: 0.1, fwd: 1.0, el: 2.35 }, armL: { out: 0.1, fwd: 0.5, el: 1.7 }, headZ: 0.12, headX: 0.08 + S(t * 0.8) * 0.03 }),
  shrug: () => ({ armL: { out: 0.55, fwd: 0.1, el: 1.25 }, armR: { out: 0.55, fwd: 0.1, el: 1.25 }, headZ: 0.14 }),
  cheer: (t) => ({ bodyY: Math.abs(S(t * 6)) * 0.16, armL: { out: 2.7, fwd: 0.1, el: 0.3 }, armR: { out: 2.7, fwd: 0.1, el: 0.3 }, legL: { fwd: 0, out: 0.12, knee: Math.abs(S(t * 6)) * 0.4 }, legR: { fwd: 0, out: 0.12, knee: Math.abs(S(t * 6)) * 0.4 }, headX: -0.1 }),
  shock: () => ({ lean: -0.22, headX: -0.15, armL: { out: 0.85, fwd: 0.35, el: 0.6 }, armR: { out: 0.85, fwd: 0.35, el: 0.6 }, legL: { fwd: 0.2, out: 0.05, knee: 0.1 }, legR: { fwd: -0.15, out: 0.08, knee: 0.1 } }),
  'hands-hips': () => ({ armL: { out: 0.7, fwd: 0, el: 1.9 }, armR: { out: 0.7, fwd: 0, el: 1.9 }, headX: -0.04 }),
  'arms-crossed': () => ({ armL: { out: -0.05, fwd: 0.35, el: 2.05 }, armR: { out: -0.05, fwd: 0.35, el: 2.05 }, headZ: 0.04 }),
  reach: () => ({ lean: 0.16, armR: { out: 0.1, fwd: 1.55, el: 0.1 }, armL: { out: 0.4, fwd: 0.2, el: 0.3 } }),
  push: (t) => ({ lean: 0.3, armL: { out: 0.15, fwd: 1.4, el: 0.1 }, armR: { out: 0.15, fwd: 1.4, el: 0.1 }, legL: { fwd: 0.5, out: 0.05, knee: 0.1 }, legR: { fwd: -0.45, out: 0.05, knee: 0.5 }, bodyY: S(t * 5) * 0.01 }),
  slump: (t) => ({ lean: 0.34, headX: 0.35 + S(t * 0.9) * 0.02, armL: { out: 0.05, fwd: 0.1, el: 0.15 }, armR: { out: 0.05, fwd: 0.1, el: 0.15 } }),
  'hold-up': () => ({ armR: { out: 0.35, fwd: 1.0, el: 1.3 }, headX: 0.06 }),
  dance: (t) => ({ bodyY: Math.abs(S(t * 5)) * 0.07, sway: S(t * 5) * 0.12, twist: S(t * 2.5) * 0.3, armL: { out: 1.6 + S(t * 5) * 0.8, fwd: 0, el: 0.6 }, armR: { out: 1.6 - S(t * 5) * 0.8, fwd: 0, el: 0.6 }, legL: { fwd: S(t * 2.5) * 0.3, out: 0.12, knee: Math.abs(S(t * 5)) * 0.4 }, legR: { fwd: -S(t * 2.5) * 0.3, out: 0.12, knee: Math.abs(S(t * 5 + 1)) * 0.4 } }),
  'look-around': (t) => ({ headY: S(t * 1.1) * 0.9, headX: S(t * 0.7) * 0.1 }),
  // seated
  sit: () => ({ sit: true, armL: { out: 0.1, fwd: 0.5, el: 1.2 }, armR: { out: 0.1, fwd: 0.5, el: 1.2 } }),
  'sit-talk': (t) => ({ sit: true, headY: S(t * 1.3) * 0.1, armR: { out: 0.4 + S(t * 2.2) * 0.2, fwd: 0.7, el: 1.1 + S(t * 2.9) * 0.2 }, armL: { out: 0.1, fwd: 0.5, el: 1.2 } }),
  'sit-lean': () => ({ sit: true, lean: 0.28, headX: 0.1, armL: { out: 0.1, fwd: 0.9, el: 1.5 }, armR: { out: 0.1, fwd: 0.9, el: 1.5 } }),
  type: (t) => ({ sit: true, lean: 0.12, headX: 0.15, armL: { out: 0.1, fwd: 0.95 + S(t * 14) * 0.05, el: 1.35 }, armR: { out: 0.1, fwd: 0.95 + S(t * 14 + 2) * 0.05, el: 1.35 } }),
  'sit-think': () => ({ sit: true, headZ: 0.12, armR: { out: 0.1, fwd: 1.0, el: 2.35 }, armL: { out: 0.1, fwd: 0.5, el: 1.3 } }),
  'sit-shock': () => ({ sit: true, lean: -0.25, headX: -0.15, armL: { out: 0.8, fwd: 0.4, el: 0.6 }, armR: { out: 0.8, fwd: 0.4, el: 0.6 } }),
  sleep: (t) => ({ sit: true, lean: 0.2, headX: 0.5, headZ: 0.2 + S(t * 0.8) * 0.02, armL: { out: 0.05, fwd: 0.3, el: 0.4 }, armR: { out: 0.05, fwd: 0.3, el: 0.4 } }),
};
export const poseNames = () => Object.keys(POSES);

export interface Face { eyeW: number; eyeH: number; lid: number; browY: number; browL: number; browR: number; mouth: 'flat' | 'smile' | 'frown' | 'open' | 'o' | 'smirk' | 'laugh' | 'grit'; mouthW: number; pupil: number; sweat?: boolean; blush?: boolean }
const F = (o: Partial<Face> = {}): Face => ({ eyeW: 1, eyeH: 1, lid: 0, browY: 0, browL: 0, browR: 0, mouth: 'flat', mouthW: 1, pupil: 1, ...o });
export const MOODS: Record<string, Face> = {
  neutral: F(), happy: F({ eyeH: 0.7, lid: 0.15, browY: 0.02, mouth: 'smile', blush: true }), sad: F({ lid: 0.3, browL: -0.4, browR: -0.4, browY: 0.02, mouth: 'frown', pupil: 1.1 }),
  angry: F({ lid: 0.32, browL: 0.55, browR: 0.55, browY: -0.02, mouth: 'grit', pupil: 0.8 }), shock: F({ eyeW: 1.22, eyeH: 1.4, browY: 0.1, mouth: 'o', pupil: 0.5 }),
  worried: F({ eyeH: 1.1, browL: -0.35, browR: -0.35, browY: 0.07, mouth: 'frown', mouthW: 0.7, sweat: true }), smug: F({ lid: 0.5, browL: 0.15, browR: 0.1, mouth: 'smirk' }),
  wonder: F({ eyeW: 1.2, eyeH: 1.3, browY: 0.09, mouth: 'open', mouthW: 0.55, pupil: 1.15 }), sleepy: F({ lid: 0.72, mouth: 'flat', mouthW: 0.6 }),
  laugh: F({ eyeH: 0.5, lid: 0.2, browY: 0.04, mouth: 'laugh', blush: true }), scared: F({ eyeW: 1.2, eyeH: 1.35, browL: -0.45, browR: -0.45, browY: 0.1, mouth: 'open', pupil: 0.45, sweat: true }),
  think: F({ lid: 0.18, browL: -0.15, browR: 0.4, browY: 0.04, mouth: 'flat', mouthW: 0.55 }), determined: F({ lid: 0.18, browL: 0.4, browR: 0.4, mouth: 'grit', mouthW: 0.8 }),
  sly: F({ lid: 0.38, browL: 0.5, browR: 0.5, mouth: 'smirk', pupil: 0.9 }), blank: F({ eyeW: 0.8, eyeH: 0.8, pupil: 0.55, mouth: 'flat', mouthW: 0.5 }),
};
export const moodNames = () => Object.keys(MOODS);
const lerpFace = (a: Face, b: Face, k: number): Face => ({
  eyeW: a.eyeW + (b.eyeW - a.eyeW) * k, eyeH: a.eyeH + (b.eyeH - a.eyeH) * k, lid: a.lid + (b.lid - a.lid) * k, browY: a.browY + (b.browY - a.browY) * k,
  browL: a.browL + (b.browL - a.browL) * k, browR: a.browR + (b.browR - a.browR) * k, mouthW: a.mouthW + (b.mouthW - a.mouthW) * k, pupil: a.pupil + (b.pupil - a.pupil) * k,
  mouth: k > 0.5 ? b.mouth : a.mouth, sweat: k > 0.5 ? b.sweat : a.sweat, blush: k > 0.5 ? b.blush : a.blush,
});
/** a mood that changes over time: [{t,mood}] (seconds in shot) → blended face (0.18 s crossfade) */
export function faceAt(mood: string | undefined, prev: string | undefined, since: number): Face {
  const b = MOODS[mood || 'neutral'] || MOODS.neutral, a = MOODS[prev || mood || 'neutral'] || b;
  return lerpFace(a, b, clamp(since / 0.18));
}

export function mergePose(...ps: (PosePartial | undefined)[]): Pose {
  const out: Pose = JSON.parse(JSON.stringify(BASE_POSE));
  for (const p of ps) { if (!p) continue; for (const k of Object.keys(p) as (keyof Pose)[]) { const v: any = (p as any)[k]; if (v == null) continue; if (typeof v === 'object') (out as any)[k] = { ...(out as any)[k], ...v }; else (out as any)[k] = v; } }
  return out;
}
export { TAU };
