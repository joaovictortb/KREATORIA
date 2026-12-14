---
name: frameforge-3d
description: Turns any topic or script into a polished 3D animated video, frame by frame, using Three.js (React Three Fiber) inside Remotion. Works for any niche: science, human biology, history, mystery and true-crime, psychology, wealth and finance, "what if" scenarios, tech, nature, kids, storytelling. Use whenever the user wants a 3D animated explainer, story, documentary-style or "what if" video, a stickman/cartoon 3D film, an animated YouTube video or Short from a script or idea, or asks to install, set up or use FrameForge. Claude writes a storyboard in JSON; the bundled engine (characters with acting faces, 11 environments, 90 props, effects, cameras, looks, charts, captions, sound) renders it. Not for 2D slideshows or live-action editing.
---

# FrameForge 3D

A reusable animation system. **Claude does not hand-code each video.** Claude writes two small JSON files (the narration `script.json` and the visual plan `storyboard.json`) and the engine in `template/` turns them into a 3D video. Every frame is a pure function of time, so the film is built and can be checked frame by frame. The same engine serves any niche because the *look, world, cast, props, camera and effects are all choices in the storyboard*, not baked in.

Requires **Three.js and Remotion** (the user has them installed; the engine uses `remotion`, `@remotion/three`, `three`, `@react-three/fiber`). Everything else is in this folder.

## 0 · Installing (when the user says "install this" / first use)

The skill folder is read-only. Never edit it in place; projects are copies.

1. `bash <skill>/scripts/setup.sh` (add `--voice` for the free local narrator, ~0.9 GB). It checks Node 18+ (22 best), warms the npm cache and prints **All set**.
2. `bash <skill>/scripts/new-project.sh <name>` makes `~/frameforge-projects/<name>` and runs `npm install` there. Add `--example finance-ten-dollars-a-day` (or `biology-one-minute-inside-you`, `mystery-mary-celeste`) to start from a complete example.
3. In the project: `npm run doctor` renders a tiny 3D test frame and reports exactly what is wrong (browser, WebGL, packages) with the fix. **Run it once on every new machine/account.** If there is no GPU/browser: see `docs/06-qa-and-troubleshooting.md` (software GL, `FF_CHROME`, `scripts/chrome-wrap.sh`).
4. Tell the user it is installed and ask for the topic. Do not start rendering anything before intake (below).

## 1 · The workflow (follow in order; each step has a gate)

| # | Step | What you do | Gate |
|---|---|---|---|
| 1 | **Intake** | One message, defaults filled in: topic/niche, audience, length (30 s Short · 60-90 s · 3-10 min), aspect (16:9 default; 9:16 for Shorts), voice (local narrator `bm_fable`/`am_michael`, own recording, or captions-only), tone. If the user gave a finished script, skip to 3. | user confirms |
| 2 | **Research + facts** | Verify every claim with web search (primary/reputable sources). Put sources in `script.json` "sources". Flag hypotheticals as hypotheticals. Compute numbers with code, never by feel. | each number checked |
| 3 | **Script** | `script.json`: one `lines[]` entry per **cut** (a picture change), 8-20 words, spoken style, numbers written as said ("seven hundred and twenty-nine thousand"). Hook in line 0, payoff last. | reads aloud well |
| 4 | **Design brief** | Decide and tell the user in 6 lines: **look** (`docs/05-library.md`), **cast** (preset + colour + recurring "hero"), **worlds** (env per beat), **visual metaphor** per idea, **camera language**, **UI inserts** (counters/charts/timers). Use `docs/03-niche-playbooks.md` for the niche. Get a thumbs-up on big choices. | user ok |
| 5 | **Timing** | Voice: `tools/audio/py tools/audio/voice.py public` then `words.py public` (local Kokoro + Whisper). No voice: `python3 tools/audio/estimate.py public` (estimated timing, captions-only/own recording). | `public/data/lines.json` + `words.json` exist |
| 6 | **Storyboard** | `public/storyboard.json`: one shot per line (or per 2-4 s). Pin pictures to spoken words with `{"line":3,"word":"freezes"}`. Schema: `docs/02-storyboard-schema.md`. | |
| 7 | **Validate + frame-check** | `npm run validate` (every type/preset/pose/mood/rig/reference exists, with did-you-mean) and `npm run check` (projects every character through the real camera path and reports heads off-screen, faces in the caption zone, too-small subjects, camera inside props). Fix everything. | both clean |
| 8 | **Look at it** | `npm run sheet -- --step=3 --cols=5` → `out/sheet.jpg`; open it and **judge each frame** against the checklist in `docs/06-qa-and-troubleshooting.md`. Then `npm run still -- 4.2,9.8 --scale=0.75` for full-size looks at problem shots. Iterate until a viewer would not wince. | |
| 9 | **Sound** | `npm run cues` then `python3 tools/audio/mix.py public` → `public/data/mix.wav` (voice + soft effects + music bed, ducked). | |
| 10 | **Draft** | `npm run draft` (half size, fast codec). Check pacing, cuts, caption timing. | |
| 11 | **Final** | `npm run render` → `out/video.mp4`. **Check speed first** (below). | |
| 12 | **Deliver** | Present `out/video.mp4`, a cover still, title/description/hashtags. Mention sources and any assumptions. If the render was drafted/limited, say so plainly and offer `scripts/export-project.sh` for a full-quality render on a GPU machine. | |

Never claim something rendered or looks right unless you opened the stills. Show the user the contact sheet before the long render.

## 2 · Hard rules

- **Data, not code.** Use the storyboard. Only write TSX in `src/custom/` (see `docs/07-extending.md`) when the library truly lacks something; never edit `src/engine` for one video.
- **Frame-pure.** Nothing may depend on wall-clock, `Math.random`, `useFrame` or state. All motion is a function of `t` (the engine and `src/custom` examples show how).
- **Pick, don't default.** Do **not** reuse one look/cast/world for every video. Choose per topic using `docs/03-niche-playbooks.md`: a finance video must not look like a horror video. Vary environments across shots, change camera rigs shot to shot, use a UI insert wherever a number, comparison or process appears.
- **Pictures explain the line.** Every shot = a concrete visual for what is being said (object, chart, character reaction), not a pretty background. Never a static camera for more than ~3 s unless it is deliberate.
- **Faces stay readable.** Keep every face within ~45° of the camera; leave the bottom ~20% of the frame (caption zone) clear of faces; heads must not leave the frame (`npm run check` enforces it).
- **One hero.** Define recurring characters once in `storyboard.cast` and reuse via `"ref"`, same colour all video. Side characters: other presets.
- **Facts and safety.** Real science/history only, sourced. Hypotheticals labelled. No gore (injury/illness shown abstractly: glow, x-ray, cells), no real people's faces, no copyrighted characters/logos, no hateful stereotypes. Finance content: educational, state assumptions, "not financial advice". Medical: general information, not diagnosis.
- **Originality.** The look references the user supplied (stickman "what if" channels) inspire *format and mood only*; never copy another channel's script, characters or branding.
- **Respect the machine.** Do not render the final video until validate/check/sheet are clean (renders are the slow part).

## 3 · Render speed (be honest about it)

Remotion renders every frame in a browser. With a **GPU** (user's laptop/desktop): fast (≈0.1-0.5 s/frame). In a **CPU-only container** (software GL): ≈1.5-6 s/frame at 1080p, so a 60 s film at 24 fps (1440 frames) can take hours. Therefore:
- Default `fps` 24 (the storyboard default); use `quality: "draft"` in `meta` for drafts (no shadows).
- Always preview with stills and sheets (seconds each), then a `--draft` render (half resolution).
- Render in chunks: `npm run render -- --from=0 --to=20 --out=out/p1.mp4`, then the next range; join with `ffmpeg -f concat`.
- If the environment is slow, finish the project (script, storyboard, sound, validated, stills approved) and give the user the project via `scripts/export-project.sh` plus the exact command to render locally. A reviewed, ready-to-render project is a valid deliverable; say so rather than pretending.
- Set `FF_CONCURRENCY` (default 2) to the number of CPU cores/2 on multi-core machines.

## 4 · Where things are

`docs/01-workflow.md` extended checklists and prompts · `docs/02-storyboard-schema.md` every field · `docs/03-niche-playbooks.md` how to adapt to each niche · `docs/04-camera-and-motion.md` rigs, pacing, transitions · `docs/05-library.md` looks, environments, props with options, effects, UI, cast · `docs/06-qa-and-troubleshooting.md` · `docs/07-extending.md` · `examples/` complete projects with previews · `template/` the project that gets copied · `npm run library` lists the live catalogue.
