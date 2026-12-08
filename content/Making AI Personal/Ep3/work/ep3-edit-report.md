# Episode 3 edit report (rough drafts)

"Making AI Personal, Not Boring", Episode 3 (RAM series), Parts 1 to 3. Built 2026-11-29.
Nothing was published, uploaded or spent. No originals were changed or deleted.

## Update 2026-11-29: whiteboard v3 (sound, clean number lands, more motion)

- **Pens:** smaller (250 px instead of 430). Every key number now finishes 0.3 s before its word,
  so the pen is already lifting away when the word is spoken (CLR in `ep3-wb/film.js`).
- **Bigger key numbers:** 20%, 54%, 16GB, 288GB (132), 72, +17TB, almost 10,000, +$25B, +$10B,
  up to 40%, up to 70%. The chip is wider to fit 288GB.
- **More motion:**
  - a slow handheld drift on the camera;
  - a 4.5% punch-in on each of 16 key moments;
  - a circle around 54% and an underline under "almost 10,000".
- **Sound:** board foley is synthesised from the board's own event list (`ep3-wb/tools/foley.py`):
  - markers: felt hiss shaped by pen speed, nib ticks, squeaks, panned by screen position;
  - magnets: click, metal ring, thump;
  - the eraser: felt rub.

  It is mixed after the voice chain at 7 LU under the voice. The style's default is about 11,
  so this is deliberately louder. The level is `FOLEY_REL_DB` in `tools/assemble.py`.
- **Checks on `exports/ep3-part1-draft.mp4`:**
  - -14.0 LUFS, true peak -2.3 dBTP (the limiter now sits at 0.7);
  - no black or frozen frames;
  - in a pen-only stretch the marker band is 8.7 dB above the keynote version.

  Not listened to by a person yet.

## Update 2026-11-29: Part 1 motion graphics v2, whiteboard story

Sydney asked for more interactivity, "like a whiteboard story". Part 1 is now drawn as **one
continuous whiteboard** in the Lemo-Opuscar Whiteboard Explainer style. The project is
`ep3-wb/` (TREATMENT.md, CREDITS, build.sh, poster.jpg).

How it works:
- **One clock.** The 17 inserts are windows into one board timeline (reel time). The camera and
  the drawing carry on across every cut between inserts.
- **Each insert** is under 6 s, silent, 1080x1920 at 30 fps.
- **What moves on the board:**
  - floating markers, no hands, write each figure as it is spoken;
  - the camera rides the arrows the pen draws, from one idea to the next;
  - magnet cards drop on the company names, and a pin magnet drops on "pinned";
  - an eraser takes half the RAM on "less RAM", and wipes the price tag on "ignore AI";
  - the red marker circles your phone on "not ignoring you".
- **Colours:** your S10 is the only yellow thing (hatched, like the caption highlight). Red is
  for the problem (SOLD OUT 2026, the price). Everything else is black.
- **Facts:** every figure comes from the fact sheet. The OpenAI row says "letters of intent".
  No 30% is written: the gadgets crowd into a box labelled "the rest".

Files and switches:
- **The draft:** `exports/ep3-part1-draft.mp4` now uses the whiteboard inserts. Still 90.5 s and
  -14.0 LUFS, with no black or frozen stretches.
- **The keynote version** is kept as `exports/ep3-part1-draft-keynote.mp4`. Its project is
  `ep3-mg/`.
- **Switching the reel between them:** `tools/assemble.py` reads the inserts from `ep3-wb/` by
  default. With `EP3_MG=ep3-mg` it uses the keynote set.

## Update 2026-11-29: Part 1 motion graphics v1 (Lemo-Opuscar, keynote pilot)

The Part 1 placeholder cards are replaced by 17 Lemo-Opuscar inserts:
- **Style:** Dark Tech Keynote. One accent, #FFD400 (the caption yellow), on the #141416 dark
  of the logo cards.
- **Format:** silent, 1080x1920 at 30 fps.
- **Length:** every insert is under 6 s; the longest is L06 at 5.73 s.
- **Source:** the project is `ep3-mg/` (TREATMENT.md, CREDITS, build.sh); the renders are in
  `ep3-mg/out/part1/`.
- **The draft:** `exports/ep3-part1-draft.mp4` was rebuilt with them. Still 90.5 s and -14.0 LUFS,
  with no black or frozen stretches.

How the inserts were made:
- **Timing:** each long line is split into beats on word boundaries (L04, L07, L09, L10).
  `tools/assemble.py 1 --plan` writes `cuts/part1_beats.json`, the exact length of each beat and
  the spoken word times inside it. Every number lands on its spoken word.
- **Facts:** every figure comes from the fact sheet. The OpenAI card now carries **"Letters of
  intent"** and "of world DRAM output". L10b shows "the rest" with no 30% figure (not in the fact
  sheet). L10a shows no year ("this year's" is spoken).
- **Logos:** the logo cards use your `ram-ep3-logos/logos/` files. The chip, rack, wafers, devices
  and price tag are drawn in code. `ram-ep3-3d.blend` was not used.
- **Order change:** for L10 the md says carousel first, then the 70% pie. The inserts follow the
  spoken order instead: the 70% ring, then the gadgets.

Library issues hit on Windows (not changed, so Sydney can decide):
- **Demo source never checked out.** The skill's `setup.sh demo` passes `/styles/...` to
  `git sparse-checkout` through Git Bash, which rewrites it to `C:/Program Files/Git/styles/...`.
  I read the four demo files I needed with `git show` and left the library's settings alone.
- **Python setup step skipped.** `setup.sh deps` looks for `.venv/bin/python`, but on Windows it
  is `.venv/Scripts/python.exe`. That Python step never installs. Not needed here: no voice,
  music or mux.

Parts 2 and 3 still use placeholder cards, waiting on your verdict on the Part 1 look.

## Outputs

| Part | Draft | Runtime | Test thumbnail |
|---|---|---|---|
| 1 | `exports/ep3-part1-draft.mp4` | 90.5 s | `exports/ep3-part1-thumb-test.png` (snap punch-in, "AI-POWERED") |
| 2 | `exports/ep3-part2-draft.mp4` | 89.6 s | `exports/ep3-part2-thumb-test.png` ("RAM FACTORIES?") |
| 3 | `exports/ep3-part3-draft.mp4` | 96.2 s | `exports/ep3-part3-thumb-test.png` ("HIGHER PRICES") |

All three were checked after export:
- **Video:** 1080x1920, 30 fps, H.264 (h264_nvenc p4, cq 20), yuv420p, faststart.
- **Audio:** AAC 192k, 48 kHz.
- **Length:** all under 120 s.
- **Loudness:** -14.0 LUFS integrated on all three. True peak is -3.9 / -4.5 / -4.7 dBTP.
- **Picture:** no black frames (blackdetect) and no frozen stretches over 2 s (freezedetect).
- **Contact sheets:** looked at frame by frame.

Working files:
- `proxies/`: H.264 proxies, autorotated, lanczos plus a light sharpen.
- `audio/`: WAV copies of every clip's audio.
- `transcripts/`: word timestamps (large-v3-turbo), with `transcripts/small/` from the small model.
- `cuts/partN_edit.json`: the edit decisions.
- `cuts/partN/`: per-segment video and per-line audio.
- `cuts/partN_lines.json`: per-line timestamps.
- `cuts/partN_captions.ass`: captions.
- `cuts/partN_rough.mp4`: rough timeline before captions and loudness.
- `tools/`: the scripts that rebuild all of it. `python tools/assemble.py 1` rebuilds Part 1.

## Verified clip map

Full table with evidence: `clip-map-verified.md`. Short version:

- Three rows of the original map were wrong:
  - 174025 is **Part 2 voiceover line 6**, not the Part 2 outro.
  - 174459 is the **Part 3 bumper**, not the Part 3 hook.
  - 181331 is the **Part 2 outro**, not a Part 1 outro pickup.
- **`Part 1/outro.mp4` (new)** says the scripted outro, in the grey tee.
- **`part 3/hook.mp4` (new)** is closest to variant C but off-script: "Same story, same phone,
  higher prices. This is the final Part 3."

## How the drafts were built

- **Order:** hook, then series intro or bumper, then voiceover lines, then outro.
- **Placeholder cards:** each voiceover line sits over a dark 1080x1920 card that shows that
  line's graphic note from the md.
- **Hook (Part 1):** `hook_snap` is the main take. The snap is at 1.715 s (a 3 kHz high-pass
  peak, about 21 dB above anything else in the clip). The cut is on frame 51 (1.700 s): a
  punch-in to 112%, anchored on the face, inside the 115% limit.
  - `Hook_plain` and `hook_phonehand` are cut as alternates, with the same trims and 6-frame
    fades: `cuts/part1_alt_hook_plain.mp4` (5.2 s) and `cuts/part1_alt_hook_phonehand.mp4` (4.6 s).
  - Frame check: fingers press on frames 50 and 51 and release (motion blur) on frame 52. The
    audio transient is at 1.715 s, so the cut sits within one frame of the snap.
  - The md line "Take A empty hand, Take B holding the S10, cut on the snap" could also mean cutting from
    one take to the other on the snap. I built the single-take punch-in. A two-take version is a
    quick change if you want it.
- **On-camera pieces:**
  - Trimmed to the speech, with edges refined on the waveform.
  - 6-frame (0.2 s) audio fades in and out.
  - No false starts in any of them. Inner pauses (0.4 to 0.7 s) were left alone so there are no
    jump cuts in 5 s hooks.
- **Voiceover lines:**
  - Edges are refined on the waveform, so trailing consonants are kept.
  - About 0.25 s of dead air between lines, filled with the take's own room tone.
  - Inner pauses over 0.5 s are shortened to about 0.3 s. Eight such pauses: 1 in Part 1, 2 in Part 2,
    5 in Part 3.
- **Device care (Part 1 line 1):** 2.2 to about 4.5 s of the recording (2.3 s on screen), cropped
  to the Memory block only (64% used, 5.2 GB / 8 GB; the bar animates up). It runs from the start
  of the line through "cheap phones?", then the 20% to 54% card.
  - The Settings recording is not used anywhere, so its first 12 s (phone number, IMEI, name)
    never appear.
- **Captions:**
  - Built from the script text as spoken; Whisper words are used for timing only.
  - Arial Black, upper case, one to three words per cue, active word highlighted.
  - White (#FFFFFF) and yellow (#FFD400) on an opaque dark plate (#141416). Contrast is 18.4:1
    for white and 12.9:1 for the highlight, both above 4.5:1. The plate is opaque, so the wall
    behind does not change these numbers.
  - Ranges are written "3 TO 5" and "15 TO 20%", never with a dash.
- **Caption placement:**
  - Wide grey-tee shots, the Part 3 outro and all cards: centred at 1180 px (61%). The plate ends
    about 1245 px, above the bottom third (1280 px).
  - Tighter shots, where the face reaches 62 to 72% of the height: above the head, at 17 to 25%,
    clear of the face.
  - Nothing is in the bottom third.
  - The Part 3 hook is the highest, at 17%. It is clear of the platform top bar, but check it
    on a phone.
- **Audio:**
  - rules.md voice chain: high-pass, afftdn, EQ, compressor, de-esser.
  - **This differs from the factory method.** The phone audio sits around -27 LUFS with sharp
    peaks (the snap, plosives), so plain two-pass linear loudnorm could not reach -14 under
    -1.5 dBTP. My first export came out at -15.4 LUFS.
  - What ran instead:
    - gain to the target
    - `alimiter` at 0.8 (about -1.9 dBFS)
    - a loudnorm measure pass, then a loudnorm apply pass
  - Loudnorm still reported `dynamic` mode on all three parts, but it only had to move 0.15 to
    0.21 dB.
  - Result: -14.0 LUFS on every export (re-measured on the final files).
  - This change lives only in `Ep3/tools/assemble.py`. It is not in `build_short.py`; it needs
    your yes before it goes there.
  - **A/V sync:** on-camera video comes from the proxies and audio from the WAV extracts. Audio
    start offsets in the originals are 0 ms, except the Part 1 voiceover (25 ms, audio only) and
    the Part 2 hook (8 ms). Both are under one frame, so no correction was applied.
  - Gain applied: +17.9 dB (Part 1), +22.5 dB (Part 2), +19.5 dB (Part 3). Room noise rises with
    it. Listen for hiss in Part 2.
- **Not done (draft scope):** no music, no sound effects, no B-roll beyond the Device care
  recording, no end cards.

## Chosen take per line and why

Each voiceover clip holds **one take per line**: no line was recorded twice, so there was no
choice between takes. "Only take" below means that. The timings are source times.

### Part 1 (`Part 1/voice_over.mp4`, audio only)

| Line | Source | Note |
|---|---|---|
| 1 | 0.00 to 5.64 | Only take. **Recording starts mid-sentence: "This S10" is cut off.** First audible words are "It has 8 gigs". Kept and captioned "IT HAS 8GB". **Pickup needed.** |
| 2 | 5.97 to 7.73 | Only take. |
| 3 | 7.97 to 12.95 | Only take. **"288" confirmed** by an isolated large-v3-turbo pass (p 0.84). The small model heard "28"; the 0.94 s word length fits "two eighty-eight". Listen once to be sure. |
| 4 | 14.73 to 21.40 | Only take. |
| 5 | 21.98 to 26.25 | Only take. **Says "sold out for all of 2026". No pickup was recorded** (known issue 5). Suggested pickup: "The AI memory these racks use is already sold out through next year." |
| 6 | 26.91 to 32.64 | Only take. |
| 7 | 33.53 to 41.10 | Only take. "almost 10,000 S10s" matches the fact sheet (derived 9,600). |
| 8 | 42.22 to 47.51 | Only take. |
| 9 | 48.48 to 60.73 | Only take. "chip prices" sounds close to "cheap prices", so the caption follows the script. |
| 10 | 61.30 to 70.33 | Only take. Says "this year's memory" (optional pickup in the md). One pause shortened. |
| 11 | 70.69 to 74.90 | Only take. |
| 12 | 75.45 to 79.14 | Only take. A faint "Thank you" at 80.7 s is cut. |

### Part 2 (`part 2/voice_over.mp4`, plus line 6 from `voice_over(optional).mp4`)

| Line | Source | Note |
|---|---|---|
| 1 | 0.00 to 6.26 | Only take. **Starts mid-word: "A warehouse" is clipped to "...arehouse".** Captioned "A WAREHOUSE". Pickup recommended. |
| 2 | 6.37 to 18.99 | Only take. Says "they are building" for "they're building". One pause shortened. |
| 3 | 19.18 to 30.66 | Only take. |
| 4 | 31.77 to 47.83 | Only take. **Says "cover half" where the script says "cover over half"** (fact sheet: over 50% of 2027 and 2028 capacity). Confirmed by both models in isolation. It understates the figure rather than misstating it, so the caption says "COVER HALF". Pickup optional. Also says "SK Hynix says DRAM" with no "its". |
| 5 | 49.77 to 62.03 | Only take. The ending "...won't ease prices right away" is complete. Two mumbled words after it (62.1 to 63.4 s) and an aside at 68 s are cut. |
| 6 | `voice_over(optional).mp4` 0.00 to 8.39 | Only take. Starts right on "The" with no lead-in, so it may sound slightly clipped. |

### Part 3 (`part 3/voice_over.mp4`)

| Line | Source | Note |
|---|---|---|
| 1 | 0.00 to 10.77 | Only take. Numbers are captioned "12GB / 16GB / 8GB / 4GB" (fact sheet units). |
| 2 | 11.04 to 18.41 | Only take. **Missing "That's shrinkflation inside a spec sheet."** Pickup needed if you want the payoff. |
| 3 | 19.07 to 35.15 | Only take. "warned of" sounds like "wound up", so the caption follows the script. |
| 4 | 36.59 to 50.28 | Only take. **"no new gaming GPU" confirmed** (the small model heard "a new", which would flip the meaning). "reportedly" is said. |
| 5 (optional) | 50.80 to 55.77 | **Kept.** Clean read, says "reportedly", and Part 3 stays at 96 s. |
| 6 | 55.77 to 68.69 | Only take. |
| 7 (optional) | 69.40 to 78.10 | **Dropped.** It is complete ("...finalized its 2027 HBM volumes and prices") but rushed and about 6 dB quieter, and it repeats Part 2 line 6 almost word for word. |
| 8 | 79.03 to 87.62 | Only take. Says "pays for what's left". |

## Runtime per part

| Part | Hook | Intro or bumper | Voiceover | Outro | Total |
|---|---|---|---|---|---|
| 1 | 4.9 s | 7.8 s | 70.8 s (12 lines) | 6.9 s | **90.5 s** |
| 2 | 6.3 s | 4.8 s | 66.5 s (6 lines) | 12.1 s | **89.6 s** |
| 3 | 5.0 s | 7.0 s | 71.6 s (7 lines) | 12.6 s | **96.2 s** |

## Missing or off-script lines (pickup list, most important first)

1. **Part 1 line 5**: still "sold out for all of 2026". With a December release it reads as
   already over. No pickup exists.
2. **Part 1 line 1**: "This S10" is cut off at the start of the recording. Re-record "This S10
   has 8 gigs."
3. **Part 3 outro**: "If your" is cut off at the start, and "in your budget" is missing ("put
   higher memory costs now").
4. **Part 3 line 2**: missing "That's shrinkflation inside a spec sheet."
5. **Part 2 line 1**: "A warehouse" is clipped at the start.
6. **Part 2 outro CTA**: says "Comment down below the device you're keeping in your pocket",
   not "the year of the phone in your pocket". It nearly repeats the Part 3 CTA.
7. **Part 3 hook**: off-script (C-like, see above), and it has no "Here's what that looks like
   inside a spec sheet" payoff.
8. **Part 2 line 4**: "cover half" for "cover over half". Optional.
9. **Part 1 outro**: the follow prompt is not spoken. Needs an end card.
10. **Part 1 line 10**: "this year's memory". Optional pickup, per the md.
11. **Part 2 hook**: the scripted on-screen text "Why not just build more?" is not in the draft.
    Add it in OpenFilm.

## Fact sheet check

- **Card notes:** every number on the placeholder cards comes from the md's graphic notes and
  matches the fact sheet: 20% to 54%, 10,000, 70%, 3 to 5 years, Feb 2027 and mid 2027, 2027 to
  2029, +13%.
- **Captions:** spoken figures match the fact sheet: 8GB, 16, 288GB, 18, 72, 17 terabytes,
  2026, 10,000, 25 billion, 10 billion, 40%, 70%, 3 to 5, February 2027, mid 2027, 2029, 2027,
  2028, 12GB, 16GB, 8GB, 4GB, 13%, 15 to 20%, 15%, 35%, 17%, $100, 30 years, 2028 or 2029.
  - Part 2 line 4 "half" is the only spoken figure that differs from the script (see above).
- **Existing logo cards** (`ram-ep3-logos/cards/`):
  - `beat10_openai.png` says "UP TO 40% of the world's RAM in its deals". The fact sheet says to
    label it "letters of intent" (and the source says about 40% of DRAM output). **Fix the card
    before use.**
  - The Microsoft (+$25B, 2026 budget) and Meta (+$10B, blaming memory) cards match.
  - The files are named beat9 and beat10, but they belong to **script lines 8 and 9**.

## Shirt, framing and lighting mismatches

- **Part 1.**
  - All on-camera clips are in the grey tee, so known issue 1 is resolved by the new outro.
  - The new outro is **framed noticeably tighter and closer**: the face fills 32 to 66% of the
    height, against 24 to 56% in the hook and intro.
  - It was recorded about 1 h 45 min later. The wall and skin look warmer.
- **Part 2.**
  - Striped tee throughout.
  - Hook and bumper are tight (face 38 to 72%). The outro is a little wider, more of the poster
    shows, and it was recorded 40 min later (18:13 against 17:33).
- **Part 3.**
  - Striped tee throughout.
  - The framing jumps from one segment to the next:
    - hook: medium (face 30 to 62%)
    - bumper: tight (37 to 72%)
    - outro: looser at the top (20 to 54%)
  - The new hook was recorded at 19:02, about 2 h after the rest and after sunset. Check its
    light against the bumper.
- Across parts, Part 1 (grey) and Parts 2 and 3 (striped) are different days on screen. That
  is fine for separate reels.

## 720p softness

Every on-camera clip is 1280x720 HEVC (portrait by rotation tag). It was upscaled 1.5x to
1080x1920 with lanczos and a light unsharp (5x5, 0.6). It holds up on a phone, but faces and
the shirt stripes are visibly soft next to native 1080p. The Part 1 punch-in (112%) softens it
a little more. **Shoot the next episode in 1080p or 4K.** The Part 1 voiceover was already 4K,
so the phone can do it.

Other source issues: HEVC was transcoded to H.264 for everything, mixed rotation tags (90 and
-90) were autorotated, and the Device care recording is 720x1520 at 59 fps (converted to
30 fps).

## Placeholder cards still needing a graphic

"Exists" means a usable asset is already in the Ep3 folder. Everything else needs an OpenFilm
or Blender graphic. `ram-ep3-3d.blend` has the AI chip, the rack and a 4-card carousel, which
should cover the items marked Blender.

### Part 1

| Line | Card | Status |
|---|---|---|
| 1 | Device care recording, then "20% to 54% card" | Recording used. Card needs OpenFilm. |
| 2 | Console graphic | OpenFilm |
| 3 | Chip stack builds | Blender (AI chip in `ram-ep3-3d.blend`) |
| 4 | Pull back to the rack | Blender (rack in `ram-ep3-3d.blend`) |
| 5 | SOLD OUT stamp | OpenFilm, but fix the line first |
| 6 | Countdown | OpenFilm |
| 7 | Wafer split, then the 10,000 counter | OpenFilm |
| 8 | Samsung, SK Hynix, Micron logo cards | **Exists**: `ram-ep3-logos/cards/beat9_*.png` (animate in OpenFilm) |
| 9 | Microsoft, Meta, OpenAI stamp cards | **Exists**: `beat10_*.png`. Fix the OpenAI label first. |
| 10 | Gadget carousel, then the 70% pie | Carousel in Blender (`ram-ep3-3d.blend`). Pie in OpenFilm. |
| 11 | Price tag rising, RAM shrinking | OpenFilm |
| 12 | Black screen, white text | OpenFilm (trivial). The captions already show the words, so decide whether the line needs both. |

### Part 2

| Line | Card | Status |
|---|---|---|
| Hook | On-screen text "Why not just build more?" | OpenFilm, not in the draft |
| 1 | Warehouse vs fab split, 3 to 5 years counter | OpenFilm |
| 2 | Timeline: Feb 2027, mid 2027 | OpenFilm |
| 3 | Wafer split, 3 slices vs 1 | OpenFilm (reuse the Part 1 line 7 wafer) |
| 4 | SOLD OUT stamp over 2027, 2028, 2029 | OpenFilm (reuse the Part 1 stamp) |
| 5 | Micron CEO card | OpenFilm (the Micron logo exists in `ram-ep3-logos/logos/`) |
| 6 | HBM chip | Blender (AI chip model) |

### Part 3

| Line | Card | Status |
|---|---|---|
| 1 | Spec sheet, RAM row | OpenFilm |
| 2 | Price tag +13% | OpenFilm (reuse the Part 1 price tag) |
| 3 | Laptop tag | OpenFilm |
| 4 | Console and GPU | OpenFilm |
| 5 | PS6 delay (no graphic note in the script) | OpenFilm, needs a note |
| 6 | Forecast split | OpenFilm |
| 8 | Black screen | OpenFilm (trivial) |

### All parts

- Part 1 outro: follow-prompt end card. OpenFilm.
- Parts 2 and 3: end cards. Not scripted.

## Not verified

- **Nobody has listened to the exports yet.** Checks are by measurement and frames only. Still
  unheard:
  - cut edges and the 6-frame fades
  - the clipped heads on Part 1 line 1, Part 2 line 1, Part 2 line 6 and the Part 3 outro
  - whether the denoise sounds watery after +22.5 dB of gain in Part 2
  - caption timing against the voice
  - "288" in Part 1 line 3
- **No phone playback.** Proxies and exports were not played on a phone.
- **Platform UI not checked.** The highest caption (Part 3 hook, 17% from the top) was not
  checked against the real TikTok, Reels or Shorts interface.
- **Not visually checked frame by frame:** caption timing on fast lines. Checked only on contact
  sheets, one frame every 2.5 s.

## Decisions I made (change any of them)

- `hook_snap` with a single-take punch-in on the snap, not a cut between two takes.
- Kept "I'm Sydney and this is" in the Part 2 and Part 3 bumpers.
- Part 2 line 6 kept (as briefed). Part 3 line 5 kept, Part 3 line 7 dropped.
- Captions follow the script spelling where the audio is ambiguous ("cheap" / "chip", "warned
  of"), and follow the audio where it really differs ("cover half", "they are", "this year's").
- Captions move above the head on tight shots instead of covering the face.
- Gain into a limiter before loudnorm, because the quiet source made linear loudnorm alone miss
  the target.
- The thumbnails are plain frames from the drafts, with captions burned in. They are test
  frames, not designed covers.
