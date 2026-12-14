# 02 · Storyboard schema (`public/storyboard.json`)

Validate any time with `npm run validate`; the error messages name the shot and suggest the right word.

```jsonc
{
  "meta":  { "title": "…", "look": "gold-finance", "fps": 24, "width": 1920, "height": 1080,
             "quality": "standard",            // draft (no shadows, fastest) | standard | high (2048 shadow map)
             "captions": { "style": "karaoke", "position": "bottom" },   // or false; style: karaoke | minimal; position: bottom|center|top
             "fadeIn": 0.5, "fadeOut": 0.9, "tail": 0.6, "audio": "data/mix.wav" },
  "cast":  { "you": { "preset": "hoodie", "color": "#f5c04a" } },        // recurring characters (reuse with "ref")
  "sets":  { "cafe": { "env": {"type":"room"}, "props": [ … ], "fx": [ … ] } },   // reusable scene kits (shot: "set": "cafe")
  "shots": [ { … }, { … } ]
}
```

## Time: `At` and `When`
- Shot start `at`: `{ "line": 3 }` · `{ "line": 3, "word": "freezes" }` · `{ "line": 3, "end": true }` · `{ "t": 12.5 }` · add `"offset": -0.1` to nudge. The first shot always starts at 0. Shots must be in time order; each runs until the next starts.
- Inside a shot, times (`from`, `until`, keyframe `t`, `ui.from`, `cues.at`) are **seconds from the shot start**, or an `At` object to pin to a spoken word.
- A word is matched by prefix, case-insensitive, first occurrence in that line. A missing line/word is a clear error.

## Shot
| field | meaning |
|---|---|
| `id` | unique name (used in errors, stills, `focus`) |
| `at` | start (above) |
| `look` | override the film's look for this shot |
| `env` | `{ "type": "room", …options }` (default `studio`): see 05-library |
| `set` | merge a `sets` kit (props/fx/cast/env) then add this shot's own |
| `cast[]` | characters (below) |
| `props[]` | objects: `{ "type": "table", "pos": [x,y,z], … }` |
| `fx[]` | effects: `{ "type": "sparkles", "count": 40 }` |
| `ui[]` | 2D overlays: `{ "type": "counter", "label": "…", "value": 3650, "format": "money", "from": 0.5 }` |
| `camera` | rig + params (below + 04-camera-and-motion) |
| `cues[]` | sound cues: `{ "at": {"line":3,"word":"slam"}, "sfx": "thud", "gain": 0.6 }` → `npm run cues` |
| `focus` | id of the subject that must stay framed (frame-check) |
| `flash` | time or list of times for a white flash (impacts, reveals) |
| `transition` | `dip` (default, soft 0.16 s dip) · `cut` · `flash` · `fade` |
| `timeScale` | scales looping animation (steam, spin, particles); `0` freezes the world (time-stop) while keyframes still run |
| `grade` | per-shot colour grade `{ "desat": 0.9, "tint": "#7fd6e8", "tintAlpha": .2, "vignette": .6, "saturate", "contrast", "brightness", "hue", "grain" }` |
| `caption` | `false` hides captions for this shot |
| `custom` / `customProps` | render a scene you registered in `src/custom` |

## Every placed element (cast, props, fx)
`id`, `pos [x,y,z]` (metres; y up; ground y=0; default camera looks toward −z so +z is toward the viewer), `rot` (degrees: a number = yaw around y, or `[x,y,z]`), `scale` (number or `[x,y,z]`), `from`/`until` (appear/disappear), `enter` (`pop|rise|drop|grow`) / `exit` (`pop|sink|fall`), and `anim`.

### `anim`
```jsonc
"anim": { "keys": [ { "t": 0.8, "pos": [1,0,0], "ease": "out" }, { "t": 2, "pos": [3,0,-2], "rot": 90, "scale": 1.2, "mood": "shock", "pose": "run" } ],
          "spin": [0,1.5,0],  // rad/s around x,y,z      "float": 0.15  "bob": 0.05  "sway": 0.1  "pulse": 0.08
          "orbit": { "radius": 2, "speed": 1, "axis": "y", "center": [0,1,0] } }
```
Keyframes start at t=0 from the element's base pose and ease (`linear in out inout back elastic bounce hold`) to each key; unset fields inherit. `mood`/`pose` on a key switch at that key's time with a smooth cross-fade (the way to act).
Characters turn to face their direction of travel only if you set `rot` in keys; give `rot` explicitly when they walk.

## Cast member
`{ "ref": "you" }` (from `storyboard.cast`) or inline. Fields: `preset`, `height` (m, default 1.8), `color` (outfit/top colour), `top`, `bottom`, `shoes`, `skin`, `headStyle` (`ink|skin|box|blob`), `limbs` (`stick|tube`), `build` (`bean|slim|broad|round`), `hair` (`short|long|bun|spiky|curly|none`), `hairColor`, `hat` (`cap|beanie|tophat|fedora|hardhat|crown|chef|headband`), `hatColor`, `glasses` (`round|shades|goggles`), `extra` (string or list: `labcoat coat apron tie scarf backpack cape hood helmet beard`), `extraColor`, `holding` (`{ "type":"cup", "pos":[…], "rot":[…], "scale":.5 }` shown in the right hand), `mood`, `pose`, `lookAt` (id of a prop/cast, or `"camera"`), `look` `[x,y]` (-1..1 pupil direction), `talk` (`true` or `[from,to]`), `seed` (desync blinking), `anim`.
Poses/moods/presets: `npm run library`.

## Camera
`{ "rig": "push", "target": "you.chest" | [x,y,z], "offset": [dx,dy,dz], "dist": 6.5, "distTo": 4.5, "fov": 40, "fovTo": 34, "ease": "inout", "shake": 0.3, "roll": 0 }` + rig specifics in `04-camera-and-motion.md`. `target` ids: a cast/prop `id`, optionally `.head`, `.chest` (cast default), `.feet`.

## UI overlays
Common: `from`, `until`, `x`/`y` (percent of the frame, default centre), `accent`, `color`. Types: `title {text, size, y, upper}` (*word* in asterisks = accent colour) · `chapter {label,text}` · `counter {label, value, start, format: int|money|compact|percent|decimal, prefix, suffix, over, currency}` · `bar {label, value, max, suffix, width}` · `timeline {items:[{label,at?}], over}` · `timer {seconds, over, unit}` · `lowerthird {text, sub}` · `quote {text, by}` · `list {title, items, step}` · `callout {text}` · `label {text, size}`.
Keep bottom ~20% free for captions; put UI at y 12-16 (top) or 60-72.
