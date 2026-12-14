# FrameForge 3D

A reusable AI animation system for Claude. Give Claude a topic or a script; it writes a storyboard and the bundled engine (Three.js through Remotion) renders a polished 3D animated video, frame by frame. One system, any niche: science, human biology, mystery, psychology, wealth and finance, "what if" scenarios, history, space, tech, nature, kids, storytelling.

## Install (any Claude account)
1. Make sure Three.js and Remotion are available in that Claude (the engine uses `remotion`, `@remotion/three`, `three`, `@react-three/fiber`; setup installs anything missing).
2. Upload this ZIP as a skill (Settings → Capabilities → Skills), or upload it into a chat and say: **"Install this skill."**
3. Claude runs `scripts/setup.sh`, then asks you for your topic. That's it.

## Use
Just ask, for example:
- "Make a 90-second 3D explainer: what happens inside your body in one minute."
- "Turn this script into a 3D animated video." (paste the script)
- "A noir mystery short about the Mary Celeste, 16:9."
- "What if you invested $10 a day for 40 years? Finance look, gold theme."
Claude will confirm the plan, check facts, write `script.json` + `storyboard.json`, validate and check framing, show you a contact sheet of every shot, then draft and render.

## What is inside
| folder | purpose |
|---|---|
| `SKILL.md` | the instructions Claude follows (workflow, rules, render guidance) |
| `template/` | the Remotion + Three.js project copied for every video: characters, 11 environments, 90 props, 14 effects, 13 camera rigs, 12 looks, charts, captions, sound |
| `examples/` | three complete projects in different niches, each with a preview sheet |
| `docs/` | storyboard schema, niche playbooks, camera guide, library reference, QA/troubleshooting, extending |
| `scripts/` | `setup.sh`, `new-project.sh`, `export-project.sh`, `chrome-wrap.sh` |

## Honest notes
- **Rendering speed depends on the machine.** With a GPU it is fast. In a CPU-only environment each 1080p frame can take seconds, so Claude previews with stills and contact sheets, renders drafts, and can export the finished project (`scripts/export-project.sh`) for a full-quality render on your own computer (`npm install && npm run render`).
- The look is **stylised 3D** (toon shading, ink outlines, soft shadows, glow), not photoreal.
- Free local narration (Kokoro) and word timing (Whisper) are optional (`setup.sh --voice`, ~0.9 GB); you can use your own recording or captions-only.
- Facts, numbers and sources are checked by Claude each time; read the `sources` in `script.json` before publishing.
