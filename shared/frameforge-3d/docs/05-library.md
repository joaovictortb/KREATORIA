# 05 · Library reference (run `npm run library` for the live list)

All sizes are metres; props sit on y=0 around their own origin. `color` overrides the Look. `opts` on box/sphere/cylinder/cone passes material options (`{emissive, glow, glass, opacity, metal, rough, shading}`).

## Looks (meta.look / shot.look)
warm-night (lamp vs blue night; stories, what-if) · clean-day (bright friendly; explainers, kids, finance basics) · golden-hour (low sun; history, nature) · noir (dark, red accent; mystery) · neon-city (magenta/cyan; tech, future) · deep-space · bio-glow (organic reds + cyan; body) · parchment (sepia; history) · clinical (white/teal; science, medicine) · pastel-play (soft toys; kids, psychology) · gold-finance (navy + gold) · ocean-deep. A Look sets sky, fog, lights, shading (`toon|soft|flat`), outline, exposure, grade (saturation/contrast/vignette/grain/tint) and palette. Per-shot `grade` overrides the colour grade.

## Environments (shot.env)
| type | options |
|---|---|
| `studio` | `floor`, `skyTop`, `skyBottom`, `wall` (true or colour), `wallZ`, `grid`, `halo` (soft backlight, default on), `haloColor/Size/Opacity` |
| `room` | `wall`, `floor`, `time: night|day`, `window`, `windowX`, `rug`, `rugColor`, `shelf`, `lamp`, `lampX`, `width` |
| `street` | `time`, `lamps`, `count` (buildings) |
| `city` | `count`, `height`, `density` (lit windows), `time` |
| `landscape` | `trees`, `mountains`, `snow`, `ground` |
| `space` | `planet` (true or colour), `rocks`, `nebula` |
| `void` | `color`, `horizon`, `floor`, `grid`, `stars` |
| `tunnel` | `radius`, `speed`, `tint`, `cells` |
| `ancient` | `sand`, `pyramids`, `columns` |
| `ocean` | `underwater`, `water` (surface colour) |
| `lab` | `wall`, `floor` |

## Props
**Primitives**: `box {w,h,d,r}` · `sphere {r,lift}` · `cylinder {r,r2,h}` · `cone {r,h}`.
**Everyday**: `table {shape:round|rect,r,w,d,h}` · `chair {seat}` · `desk {w,d}` · `sofa` · `bed` · `lamp {kind:floor|desk,color,light,intensity}` · `cup`/`mug {liquid,steam}` · `bottle` · `book {angle}` · `laptop {screen,text}` · `phone {screen,text}` · `screen {w,h,text,screen,bg,lift,stand,textColor}` · `clock {r,speed,start,wall}` (hands move with time; negative `speed` runs backwards) · `door {open 0-1, swing, openStart, openEnd, light}` · `window {w,h,pane}` · `plant {pot}` · `frame` · `mirror` · `rug {r}` · `bench {w}` · `shelf {w}` · `lightbulb {on,color}` · `balloon`.
**World**: `tree {s,kind:round|pine}` · `bush` · `rock {r,seed}` · `cloud` · `house {roof,light}` · `building {w,h,d,lit,seed,density}` · `car` · `rocket {flame}` · `planet {r,bands,ring,ringColor,atmosphere,spin,tilt}` · `moon` · `sun` · `star {s}` · `pyramid {r,h}` · `column {h}` · `castle {roof}` · `boat {sail}` · `signpost {text}` · `fence {n}` · `streetlamp {light}` · `sunrays`.
**Data / money**: `barChart {values,labels,colors,max,w,h,grow,start,stagger,format}` · `lineChart {values,w,h,color,grow,start,min}` · `pie {slices:[{v,label,color}],r,tilt,start,explode}` · `coin {r,symbol,flat}` · `coinStack {n,r}` · `bill {text}` · `moneyBag` · `vault {open,swing,openStart,openEnd}` · `piggyBank {bounce}` · `gem` · `trophy` · `arrow {dir:up|down|left|right,len,start}` · `hourglass {start,over,sand}` · `scale {tilt}`.
**Mystery / mind**: `caseFile {text,stamp,angle}` · `evidenceBoard {items:[{text,color}],start}` · `flashlight {beam,spread}` · `magnifier` · `key` · `padlock` · `crystalBall` · `thoughtBubble {text}` · `speechBubble {text,w,h}` · `maze {n,cell,seed,start}` · `puzzle {start}`.
**Text in 3D**: `sign {text,w,h,bg,textColor,lift,glow}` · `text {text,w,h,lift,textColor,glow,glowColor}` (use `\n` for lines).
**Science / biology**: `atom {electrons}` · `dna {n,h,colorA,colorB,spin}` · `flask {liquid,level}` · `beaker {liquid,level}` · `molecule {kind:water|co2|methane,s}` · `heart {bpm,s}` · `brain {s,sparks}` · `cell {r}` · `bloodCell {s}` · `virus {s}` · `neuron {len,speed,lift}` · `bacteria` · `bone` · `lungs {s}` · `earth {s}`.
Placement fields on every prop: `pos rot scale anim from until enter exit id`.

## Effects (fx[], deterministic)
`dust snow embers bubbles sparkles rain confetti` (options `count`, `color`, `size`, `speed`, `z`) · `beam {r1,r2,h,color,opacity}` · `godrays` · `shockwave {over,r}` · `glow {size,pulse,opacity}` · `lightning {rate}` · `orbitRing {r,tilt,speed}` · `fog {n,color,opacity}`.

## Character presets
hoodie (ink-black head, the "stickman" hero; colour with `color`) · explorer · scientist · doctor · detective · businessman · businesswoman · astronaut · student · kid · king · athlete · worker · chef · elder · robot · blob (mascot, any "thing" with a face: coin, cell, germ) · pharaoh · pirate · knight. Skin tones: `skin: "#f1c9a5" | "#e8b896" | "#c68642" | "#8d5524" | "#5c3a21"`. Mix any field to make new people.
**Poses/clips**: idle talk walk run wave point point-up think shrug cheer shock hands-hips arms-crossed reach push slump hold-up dance look-around · seated: sit sit-talk sit-lean type sit-think sit-shock sleep. Seated poses need a `chair`/`bench`; set the character `pos` on the seat position.
**Moods**: neutral happy sad angry shock worried smug wonder sleepy laugh scared think determined sly blank.

## UI overlays
title · chapter · counter/stat · bar · timeline · timer · lowerthird · quote · list · callout · label (see `02-storyboard-schema.md`).

## Sound cues (`cues[].sfx`)
whoosh slide pop plop gulp boing bubbles sizzle sparkle thud slam tock zip alarm ding chirp chug stamp heartbeat inhale. Whoosh on each cut is automatic (`npm run cues`). Music: `script.json` `"music": "bed" | "none" | "audio/your-track.mp3"`.
