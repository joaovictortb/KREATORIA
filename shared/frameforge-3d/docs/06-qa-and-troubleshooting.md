# 06 · QA and troubleshooting

## The review loop (steps 7-8 of the workflow)
1. `npm run validate` → fix every ERROR; read warnings (shots too short/long, missing camera).
2. `npm run check` → fixes for heads off-screen / in the caption zone / hero too small / camera inside a prop.
3. `npm run sheet -- --step=3 --cols=5` → open `out/sheet.jpg`. Judge every cell with this checklist:
   - [ ] Is the subject of the line visible and large enough (hero ≥ ~25% of frame height in medium shots)?
   - [ ] Is the face readable (eyes visible, not in profile) and above the caption zone?
   - [ ] Is the picture different from the previous shot (env, framing, camera)?
   - [ ] Is anything clipped by the frame, intersecting, floating (props not on the ground) or hidden behind another object?
   - [ ] Does the look suit the topic (mood, colour)? Is text legible (≥ ~40 px tall at 1080p)?
   - [ ] Is there depth (foreground/background), light direction and some motion cue (particles, steam)?
   - [ ] Do captions and UI overlap? (UI at y 12-16% or 60-72%).
4. `npm run still -- 4.2,9.8 --scale=0.75` for full-size inspection of the worst shots; fix; repeat.
5. `npm run draft`, watch pacing; then the final.
Sample later in a shot too: charts/anim usually look empty at the first frame. Use `still` at `shot.start + 70%`.

## Commands
`npm run doctor|library|validate|check|studio|cues` · `npm run still -- t1,t2 [--scale=.75] [--out=dir]` · `npm run sheet -- [--step=3 --cols=5 --scale=.4]` · `npm run draft` / `npm run render -- [--from=s --to=s --out=file --scale=1]`.
Env: `FF_CHROME` (browser path) · `FF_GL` (`angle|swiftshader|egl|vulkan`) · `FF_CONCURRENCY` · `FF_CHROME_MODE` (`headless-shell|chrome-for-testing`).

## Troubleshooting
| symptom | cause / fix |
|---|---|
| `Could not create a WebGL context` / blank frames | No GPU. Set `FF_GL=swiftshader`. In containers also run Chrome through `scripts/chrome-wrap.sh`: `FF_REAL_CHROME=/path/chromium FF_CHROME=<skill>/scripts/chrome-wrap.sh FF_GL=swiftshader`; if Chrome ships GL libs next to the binary, `FF_CHROME_LIBS=<dir>`. Re-run `npm run doctor`. |
| Browser download fails | No internet to Chrome's host. Install Chrome/Chromium and set `FF_CHROME`. |
| `unknown prop/env/pose/mood…` | Run `npm run validate`; it suggests the nearest valid name. `npm run library` lists everything. |
| `word "x" is not in line n` | The word must appear in that line's spoken text (prefix match). Check `public/data/words.json`. |
| `shot … starts at X but the next shot starts at Y` | `at` times out of order; shots must follow the narration order. |
| Characters/props missing | They are outside the camera, behind it, or `from`/`until` hide them. Use `check` and a still. |
| Text looks like a fallback font | Fonts load from `public/fonts`; keep the folder. |
| Shadows flicker/acne | `quality: "high"`; or move big flat props 0.01 above the floor. |
| Render very slow | Software GL: see SKILL.md §3. Reduce: `quality: "draft"`, `--scale`, fps 24, fewer particles, chunked renders; or export to a GPU machine. |
| No audio in the video | `public/data/mix.wav` missing: `npm run cues && python3 tools/audio/mix.py public`. (A 404 for it in logs just means no audio yet.) |
| Voice sounds off / timing wrong | Re-run `voice.py` then `words.py`; or use your own recording: `words.py --audio your.wav`. |
| Out of memory | Lower `FF_CONCURRENCY` to 1; reduce `--scale`. |
| Black/odd sky | Check the Look's `sky`; override with `env.skyTop/skyBottom`. |
| Metal looks brown | Metals are self-lit by design; use `opts.emissive` to tint, or non-metal colours. |

## Ethics/safety QA before delivery
Sources listed · numbers re-computed · hypotheticals labelled · no gore · no real faces/brands · assumptions stated · disclaimer for medical/finance.
