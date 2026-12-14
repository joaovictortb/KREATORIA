# 01 · Workflow in detail

SKILL.md has the step table. This file has the checklists and wording that make each step good.

## Intake (one message, defaults pre-filled)
Ask everything at once, propose answers, let the user just say "go":
1. **Topic + angle** ("What if you invested $10/day?" is a topic; "show compounding as a growing curve, calm tone" is an angle).
2. **Format**: Short 9:16 (set `meta.width: 1080, meta.height: 1920`; re-aim cameras closer) · 16:9 (default 1920×1080) · length target.
3. **Voice**: local narrator (`am_michael` calm male, `bm_fable`/`bm_george` British, `af_heart` warm female, `am_onyx` deep) · user's own recording (give `words.py --audio`) · captions-only.
4. **Tone/look**: suggest the look from `05-library.md` that fits; say why.
5. **Recurring hero?** (default: the ink-black "hoodie" stick hero in a topic colour).

## Research
- Search the web; prefer primary sources (agencies, museums, journals, encyclopaedias). Record each in `script.json` `"sources"`.
- Numbers: compute with Python, show the formula in `sources`. State assumptions in the narration ("assume seven percent a year").
- Contested or unsolved topics: present theories as theories. Mystery/true-crime: stick to documented facts, no accusations of real living people, respect victims.
- Medicine/finance/law: general education only, say so in the last line or description.

## Writing the script (the part that decides quality)
- **Line = cut.** 8-20 spoken words. Each line gets exactly one new picture idea. If a line needs two pictures it is two lines.
- **Structure**: hook (a question or an unsettling fact) → stakes/premise → 4-7 escalating beats, each with a visual metaphor → twist/catch or payoff → one-line takeaway that re-frames the opening.
- **Spoken English**: contractions, short sentences, no parentheses. Write numbers as said. Avoid "As we can see".
- **Pacing**: Shorts ≈ 2.5 words/s with a cut every 1.5-3 s; long-form 2.2-2.6 words/s with a cut every 3-6 s.
- Do not write "[camera pushes in]" in the script; that belongs in the storyboard.

## Design brief (say it to the user in ~6 lines)
```
Look: gold-finance (navy + gold, glass towers)        Hero: yellow-hoodie stickman "you"
Worlds: city (hook) → studio w/ wall (math) → void+grid (rate) → vault in city (payoff) → landscape golden-hour (lesson)
Visual metaphors: coins stack = deposits · line chart = compounding · vault = payoff · pie = what time added · hourglass = time
Camera: slow push on hero, crane up on charts, orbit on the payoff
UI: counters for $ amounts, timeline for years, big title in shot 1
Sound: soft whoosh on cuts, ding + sparkle on the payoff
```

## Storyboarding method
For every line, answer in order: (1) *What is the one thing the viewer must see?* → prop/chart/character reaction. (2) *Where are we?* → env (change it at least every 3-4 shots). (3) *Who is on screen and what do they feel?* → cast with pose + mood. (4) *How does the camera move?* → rig. (5) *Does a number or comparison appear?* → ui counter/bar/timeline. (6) *Which word triggers the picture?* → `"at": {"line": n, "word": "…"}` for events inside a line.
Frame the hero at the left third and the object of the line at the right third (camera `offset` shifts the target); keep faces above the caption zone.

## Quality bar (a viewer should feel)
- Something moves in every frame (camera drift, steam, particles, character breathing). Static = dead.
- Each cut changes composition: alternate wide / medium / close / insert, and alternate camera rigs.
- Colour is a message: one accent colour for "the thing that matters" across the whole video.
- The last shot rhymes with the first (same place, changed state).

## Delivery text
Title (≤ 70 chars, curiosity + specific), description (2-3 lines + sources), 5-8 hashtags, cover frame (`npm run still -- <t>`). List assumptions ("7% is an assumption, not a promise").
