# 04 · Camera and motion

All camera moves are pure maths (`src/engine/stage/rigs.ts`), so `npm run check` can test framing without rendering.

## Rigs
| rig | what it does | key params |
|---|---|---|
| `static` | fixed camera looking at `target` | `pos` or `dist` (default placed 0.7 right, 0.55 up, `dist` 5.6 in front of target) |
| `push` | dolly in toward the target | `dist` → `distTo` (default ×0.55); `pos` sets direction |
| `pull` | dolly out (reveal) | `dist` → `distTo` (default ×1.7) |
| `orbit` | circle the target | `radius`, `from` (deg), `angle` (sweep, deg), `height` |
| `pan` | camera fixed, view swings | `pos`, `target` → `lookTo` |
| `crane` | rise/fall while looking at target | `pos` → `to` |
| `track` | slide sideways alongside | `pos` → `to`, optional `lookTo` |
| `fly` | smooth spline through points | `keys: [{t, pos, look, fov?}]` (≥2) |
| `whip` | fast pan that settles (transition-like) | `pos`, `target` |
| `handheld` | static + organic shake | `shake` 0.2-0.6 |
| `topdown` | straight down | `dist` height |
| `pov` | eye-level from `pos` | `pos`, `target` |
| `dutch` | tilted frame (unease) | `roll` default 8° |
Any rig accepts `fov`/`fovTo` (zoom while moving), `shake`, `roll`, `ease`.

## Lenses (fov)
28-32 wide/dramatic, environments and chase · 38-42 normal (default 40) · 24-30 tele/compressed for hero close-ups (move camera farther, lower fov) · animate `fovTo` 8-10° lower than `fov` for a subtle push without moving.

## Shot grammar (alternate these)
- **Establishing** (wide, env visible, `push` or `crane`) at the start of every new place.
- **Hero medium** (target `id.chest`, dist 4.5-6.5, `orbit` or `push`) for dialogue/thought.
- **Reaction close** (dist 3-4, fov 30, static or tiny push) on shock/wonder.
- **Insert** (prop fills frame: chart, document, device, organ; `static`/`orbit`) where info is delivered.
- **Reveal** (`pull`, `crane` up, or `pan` to the new object).
- **Impact** (`handheld` + `flash`), **unease** (`dutch` + slow push), **scale** (`crane` up from the hero to the city).

## Pacing
Short (9:16) 1.5-3 s/shot; long-form 3-6 s/shot, 8 s max for set-pieces (charts growing). A shot longer than ~6 s needs internal change (camera move + keyframed action + UI).

## Framing rules the checker enforces
- Heads inside the frame at all sampled times; face not in the bottom caption zone; hero not tiny (<10% of frame height) when it is the focus; camera not inside a prop.
- For `lookAt` and head turns: the engine clamps head yaw to ~43°. Rotate bodies ≤ ~20° off the camera for readable eyes; for a profile, accept less expressive eyes.

## Transitions
Default `dip` (0.16 s soft dip). `cut` for fast montage. `flash` for impacts/reveals. `fade` (0.5 s) for time jumps/chapter changes. Match-cut idea: end shot A and start shot B with the same shape (coin → moon).
