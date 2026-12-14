# 03 · Niche playbooks: how the same engine becomes any kind of video

Never start from "what did the last video use". Start here, pick the row, then adapt to the specific topic. Each playbook lists the **look, worlds, cast, hero props, visual metaphors, camera, pacing, UI, sound** and the **pitfalls**. Mix rows when a topic crosses niches (a finance story about a historical bubble = `parchment` look for flashbacks + `gold-finance` for the numbers).

## Quick table
| Niche | Look | Worlds (env) | Cast | Signature props | Camera feel |
|---|---|---|---|---|---|
| Science / physics | `clinical`, `deep-space` | studio, lab, space, void | scientist, student, robot | atom, molecule, flask, planet, earth, dna, screen | slow orbit, push into the phenomenon |
| Human body / medicine | `bio-glow`, `clinical` | tunnel, studio(halo), lab | doctor, hoodie (as "you") | heart, lungs, brain, neuron, bloodCell, virus, cell, bone | travelling shots, handheld shake inside vessels |
| Mystery / true crime | `noir` | street, room, ocean, void | detective, hoodie (dark colour) | evidenceBoard, caseFile, flashlight, magnifier, key, padlock, lamp | slow push, dutch, handheld, fog |
| Psychology / self-improvement | `pastel-play`, `warm-night` | room, studio, landscape | hoodie, student, kid, businesswoman | thoughtBubble, mirror, maze, puzzle, lightbulb, scale, door | medium + close reactions, gentle orbit |
| Wealth / finance / business | `gold-finance`, `clean-day` | city, studio(wall), void(grid) | businessman, businesswoman, hoodie (gold) | barChart, lineChart, pie, coinStack, vault, piggyBank, gem, scale, arrow | crane up on growth, push on charts |
| "What if" scenarios | `warm-night` → any | room, street, landscape, space | hoodie "you" + extras | the premise object (watch, door, button), clock, hourglass | wide→close escalation, one wow shot |
| History / ancient / biography | `parchment`, `golden-hour` | ancient, landscape, room | pharaoh, king, knight, pirate, worker | castle, pyramid, column, boat, signpost, scroll(text) | wide orbits, pull-back reveals |
| Space / cosmology | `deep-space` | space, void | astronaut | planet, rocket, moon, sun, earth, star | long slow pans, scale reveals |
| Tech / AI / future | `neon-city` | void(grid), city, lab | robot, hoodie | screen, laptop, phone, sign, lineChart | fast pushes, whips |
| Nature / animals / climate | `golden-hour`, `ocean-deep` | landscape, ocean(underwater), studio | explorer, kid | tree, bush, rock, cloud, boat, earth | tracking, crane |
| Kids / education | `pastel-play`, `clean-day` | studio, landscape, room | kid, robot, blob | balloon, book, star, sphere/box blocks, lightbulb | bouncy pushes, bright, big expressions |
| Storytelling / drama | any | room, street, landscape | presets by role | props from the story | cinematic: establishing → medium → close |

## Playbooks

### Science / physics
Metaphor, not lecture: show the thing (atom with orbiting electrons, molecule rotating, planet) and a **scale device** (camera `crane`/`pull` from hero to the object; `counter` with units). Use `counter`/`bar` for measured values, `timeline` for steps in time. Keep the hero as the curious observer (mood `wonder`, `lookAt` the object). Pitfalls: too many props, no variation; always label units.

### Human body / medicine
Alternate **presenter** (doctor in `lab`/`studio` with a prop) with **inside** shots (`tunnel` + `bloodCell`/`virus`/`neuron`). Show processes as flow: `tunnel` speed = blood speed; `neuron` pulse = signal; `heart` `bpm`. No gore: show disease/injury with glow, colour change, x-ray look, cells. `counter` for rates (bpm, breaths), `bar` for percentages. Disclaimer in the last line/description for medical topics.

### Mystery / true crime
`noir` look, one hard light, fog (`fx fog`), rain. Reveal clues **one at a time** (`evidenceBoard` strings draw in with `start`; `caseFile` stamps). Use `dutch`/`handheld` for unease and a final `pull` to an empty scene. Stick to documented facts; present theories as theories; no real victims' faces; no speculation naming living people. Pitfalls: everything dark-on-dark: keep a readable rim light and an accent red for the key clue.

### Psychology / self-improvement
Make invisible things visible: `thoughtBubble` text, `mirror`, `maze` (confusion), `puzzle` (building understanding), `lightbulb` (insight), `scale` (trade-offs), `door` (choice). Hero shows the feeling through **moods** and keyed mood changes. Warm, soft looks; close-ups on faces; slower pacing. State research claims carefully ("studies suggest"). Avoid diagnosing; recommend professional help when relevant.

### Wealth / finance / business
Numbers must be right and assumption-labelled (compute in code, put the formula in `sources`). Metaphors: `coinStack` height = amount, `lineChart` = growth, `pie` = split, `vault` = payoff, `hourglass` = time, `scale` = risk/reward. `counter` for amounts (`format: money|compact`), `timeline` for years. Crane up on growth shots. Close with an honest caveat ("not financial advice"). See `examples/finance-ten-dollars-a-day`.

### "What if" scenarios
Open on the premise as a single clear image; escalate one consequence per shot; **one catch/twist** shot (the unexpected consequence) with a strong visual switch (look/colour/`grade desat`, `timeScale: 0` for frozen worlds, `flash`); last shot re-frames the opening. Use `ui timer/counter` for the clock and numbers. Hypothetical physics: label as hypothetical.

### History / ancient / biography
`parchment` or `golden-hour`; `ancient`/`landscape` envs; period presets (pharaoh, king, knight, pirate, worker). Use `timeline` ui for dates, `sign`/`text` props for names/places, `column`/`pyramid`/`castle` as set dressing. Wide orbits and pull-backs; avoid anachronism; show cultures respectfully (no caricature, no stereotyped skin/props). Cite museums/encyclopaedias in `sources`. See `examples/mystery-mary-celeste` for a documented historical mystery.

### Space / cosmology
`deep-space`, env `space`, tiny hero (astronaut) vs. huge planets for scale; slow `pan`s; `counter` distances (`compact`: "4.2 light years"). Keep the sun as a hard key (look does it). Add `orbitRing`, `sparkles`. Scale shots: `pull` from the hero to the whole planet.

### Tech / AI / future
`neon-city` with `void`+grid; `screen`/`laptop`/`phone` props with text; robot preset; faster cutting; `whip` and fast `push`; `lineChart` for adoption curves; neon `sign` for chapter beats. Avoid real brand logos.

### Nature / animals / climate
`golden-hour`/`ocean-deep`; `landscape` with many trees, `ocean{underwater:true}` with bubbles; explorer preset for the human viewpoint; `earth`, `cloud`, `sunrays`; `counter` for degrees/percentages. Animals are not in the preset list: build simple ones in `src/custom` from `Solid` shapes (`docs/07`) or use `blob` mascots.

### Kids / education
`pastel-play`/`clean-day`; big readable faces (mood changes every beat), bounce (`bob`), `balloon`, `star`, letters via `text`/`sign` props, bright accent colours; short sentences; 9:16 or 16:9 both fine. No scary lighting.

### Storytelling / drama
Design a small cast with distinct silhouettes (hat/hair/colour), consistent worlds per location (`sets` kits), establishing → medium → close grammar, mood keys on dialogue beats, `talk` on the speaking character, `lookAt` between characters. Use music-only sound (`bed`) and soft effects.

## Inventing a new niche (when it is not in the table)
Answer five questions and write the answers as the design brief:
1. **Mood** in three words → pick the `look` (or add one to `core/looks.ts`).
2. **Where** does it happen? → 2-4 envs; add a custom env if none fits.
3. **Who** (roles, silhouettes)? → presets + colours; at most one recurring hero.
4. **What objects carry the ideas**? → props; if missing, compose from `Solid` shapes in `src/custom`.
5. **What number/comparison/process must be shown**? → a UI insert or a chart prop.

## Variety checklist (apply to every video)
≥ 3 different envs · ≥ 4 different camera rigs · both a close-up and a wide · at least two different cast poses and moods per character · a UI insert wherever there is a number · one "wow" shot (scale reveal, flash, time-stop, colour switch) · last shot rhymes with the first.
