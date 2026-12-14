// FrameForge 3D: shared types. The storyboard (JSON) is the contract between Claude and the engine.
export type V3 = [number, number, number];
export type Ease = 'linear' | 'in' | 'out' | 'inout' | 'back' | 'elastic' | 'bounce' | 'hold';

/** A moment in the film. line+word pins it to the narration clock; t is plain seconds; offset nudges it. */
export interface At { line?: number; word?: string; t?: number; offset?: number; end?: boolean }
/** Within a shot, a time is: seconds from the shot start (number), or an At (absolute, resolved at compile time). */
export type When = number | At;

export interface Timing {
  duration: number;
  lines: { i: number; text: string; start: number; end: number }[];
  words: { w: string; line: number; s: number; e: number }[];
}

export interface Keyframe { t: When; pos?: V3; rot?: V3 | number; scale?: number | V3; ease?: Ease; mood?: string; pose?: string }
/** Motion on any element: keyframes (with easing) plus optional looping motions that run all the time. */
export interface Anim {
  keys?: Keyframe[];
  spin?: V3;          // radians per second around x,y,z
  float?: number;     // gentle vertical float amplitude (m)
  bob?: number;       // faster up/down amplitude
  sway?: number;      // side-to-side rotation amplitude (radians)
  pulse?: number;     // scale pulse amplitude (0.1 = ±10 %)
  orbit?: { radius: number; speed: number; axis?: 'y' | 'x' | 'z'; center?: V3 };
}
export interface ElementBase {
  id?: string; pos?: V3; rot?: V3 | number; scale?: number | V3;
  anim?: Anim;
  from?: When;        // element appears at this time (default: shot start)
  until?: When;       // element disappears at this time (default: shot end)
  enter?: 'none' | 'pop' | 'rise' | 'drop' | 'grow';   // how it appears (default none)
  exit?: 'none' | 'pop' | 'sink' | 'fall';
}
export interface PropSpec extends ElementBase { type: string; color?: string; [k: string]: any }
export interface CastSpec extends ElementBase {
  ref?: string;       // id of a character defined in storyboard.cast
  preset?: string; look?: V3 | 'camera' | string;   // where the eyes point
  mood?: string; pose?: string | Record<string, any>; clip?: string; talk?: boolean | [When, When];
  [k: string]: any;
}
export interface FxSpec extends ElementBase { type: string; [k: string]: any }
export interface UiSpec { type: string; from?: When; until?: When; [k: string]: any }
export interface CueSpec { at: When; sfx: string; gain?: number; dur?: number }

export interface CameraSpec {
  rig?: string;       // static | push | pull | orbit | pan | crane | track | fly | whip | handheld | topdown | pov | dutch
  target?: V3 | string;     // point or id of a cast/prop to look at
  offset?: V3;
  pos?: V3; to?: V3;        // start / end camera position (static/push/pan/track/crane)
  lookTo?: V3 | string;     // end look-at (pan)
  radius?: number; height?: number; from?: number; angle?: number;   // orbit: degrees
  dist?: number; distTo?: number;                                     // push/pull distance from target
  fov?: number; fovTo?: number;
  ease?: Ease; shake?: number; roll?: number;
  keys?: { t: number; pos: V3; look: V3 | string; fov?: number }[];  // 'fly' path
}
export interface EnvSpec { type: string; [k: string]: any }
export interface Shot {
  id: string; note?: string;
  at?: At; set?: string;
  look?: string; env?: EnvSpec;
  cast?: CastSpec[]; props?: PropSpec[]; fx?: FxSpec[]; ui?: UiSpec[]; cues?: CueSpec[];
  camera?: CameraSpec; custom?: string; customProps?: Record<string, any>;
  grade?: Partial<Grade>; flash?: When | When[]; transition?: 'cut' | 'dip' | 'flash' | 'fade';
  focus?: string;     // id of the subject that must stay framed (used by frame-check)
  timeScale?: number; // slows or freezes animated loops (0 = frozen world)
  caption?: boolean;  // set false to hide captions for this shot
}
export interface Storyboard {
  meta: { title?: string; fps?: number; width?: number; height?: number; look?: string; quality?: 'draft' | 'standard' | 'high'; tail?: number;
          captions?: CaptionStyle | false; fadeIn?: number; fadeOut?: number; music?: string; audio?: string };
  cast?: Record<string, CastSpec>;
  sets?: Record<string, Partial<Shot>>;
  shots: Shot[];
}
export interface CaptionStyle { style?: 'karaoke' | 'bold' | 'minimal'; position?: 'bottom' | 'center' | 'top'; size?: number }

export interface Grade { saturate: number; contrast: number; brightness: number; hue: number; vignette: number; grain: number; tint: string | null; tintAlpha: number; desat: number }
export interface Look {
  name: string; description: string;
  sky: [string, string];                                     // zenith, horizon
  fog: { color: string; near: number; far: number } | null;
  ambient: { color: string; intensity: number };
  hemi: { sky: string; ground: string; intensity: number };
  key: { color: string; intensity: number; dir: V3 };
  rim: { color: string; intensity: number; dir: V3 };
  fill: { color: string; intensity: number; dir: V3 };
  ground: string; accent: string; accent2: string; ink: string; paper: string;
  shading: 'toon' | 'soft' | 'flat';
  outline: { color: string; width: number } | null;
  exposure: number; grade: Grade;
  palette: Record<string, string>;
}
export interface CompiledShot extends Shot {
  start: number; end: number; dur: number; _look: Look;
}
export interface Compiled { fps: number; width: number; height: number; duration: number; totalFrames: number; shots: CompiledShot[]; storyboard: Storyboard; timing: Timing }
