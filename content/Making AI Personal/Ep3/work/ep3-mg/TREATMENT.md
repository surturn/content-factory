# Episode 3 motion graphics: treatment (Part 1 pilot)

Style: Dark Tech Keynote (`dark-keynote`). Motion graphics under Sydney's own voiceover in
"Making AI Personal, Not Boring", Ep3 Part 1. Not a standalone film: 17 silent inserts, each
under 6 s (factory rule), cut into the 1080x1920 reel between the on-camera hook and outro.

## Brief (settled 2026-11-29)

- Style Dark Tech Keynote. Part 1 first as a pilot; Parts 2 and 3 after Sydney approves the look.
- Accent: caption yellow `#FFD400`, one accent only. Dark surfaces start from the logo cards'
  `#141416`. Type: the style's own (Inter, Inter Tight, JetBrains Mono).
- Silent: no foley, no music in the inserts. Sound design is a later pass (rules.md rule 5).
- Voice: Sydney's recording, already cut (`cuts/part1/`). No TTS. Word timings from
  `cuts/part1_beats.json`.
- Subtitles: the reel's own burned word-by-word captions (Arial Black on a dark plate, centred
  at 1180 px). The style's caption toast is not used. Graphics keep the band 1100 to 1260 px
  and the bottom third empty.
- Frame: 1080x1920 at **30 fps** (CLAUDE.md hard spec beats the style's 24 fps).
- Every figure on screen comes from the fact sheet in `EP3-scripts-and-clip-map.md`.

## Three candidate structures

1. **Zoom ladder.** Start on one S10 (8 GB) and climb: console, chip, rack, the 10,000 S10s
   one rack eats, the three makers, the three buyers, the 70% that goes to data centres, then
   back down to your one phone. Each rung is a new fact and a bigger frame.
2. **Side by side.** A permanent split: your phone on top, the AI rack below. Every line
   updates both halves. Clear, but the split halves the space for the numbers and fights the
   caption band.
3. **Countdown checklist.** A "what AI took" checklist that ticks through 12 items. Orderly,
   but it reads as a slide deck and has no scale.

**Chosen: 1, the zoom ladder.** The script is a scale story (8 GB to 288 GB to 17 TB to
10,000 phones), and the ladder makes that scale physical. It also gives one recurring
protagonist: **the S10 tile**, a small rounded tile labelled "S10 · 8GB", lit in the accent.
It is the viewer's own device. It is compared, multiplied into 10,000, squeezed by gadgets,
shrinks under a rising price, and is the last thing left lit.

## Logline and arc

Your phone's 8 GB looks like plenty, until the AI racks show up and eat the world's memory.

- Setup (L01 to L02): the S10 tile and a console tile. Memory is already half a cheap phone's
  cost.
- Turn (L03 to L07): the scale explodes. A chip holds 18 consoles, a rack holds 72 chips,
  and one rack eats almost 10,000 phones. The supply is sold out.
- Who (L08 to L10): three makers, three buyers, 70% gone to data centres, and every gadget
  fighting over the rest.
- Ending (L11 to L12): the price tag rises and the RAM shrinks. Everything puts itself away
  until one tile is left: yours.

## Benchmark

- **Product-keynote stat screens** (one number, one line, black stage) and **scale explainers
  on YouTube that compare one unit to a mass of the same unit** (one phone becoming thousands).
- Learn: one figure per screen, a unit the viewer owns (the phone) as the ruler, scale shown
  by pull-back rather than by a chart, numbers that land on the spoken word.
- Do not take: any channel's graphics, fonts, colours, layouts, sounds or shots.

## Layout rules (1080x1920)

- Focal zone: 240 to 1060 px. Key number centre about 560 to 700 px.
- Caption band 1100 to 1260 px: empty in every frame (the reel burns captions there).
- Bottom third (1280 px and down): stage, grid and vignette only.
- Top 200 px: no text (platform UI).
- Grid module 48 px, snapped. Transitions are UI expand and collapse, never fades.

## Shot list

Times are seconds inside each beat (from `cuts/part1_beats.json`). Words in quotes are where the
action lands.

| Beat | Dur | Framing and move | What happens | Why |
|---|---|---|---|---|
| L01 | 3.37 | Medium, locked. | Picks up from the Device care memory bar. Bar expands into a "budget phone parts cost" panel. Bar fills to 20% ("fifth" 0.87), then grows to 54% ("over half" 2.71). Number scrambles and locks. Mono label: COUNTERPOINT. | The screen recording's bar becomes our graphic: the match cut keeps the viewer's eye in one place. |
| L02 | 1.77 | Medium, locked, slight push. | S10 tile (8GB, accent) slides left. PS5 tile (16GB, neutral) drops in on "PS5" 0.29 and lands on "16" 1.09. | One comparison, read at a glance; short line, one action. |
| L03 | 5.00 | Close on a chip, then pull back. | Chip tile; "288GB" from glyph noise, locked on "288GB" 1.27 (accent). On "18" 2.93, 18 PS5 tiles fly into a 3x6 grid inside the chip (snap grid). | Signature move 1: number from glyph noise. The grid makes 18 countable. |
| L04a | 3.43 | Continuous pull-back (log space). | The chip shrinks into one slot of a rack. 72 chip tiles spawn by rule and snap into an 8x9 rack on "72" 1.79. Label "72 CHIPS · ONE RACK". | Accumulation by pull-back: scale grows out of one point. |
| L04b | 3.23 | Same framing, rack holds. | A memory band slides in under the rack and fills, "+17TB" locks on "17" 0.35. Label "HIGH-SPEED MEMORY". | Holds framing so only the new element moves. |
| L05 | 4.27 | Medium; freeze then stamp. | The rack and memory band freeze. A red "SOLD OUT" stamp lands with a 2-frame contact on "sold" 2.35. "2026" locks under it on "2026" 3.35. Mono label: AI MEMORY (HBM), ALL THREE SUPPLIERS. | Freeze: the one moment only a screen can stop. Red is the problem colour. |
| L06 | 5.73 | Extreme close-up on a comment box, locked. | Blinking caret in a comment field. "? S10s" in it. A 3, 2, 1 ring counts down over the line. On "pinned" 5.14 a pin badge (accent) snaps on. | The living element (caret) is the viewer's turn to act. |
| L07a | 3.93 | Medium, top-down plan. | Two wafers side by side: regular RAM (1 slice) and AI memory (3 slices) for the same capacity. Slices cut in on "three times" 1.75. Label "ABOUT 3× THE SILICON". | Plan view shows area, the thing the claim is about. |
| L07b | 3.63 | Signature: the S10 tile, then a whip pull-out into a field of tiles. | The S10 tile duplicates by rule, faster and faster (generated accumulation). Counter scrambles up and locks on "10,000" 2.39 as "ALMOST 10,000". Thousands of tiles, one still accent. | The emotional peak: your phone as the ruler for one rack. |
| L08 | 5.30 | Medium, locked; cards expand from points. | Three logo cards (Samsung, SK hynix, Micron, from `ram-ep3-logos/logos/`) expand on their names: 2.90, 3.80, 4.74. Header "MOSTLY THREE COMPANIES" on "three" 1.76. | Names land on the words; no chart, just who. |
| L09a | 4.40 | Medium, card expands from the left. | Microsoft card. "+$25B" from glyph noise, locked on "25" 1.91. Mono: 2026 CAPEX · COMPONENT COSTS · THE REGISTER. | One buyer per screen keeps each number readable. |
| L09b | 3.50 | Collapse, then the next card expands. | Meta card. "+$10B" locks on "10" 1.21. Mono: CAPEX · "PARTICULARLY MEMORY PRICING" · GIZMODO. | Same grammar as L09a: rhyme. |
| L09c | 4.37 | Same. | OpenAI card. "UP TO 40%" locks on "40%" 2.71. Mono: OF WORLD DRAM OUTPUT · LETTERS OF INTENT · REUTERS. | The fact sheet requires the "letters of intent" label; it is on screen here. |
| L10a | 4.60 | Medium, a ring chart is the one exception to "no charts". | A ring fills to 70% on "70%" 0.70 (white). Label "UP TO 70% · DATA CENTRES" lands on "centres" 4.02. Remaining arc stays dim. Mono: WSJ. | One number, one shape. No year on screen ("this year's" is spoken). |
| L10b | 4.17 | Push into the dim arc. | Phone (the S10 tile, accent), laptop, console and car tiles drop in on their names (0.29, 1.03, 1.61, 2.67) and jostle with a few px of tremble in the leftover arc. | Disorder: the rest is crowded. No "30%" on screen (not in the fact sheet). |
| L11 | 4.20 | Close on the S10 tile. | A price tag (red) rises above the tile on "pricier" 1.26. On "less RAM" 3.46 the tile's memory bar shrinks (no figure). | Ties the whole story back to the viewer's device. |
| L12 | 3.67 | Put-away to one tile. | Everything retracts one part per beat. On "not ignoring you" (2.51) only the S10 tile is left, lit in the accent, centred on black. Ends on that frame (the outro cuts in). | Ending echoes the opening: your one device, alone. Captions carry the words, so no title (the md's "black screen, white text" is the caption itself). |

## Beat sheet

The reel timeline (seconds) from `cuts/part1_beats.json`:
- 12.73: Device care recording.
- 15.00: L01.
- 18.37: L02.
- 20.13: L03.
- 25.13: L04a.
- 28.57: L04b.
- 31.80: L05.
- 36.07: L06.
- 41.80: L07a.
- 45.73: L07b.
- 49.37: L08.
- 54.67: L09a.
- 59.07: L09b.
- 62.57: L09c.
- 66.93: L10a.
- 71.53: L10b.
- 75.70: L11.
- 79.90: L12.
- 83.57: the outro cuts in.

## Cue map

No music in the inserts. The picture locks to **spoken words** instead of a bar grid. Every land
time in the shot list is a word start from Whisper, and the land happens on the frame of that
word, with a one-frame lead (the style's "start a beat early"). Pace varies:
- fast: L02, the L09 cards;
- held: L05 freeze, L06 caret;
- one acceleration: the L07b accumulation;
- one breath: L12.

## Sound design

| Section | Ambience | Foley | Music |
|---|---|---|---|
| All beats | none | none | none |

Silent by Sydney's choice. The voice track in the reel is the only sound. The later pass will
add the style's palette (felt ticks, glass taps, light-sweep shimmer) under the voice.

## Type and titles

- Inter Tight 600 for the giant numbers (tracking about -4.5%), white. The key number is in the
  accent only when it is the protagonist's.
- Inter for labels and headers.
- JetBrains Mono, small caps and wide tracking, for sources and status labels.
- One line per screen.
- Numbers lock from glyph noise, one digit per frame step.
