# 07 · Extending the engine

Everything custom lives in `src/custom/index.tsx` (already imported). Never edit `src/engine` for a single video.

## Add a prop
```tsx
import { registerProp } from '../engine/core/registry';
import { Solid, Glow } from '../engine/stage/materials';
registerProp('windTurbine', ({ p, t, look }) => (
  <group>
    <Solid kind="cyl" args={[0.08, 0.16, 3.4, 12]} color="#eef1f6" look={look} pos={[0, 1.7, 0]} />
    <group position={[0, 3.45, 0.2]} rotation={[0, 0, -t * (p.speed ?? 1.2)]}>…blades…</group>
  </group>
));
```
Then `{ "type": "windTurbine", "pos": [3,0,-4], "speed": 1.5 }`. `p` = the storyboard entry (any option you read), `t` = seconds in the shot (already × `timeScale`), `look` = the active Look.
**Rules**: draw only from `t` (no `useFrame`, `Math.random`, `Date.now`, state, async); build with `Solid` (`kind`: sphere box rbox cyl cone capsule torus plane circle ring dodeca icosa octa) so shading/outlines follow the Look; `Glow` for light halos; `TextPlane` for text; sit on y = 0; keep geometry modest (thousands of meshes slow software rendering).

## Add an environment / effect / full-shot scene
`registerEnv('name', ({e, t, look}) => …)` · `registerFx('name', ({f, t, dur, look}) => …)` · `registerScene('Name', ({t, dur, look, data}) => …)` used as `"custom": "Name", "customProps": {…}` for a shot that you design entirely yourself (cameras still come from the shot).

## Add a character preset, pose, mood
`src/engine/characters/presets.ts`: add to `PRESETS` (fields in `FigureSpec`), to `POSES` (function of time returning joint angles: `bodyY, lean, twist, sway, headX/Y/Z, sit, armL/armR {out,fwd,el}, legL/legR {fwd,out,knee}`; radians) or to `MOODS` (eye/brow/mouth numbers). Adding to these shared tables is fine when a whole series needs it.

## Add a Look
`src/engine/core/looks.ts`: copy a block in `LOOKS`; set sky, fog, lights, shading, outline, exposure, grade, palette; it appears in `npm run library` and `validate`.

## Non-human characters
A `blob` preset (`headStyle: "blob"`) gives any "thing" a face and arms (coins, cells, mascots). For animals/vehicles with life, compose `Solid` shapes in `src/custom` and animate with `t` (legs = `Math.sin(t*6)`).

## 3D models (.glb)
Put files in `public/models/`; in a custom prop use R3F `useLoader(GLTFLoader, staticFile('models/x.glb'))` inside `<Suspense>` (Remotion waits for loads). Test with a still before a render. Only use models you have the rights to.

## Audio
Own music: `script.json` `"music": "audio/track.mp3"` (copy into `public/audio/`). Own narration: record to wav, `python3 tools/audio/words.py public --audio file.wav`.

## 9:16 Shorts
`meta.width: 1080, meta.height: 1920`; move cameras closer (`dist` -25%), keep hero centred (`offset` x≈0), captions `position: "center"` or bottom with larger size, UI at y 14 and 70.
