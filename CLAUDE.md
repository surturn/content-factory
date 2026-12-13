# Short-form video factory (9:16)

Automated pipeline that turns raw vertical talking-head footage into finished
1080x1920 shorts: transcribe, cut silences and fillers, add artifact cutaways,
safe-zone captions and ducked music, then render with NVENC.

**Before any edit, read `rules.md`.** It is the workflow for every short:
asking for missing assets first, the content-aware edit pass, voice polish,
punch-ins, contextual B-roll, sound design, caption craft, the QC gate and
packaging. It marks which steps `build_short.py` already does and which are
still done by hand. Where `rules.md` is more specific than the editing rules
below (for example, glitch loops as short transitions only), `rules.md` wins.

## Hardware

- Windows 11 Pro PC, 32 GB RAM.
- GPU: NVIDIA GTX 1650 Ti, 6 GB VRAM (as specified by Sydney). Note: `nvidia-smi`
  on 2026-11-27 reported **NVIDIA GeForce RTX 2060, 6144 MiB, driver 621.24**.
  Either way: 6 GB VRAM, NVENC H.264/HEVC available, CUDA works.
- Budget VRAM: faster-whisper `small` float16 uses about 1 GB. Do not run
  Whisper and an OpenFilm render (headless Chromium + NVENC) at the same time on
  long files.

## Strict video specs (never break these)

- Resolution `1080x1920` (9:16), `30fps`, max length `120 seconds`.
- Never crop raw 9:16 talking-head footage. Non-1080x1920 sources are scaled and
  padded, never cropped (`force_original_aspect_ratio=decrease` + `pad`).
  Only exception (approved by Sydney 2026-11-27): digital punch-ins on jump cuts,
  up to 115% zoom (`spec.punch_in_max` in template.json), centred on the face.
  Never zoom beyond that, and never crop to change the aspect ratio.
  The `remotion` engine differs, approved by Sydney 2026-12-07: a source that is not
  9:16 is cropped around the face to fill the frame, and a `zoom-through` effect may
  pass 115% for under 0.5 s. The `split` footage layout crops the speaker to the half
  frame around the face (approved by Sydney 2026-12-11).
- Mandatory export flags for every video the factory writes to an `exports/` folder:
  `-c:v h264_nvenc -preset p4 -cq 20 -c:a aac -b:a 192k`
  (plus `-pix_fmt yuv420p -r 30 -movflags +faststart`).
- Loudness target -14 LUFS, true peak under -1.5 dBTP (loudnorm in the ffmpeg
  engine, `--loudness=-14` in the OpenFilm engine).

## Editing rules

- Cut silences longer than `0.35s` and filler words (um, uh, erm, ah, hmm, mm...)
  using the word timestamps in `work/transcripts/*.json`.
- Pad every cut by `0.12s` around the word timestamps so speech is not clipped.
  Padding never reaches into a cut filler word. Cuts snap to the 30 fps frame grid.
- Insert a `2-4s` cutaway or artifact transition from `broll-library/` every
  `6-10s`. Inserts snap to the nearest jump cut (cut hook) or, with `--beats`, to
  the nearest music beat (beat hook). Never in the first or last 1.5 s.
- Lemo-Opuscar / WebGL code-generated inserts stay strictly under `6 seconds`
  (`build_short.py --insert` refuses longer ones) to save tokens and render time.
  Render them as short MP4s first, then pass them in with `--insert file.mp4@SECONDS`.
- Captions: safe zone, centered, 80% width, bottom edge at 72% of the height, max
  2 lines, so they always sit between 25% and 72% and clear the TikTok / Reels /
  Shorts UI. 3 words per cue max, active word highlighted.
- Music is always ducked under the voice (sidechain compressor in ffmpeg; split
  clips at `duck_volume` 0.12 under speech in the OpenFilm project).
- Whisper often leaves "um" and "uh" out of the transcript. Those still get cut,
  because they show up as silences over 0.35 s.
- All numbers above live in `template-short/template.json`. Change them there,
  not in code.

## Motion graphics engine (`--engine remotion`)

The speaker is cut out and the picture is rebuilt in layers: backdrop, big text,
speaker, cards, captions. `ffmpeg` stays the default engine until Sydney approves a
first real video from this one.

**The look is chosen per video. There is no default** (Sydney, 2026-12-07). Set it in
the plan, or override one build with `--look`:

- `natural`: the room as filmed. Cut-out only if text goes behind the speaker.
- `soft`: room lightly blurred and dimmed.
- `studio`: room dark and blurred, warm light, vignette (the approved proof).
- `solid`: flat colour backdrop (`color`).
- `warm`: Kodak Portra film look (`vendor/ghost-editor/portra400.cube`), room dimmed and
  tinted amber, dark corners.
- Mood moments, timed to words: `"moods": [{"first": 12, "last": 19, "name": "gloomy"}]`
  in the plan (`occurrence` works as for effects). `gloomy` fades in a dark film over the
  room and stock clips, turns the colour cold and flat and closes the corners; captions,
  text and cards stay clean. Claude proposes moods when reviewing the plan; Sydney approves
  them. Numbers are in `fx.moods`. A video with a mood always gets the cut-out, so the face
  stays brighter than the room. Moods do not overlap and do not count as "something
  changes". Only `--engine remotion`.
- HDR phone footage (PQ or HLG) is tone mapped to normal colour in this engine only.
- Override any setting: `"look": {"preset": "studio", "accent": "#00e0ff"}`. A picture
  backdrop: `{"preset": "studio", "backdrop": "image", "image": "bg.png"}`.
  New presets go in `fx.looks` in `template-short/template.json`.

Claude proposes the look when reviewing the plan, from the topic and the footage, and
tells Sydney which and why.

Effects in the plan: `{"name": "text-behind" | "floating-card" | "zoom-through" (or a full-screen one below),
"intent": "emphasis" | "proof" | "pattern-break" | "transition", "first": 12,
"last": 17, "text": "NO NEW\nGPU"}` (word indices, `plan_edit.py --show --index`).
The words must play back to back. With a repeated hook, `"occurrence": 2` puts the
effect on the repeat instead of the cold open.
Break long text with `\n` or it renders small. Something must change at least every
10 s, and two effects may not start within 3 s; the build stops otherwise.

Full-screen effects (Sydney approved all 15 on 2026-12-07). Same plan entry; `first`
is the word where the effect starts. "Held" ones stretch to `last`, the rest have a
fixed length.

| name | what happens | needs | length |
|---|---|---|---|
| `photo-wall` | tilted 3D wall of pictures | `assets` | 2.5 s, held |
| `scroll-up` | columns of pictures scrolling up in 3D | `assets` | 2.5 s, held |
| `collage` | taped prints slam onto red | `assets` | 2.0 s, held |
| `phone-showcase` | screenshots in a turning phone | `assets` | 2.5 s, held |
| `room` | dark room, 16:9 pictures on three sides | `assets` | 2.5 s, held |
| `canvas-flip` | the frame flips to a picture and back | `assets` (first one) | 2.5 s, held |
| `opening-arc` | curved band opens onto the shot | | 1.8 s |
| `old-tv` | pull back to an old television | | 2.0 s, held |
| `size-variety` | the shot in frames of different sizes | | 1.8 s, held |
| `phantom-hand` | ghost hand throws the shot at the viewer | `fx-assets/phantom-hand.mp4` | 2.0 s |
| `gloomy-rewind` | footage runs backwards, old film, rewind button | | 1.5 s |
| `retro-print` | graffiti words printed behind the cut-out speaker | `text` lines (cut-out) | 2.0 s, held |
| `tear-away` | page rips sideways onto the shot | | 1.2 s |
| `tear-paper` | page pinches, splits and peels back | | 1.6 s |
| `paper-scraps` | torn scraps lift off the shot | | 1.8 s |

`assets` is a list of pictures inside the episode folder, e.g.
`"assets": ["dashboard.png"]`. A reviewed plan with a missing picture goes to
`waiting_assets`. The picture effects and `canvas-flip` hide the speaker, so together
they may fill at most 20% of the video (one 2.5 s scene needs a video of 12.5 s or
more). Full-screen effects may not overlap. The tear effects are transitions: put
`first` on the first word of a new thought. A tear tears the frame before it; a piece that opens on
a tear has none, so give it `"page": "<picture in the episode folder>"`: the last frame
of whatever plays before the piece.

### Stock footage

`"footage": [{"first": 12, "last": 19, "query": "busy restaurant", "layout": "split"}]` in
the plan. `layout`: `split` (footage on top, speaker below), `overlay` (footage full screen,
speaker cut out in a corner, bottom right and top left in turn, or set `corner`),
`background` (footage as a card below the chin). `look`: `grey-dots` (default) or `natural`.
Footage never overlaps another effect.

```
python footage.py "P/E" take1.mp4                  search Pixabay, make work/footage/take1.jpg
python footage.py "P/E" take1.mp4 --pick 1b 2a     only on Sydney's choice
python footage.py "P/E" take1.mp4 --add 2 clip.mp4 --source URL    a clip got by hand
```

- The key is `PIXABAY_API_KEY` in `.env`. The script reads it itself; never print it.
- No Pexels key yet: search Pexels in Sydney's Chrome, download only after Sydney's yes to
  that file, then `--add`.
- A moment without an approved clip keeps the video at `waiting_assets`.
- Check the sheet for logos, brands and people shown badly before offering it.
- The face brightness check skips footage moments.

```
python build_short.py "Why ME/Reel1" take1.mp4 --engine remotion
```

- Cut-out runs in `tools/venv-matte` (BiRefNet, about 23 s per second of video; a
  stopped run resumes). Do not run Whisper or another render at the same time.
- If any frame has no person or the edges jitter too much, the video is built without
  the cut-out, a WARNING says so and the status file records it under `cutout`. Check
  that field before sending a video: a fallback also drops the backdrop of the look.
- A face darker than `fx.face_luma_floor` (inside a mood, `fx.mood_face_luma_floor`)
  rejects the render
  (`work/<name>.rejected.mp4`).
- `work/status/<name>.json` holds the state (planned, reviewed, waiting_assets,
  built, approved) and, once built, look, effects, hook and length. Only Sydney's yes
  moves a video to `approved`.
- Not built yet: `--insert`, b-roll, the Google Flow prompt handoff.
- Tests: `tools/venv-matte/Scripts/python -m pytest tests -q`.

## Folder map

All content is under `content/<Project>/<Episode>/`. Since 2026-12-13 an episode folder
holds the takes themselves, one `exports/` folder and `work/`. `factory.py` is the only
code that knows this layout. A take is a video file directly in the episode folder;
subfolders (like Ep3's `Part 1/`) are never read as takes.

```
./
├── content/<Project>/<Episode>/
│   ├── <takes>             DROP HERE: footage, screenshots, music, folders like "Part 1"
│   ├── exports/            FIND HERE: every video worth watching, factory renders and hand-made drafts
│   └── work/               everything else
│       ├── transcripts/    <take stem>.json  [{"word": "...", "start": 0.0, "end": 0.0}]
│       ├── plans/          <take stem>.json  reviewed edit plan: keep/drop, hook, emphasis
│       ├── status/         <video>.json     where the video is in the factory
│       ├── stock/          approved stock clips (footage.py), candidates/ for the sheet
│       ├── footage/        stock moments and contact sheets per take
│       ├── projects/<name>/  one OpenFilm project per video, rebuilt by build_short.py
│       │   ├── film.html       tracks: captions / overlays / footage segments (#t=in,out) / ducked music
│       │   ├── captions.vtt    film-time captions, safe-zone cue settings
│       │   ├── captions.ass    same captions for the ffmpeg engine
│       │   ├── edit.json       full decision list: segments, overlays, beats, removed seconds
│       │   └── assets/         hardlinks to the take, loops, music, inserts (never re-encoded)
│       └── .handmade       marks an episode made outside the factory (batch runs skip it)
├── CLAUDE.md               this file
├── requirements.txt        Python deps for transcription (with the PyAV pin)
├── factory.py              the layout: episodes, takes, exports/, work/
├── new_episode.py          python new_episode.py <Project> <Episode>
├── batch_transcribe.py     takes -> work/transcripts/*.json (faster-whisper small, CUDA, fp16)
├── plan_edit.py            drafts / shows the content-aware edit plan
├── build_short.py          one take + transcript -> work/projects/<name>/ + exports/<name>.mp4
├── review.py               a Gemini model watches a finished video -> <video>.review.md
├── fx/, remotion/, vendor/, fx-assets/, tests/, docs/     remotion engine, tests, design notes
├── tools/
│   ├── make_broll.py       regenerates the 5 artifact loops in broll-library/ (ffmpeg only)
│   ├── move_episodes.py    the 2026-12-13 move to this layout; `--undo` reverses it (journal and
│   │                        SHA-256 manifest in docs/superpowers/)
│   └── move_content.py     the 2026-12-08 move; only undo it after undoing move_episodes.py
├── broll-library/          shared 4 s 1080x1920 30 fps loops (artifact + glitch)
│   ├── vhs-static-glitch.mp4      overlay (screen)  analog noise + scanline displacement
│   ├── rgb-chromatic-pulse.mp4    overlay (screen)  RGB split pulse on a safe-zone frame
│   ├── digital-frame-drop.mp4     overlay (screen)  stutter + block / datamosh distortion
│   ├── film-grain-burn.mp4        overlay (screen)  16mm grain + light-leak flicker
│   └── crt-scanlines-dark.mp4     cutaway (opaque)  dark CRT grid, background for text
└── template-short/         shared OpenFilm master template (open it in Studio to restyle)
    ├── film.html           1080x1920 stage; its <head> CSS (hooks, blend modes) is copied into every project
    ├── captions.vtt        caption STYLE block (font, colors, pop-in) copied into every project
    ├── template.json       every rule: specs, cut thresholds, b-roll cadence, ducking, caption safe zone
    └── assets/broll/       hardlinks to broll-library/ (refresh: python build_short.py --link-template)
```

Git (repo `surturn/content-factory`, private) holds code and text only. Footage and
renders are not versioned.

## Batch-processing new files

1. `python new_episode.py "Why ME" Reel2` (or make the folder by hand), then drop footage
   straight into `content/Why ME/Reel2/`.
2. `python batch_transcribe.py` transcribes every episode except hand-made ones (a
   `work/.handmade` file: Lucklotter Ep1, Making AI Personal Ep1, Why ME Reel1); a project
   or `"Project/Episode"` argument narrows it and includes them. It skips anything that already has a
   transcript; `--dry-run` lists what it would do, `--force` redoes all.
3. Edit plan (rules.md rule 1): `python plan_edit.py "Why ME/Reel2" take1.mp4` drafts
   `work/plans/take1.json`; Claude reviews it (`--show --index`), fixes it and
   sets `"reviewed": true`. Ask Sydney for missing assets now (rule 0).
4. `python build_short.py "Why ME/Reel2" --all` builds every transcribed video that has
   a reviewed plan and no export yet, or one video:
   `python build_short.py "Why ME/Reel2" take1.mp4` (`--no-plan` = silence and filler cuts only)
   - with music: `--music path/to/bed.mp3 --beats auto`
   - with a Lemo-Opuscar insert (one video only): `--insert path/to/insert.mp4@12.5` (under 6 s)
   - `--engine openfilm` renders through OpenFilm instead of plain ffmpeg;
     `--engine none` only builds the project.
5. Check `exports/<name>.mp4` in the episode folder. To fine-tune by hand, open the
   project in Studio: `cd "content/Why ME/Reel2/work/projects/<name>"; npx -y openfilm@latest open .`
   then `npx -y openfilm@latest render --loudness=-14` (or rerun with `--engine openfilm`).
   Rerunning `build_short.py` rebuilds the project and overwrites Studio edits.

PowerShell, everything new in every episode:

```powershell
python batch_transcribe.py; Get-ChildItem content\*\* -Directory | ForEach-Object { python build_short.py "$($_.Parent.Name)/$($_.Name)" --all }
```
## Tools and paths

- ffmpeg 9.0.2 full build (gyan.dev, WinGet). `h264_nvenc`, `hevc_nvenc`, `av1_nvenc` verified.
- Python 3.12 (`C:\Users\semutryr\AppData\Local\Programs\Python\Python312`),
  `pip install -r requirements.txt`: faster-whisper 1.2.1, PyAV pinned to 18.1.1,
  `nvidia-cublas-cu12` and `nvidia-cudnn-cu12` 9.x wheels. `batch_transcribe.py`
  adds the wheels' `bin` folders to the DLL search path itself.
- **PyAV pin:** faster-whisper 1.2.1 calls `av.open(..., metadata_errors="ignore")`,
  which PyAV 19 removed (`open() got an unexpected keyword argument 'metadata_errors'`).
  Keep `av==18.1.1` until a faster-whisper release supports PyAV 19. Do not
  replace faster-whisper's decoder with a workaround without asking Sydney.
- Punch-in face detection: `opencv-python` 5.1 + OpenCV's YuNet model at
  `tools/models/face_detection_yunet_2023mar.onnx` (from github.com/opencv/opencv_zoo,
  MIT, 232,589 bytes, SHA-256 8F2383E4DD3CFBB4553EA8718107FC0423210DC964F9F4280604804ED2552FA4).
  OpenCV 5 no longer bundles Haar cascades, so this file is required.
- Whisper model cache: `C:\Users\semutryr\.cache\huggingface\hub` (Systran/faster-whisper-small).
- Gemini review (`python review.py <video>`): a Gemini Flash model watches a finished video
  (2 frames a second, sound on) and writes `<video>.review.md` and `.review.json` beside it:
  hook verdict, then notes with time, kind, severity 1 to 10 and a fix. The key is
  `GOOGLE_API_KEY` in `.env` (free tier; the script reads it, never print it). Google may use
  free-tier uploads, so review only videos that will be posted anyway, never client footage.
  The upload is deleted after the review. Machine notes: check each one by eye.
  Whisper stays for word timings (Gemini times are whole seconds).
- Node 26, OpenFilm 0.4.1, always run as `npx -y openfilm@latest`. Manual:
  `npx -y openfilm@latest` and `npx -y openfilm@latest skill film`.
  Protocol spec in the npx cache: `node_modules/openfilm/SPEC.md` (caption tracks, CSS rules).
- Lemo-Opuscar:
  - Library clone: `C:\Users\semutryr\lemo-opuscar` (github.com/lemomo-ai/lemo-opuscar)
  - Plugin skill: `C:\Users\semutryr\.claude\plugins\marketplaces\lemolab\plugin\skills\lemo-opuscar`
    (skill name `lemo-opuscar:lemo-opuscar`), cache copy under
    `C:\Users\semutryr\.claude\plugins\cache\lemolab\lemo-opuscar`
  - Motion skill: `anthropic-skills:lemo-opuscar-motion`
- Docker is not used here.

## Session state

2026-12-13 (latest): episode layout simplified on branch `agent/content-restructure` (design and
plan `docs/superpowers/*/2026-12-13-episode-layout*`). Sydney opens the episode folder and could
never find exports. Now takes sit loose in the episode folder (as Sydney already dropped Ep4 to
Ep6), every video worth watching is in the episode's `exports/`, and `raw/`, `final/`,
`work/exports/` and the root `finished/` are gone. Stock clips moved from `raw/footage/` to
`work/stock/`. `tools/move_episodes.py --apply` moved 50 entries and checked all 80 files (2 GB) by
size and SHA-256; `--undo` puts the old layout back (run it before any `git revert`, and before
`move_content.py --undo`). Its journal is written before and after every step through a
temporary file, and `move_content.py` got the same fix (issue #5). Factory code, tests and the Ep3
hand-made scripts follow the new paths. `batch_transcribe.py --dry-run` now finds the 32 takes in
Ep4, Ep5 and Ep6 (nothing transcribed yet). Older entries below use the old paths: `<episode>/raw/X`
is now `<episode>/X`, `final/` and `work/exports/` are now `exports/`.
Same day, before this: PRs #13 and #15 merged by Sydney; `agent/shared-timeline` archived as tag
`archive/shared-timeline` (restore: `git checkout -b agent/shared-timeline archive/shared-timeline`);
all three old branches deleted. Not decided: `_captures/2026-w50/` (this week's screen recordings)
and `_proof/` still sit at the root; which episode each capture belongs to is Sydney's call.

2026-12-13 (later): branch `agent/ep3-part3-fx` tidied. Piece transcripts committed (plans index
their words); `work/projects/` and `work/status/` are now in `.gitignore` as build output. PR #13
retitled and its description now covers all four commits; still a draft. 234 non-render tests pass.
Sydney posted Part 3 as built (the draft above) on 2026-12-13, so Part 3 is finished. The floating
card (`remotion/src/effects/FloatingCard.tsx`, `padding: "9% 0 0 8%"`) starts about 97 px from the
top, so its kicker line sits inside the TikTok and Reels top bar (often 10, bad 5). Not fixed in
Part 3; filed as GitHub issue #14 (`needs:sydney`, placement call).
**Ep3 (the RAM series) is closed.** Sydney made and posted Part 2 long ago, and Part 3 closed the
series (Sydney, 2026-12-13). The "Next: Part 2" lines in older entries are stale; nothing is
open on Ep3.
Reference reels for future videos (not tied to any episode):
- hon_walubengo (2026-12-11): b-roll cut on the first word of the phrase it shows, one cut per
  word in the hook, long takes after, "Now," opening each section, talking to the editor on
  camera, repeats in threes.
- Two more broken down 2026-12-13 (files in the session scratchpad only, not kept):
seo.bros "open and close loops" (56 s, 60 fps) and bymoussari "caption selling" (61 s). Both sit at
-14.2 LUFS and have no gap between words over 0.2 s. seo.bros: two-person talk where the second
voice plays the confused viewer, speaker in a rounded card on white paper, 1 to 3 word captions
with the key word in red, and a strip of black icons under the captions that tells the example
story (person, car, plane, ring) beside a spinning "open loop" ring. Full frame only for the
banter. bymoussari: about 257 wpm, phone screens held in front of the chest, the room dimmed and
blurred when a screen comes forward, number counters as proof (+0 to +10,000, 10 s to 40 s), one
colour per script section kept the same all the way through, a prop gag at the midpoint
(sombrero, "EL CAPTION"), and an end on an open loop: "check the caption" with a drawn arrow
down. Sydney approved all six techniques drawn from them as factory tools for future videos
(2026-12-13): icon strip with an open-loop ring, number counters, one colour per source or
section, viewer interjection text, room dim and blur behind a card, and an outro arrow to the
caption. GitHub issues #16 to #21 on `surturn/content-factory` (`needs:spec`).

2026-12-13: Making AI Personal Ep3 Part 3 restyled after Sydney's reference video (paper desk).
Draft `content/Making AI Personal/Ep3/work/exports/ep3-part3-draft.mp4`, 91.6 s, -14.0 LUFS, peak
-2.9 dB, no black or frozen frames. The whiteboard version is kept as `ep3-part3-draft-whiteboard.mp4`.
- Voiceover lines: `Ep3/work/ep3-paper/` (own Remotion project, `npm install` once, `sh tools/build.sh`,
  then `EP3_MG=ep3-paper python tools/assemble.py 3`). One desk of 16 panels, B&W Pexels clips in
  photo cards, typed captions (`"vo_captions": "typed"` in the edit plan drops the ASS captions on
  voiceover lines), window-blind light, pull-back to the whole desk at the end. All timing comes
  from `tools/spec.py`, keyed to the spoken words.
- 13 Pexels clips picked by Sydney (my recommendations), in `Ep3/raw/pexels/`, ids and file URLs in
  `sources.txt`. Checked on stills: no logos; F1 has banknotes beside the GPU.
- Sound: `ep3-paper/tools/sfx.py` (synthesised, no licence needed), events from the same spec, no
  scribble sounds. The edit plan names it (`"foley": "part3_sfx.wav"`, `"foley_db": -9`).
- On-camera pieces: look `warm`, a `gloomy` mood on "higher prices" in the hook, `tear-away` opening
  the bumper and `tear-paper` opening the outro. New factory option: a tear's `page` picture (tests added).
- Not checked: nobody has listened to it or watched it in motion; the sound levels are set by
  numbers only; the outro CTA card still sits near the top edge; the lower third of the paper
  frames is empty paper, as in the reference. Next: Sydney's verdict, then Part 2 the same way.
- `ep3-paper/node_modules` was installed with npm because a junction to the factory's
  node_modules was refused.

2026-12-13 (night): `review.py` built on branch `agent/gemini-review` (draft PR). Gemini watches a
finished video and writes a review page. The key reaches 2.5 to 3.8 Flash, the 4.x models and the
image models; `gemini-3.8-flash` is picked by default and fell back cleanly after a 503 "high
demand" on the first try. First real run, on the posted Ep3 Part 3 draft: 5 notes. Spot-checked
two against frames: the right-edge photo card reaching about 94% of the width is real; the
severity-8 "bottom text under the app UI" note is wrong (the typed line sits at about 66% of the
height), and its time pointed at the bumper. So the notes are leads, not facts. Not tried: a
video with music, `--fps` above 2, the free-tier daily quota.

2026-12-12: Making AI Personal Ep3 Part 3 rebuilt (content batching, Part 3 first). Draft
`content/Making AI Personal/Ep3/work/exports/ep3-part3-draft.mp4`, 91.6 s, -14.0 LUFS, true peak
-2.1 dBTP; the placeholder-card version is kept as `ep3-part3-draft-placeholder.mp4`.
- Voiceover lines: one continuous whiteboard like Part 1 (`ep3-wb/film3.js`, 16 beats under 6 s,
  `sh build.sh 3`, foley from `ep3-wb/events_part3.json`). `main.js` loads `film<N>.js` per part.
- Hook, bumper and outro: first real `--engine remotion` use, look `soft`, built with the new
  `build_short.py --piece` (no captions, output `work/projects/<name>/piece.mp4`, not final/).
  Hook has text-behind "HIGHER PRICES"; outro has a floating-card CTA. Sources are hardlinks in
  `Ep3/work/fxsrc/p3_*.mp4`, plans in `Ep3/work/plans/`. `tools/assemble.py` takes a segment's
  picture and keep ranges from `"fx": "projects/<name>"`, and `"cap_y"` places its captions
  (bumper above the head at 540, the others 1320).
- Sydney's calls: no pickups (line 2 ends at "higher price", outro drops the broken business
  sentence and keeps the clipped "If your"), off-script hook kept, foley only, no music.
- Not checked: nobody has listened to it or watched it in motion; the outro CTA card sits near
  the top edge (check against the TikTok and Reels top bar); the hook caption repeats the
  text-behind words. Next: Sydney's verdict on Part 3, then Part 2 the same way.

2026-12-11 (later): `warm` look and `gloomy` moments built on `agent/mood-grading`, which sits
on `agent/stock-footage` (PR #9, merge that first). Remotion is now 4.0.549; every render uses
`--gl=angle`. Spec and plan: `docs/superpowers/*/2026-12-11-mood-grading*`. Test episode
`content/Test/Mood1` (delete only on Sydney's yes). Not tried: watching it in motion, a real
HDR clip, a gloomy moment over stock footage in a real video. Next, as Sydney asked: see
whether WebMCP helps browse Pexels, then camera shots.

2026-12-11: stock footage built on branch `agent/stock-footage` (design and plan in
`docs/superpowers/*/2026-12-11-stock-footage*`). Real run on a 10 s take in
`content/Test/Footage1` (deleted 2026-12-11 on Sydney's yes). Not tried: a Pexels clip through the
browser, a second corner in one real video, watching it in motion. Dark clips go nearly black
with `grey-dots`: set `"look": "natural"` on that moment. Next, as Sydney set it: lighting
and shading, then camera shots. The shared-timeline work is on `agent/shared-timeline`
(task 3 next).

2026-12-08: content moved to `content/<Project>/<Episode>/{raw,final,work}` with a root
`finished/` listing; git added. Design and plan in `docs/superpowers/`. To reverse it: run
`python tools/move_content.py --undo` first (before any `git revert`, which would delete the
move journal), then restore the old code with `git checkout 5145d53 -- .`. PR open from
`agent/content-layout`, waiting for Sydney to merge. Dated entries below use the old paths:
`lucklotter/edit/Ep1` is now `content/Lucklotter/Ep1/work`, `Making ai personal/raw/Ep3`
is `content/Making AI Personal/Ep3/work` (its clips are in `Ep3/raw`), loose `Why ME/` files
are in `content/Why ME/Reel1`, and `output/` is now `final/`.

### What remains in the production studio (as of 2026-12-08)

This list replaces the "Next", "Still open" and "Open decisions" lines in the dated entries
below. Keep it current.

**Waiting on Sydney**
- Film the first real take: one side lamp, other lights off, away from a plain wall, fixed
  focus and exposure, SDR (HDR is not handled), 4K 30 fps.
- Approve the first real `--engine remotion` video. `ffmpeg` stays the default until then.

**Next, in Sydney's order (when Sydney asks)**
1. Lighting and shading.
2. Camera shots.

**Planned in the upgrade design, not built**
- Google Flow prompt handoff (prompts in the episode's `work/assets-needed/<video>.md`,
  files saved in the episode folder).
- Lemo-Opuscar inserts in the remotion engine (`--insert` is refused there).
- B-roll in the remotion engine.
- Chart grow effect.

**To check on the first real take**
- Face brightness floor (80) and cut-out jitter limit (0.25) are tuned on one clip only.
- Time from reviewed plan to first render: target under 45 minutes of Sydney's attention.
- Watch the full-screen effects in motion: they were checked on still frames only. The
  picture effects have not been run through the `build_short.py` command.
- Short phone takes land near -14.7 LUFS.

**Known minor issues (details in `docs/superpowers/progress.md`)**
- A render needs internet, because fonts load from Google.
- No command to skip a missing picture or to mark a video approved.
- No progress output during the cut-out.
- A long text effect and a card can overlap at the top.
- A resumed cut-out can pop slightly at the edge.
- `--name` splits the status across two files.
- An effect without `first` raises `KeyError`.
- `--engine openfilm` fails: the OpenFilm CLI changed (GitHub issue #1).

**Older factory items**
- rules.md upgrades 4 to 8 (contextual b-roll, sound design, caption craft, QC gate,
  packaging) were manual as of 2026-11-27.
- Pick a licensed music bed (not Spotify) and decide whether `--beats auto` feels right.

**Open decisions**
- The GPU model mismatch noted under "Hardware".
- Whether the crt-scanlines-dark cutaway carries a big keyword title instead of captions.
- Two-pass loudnorm if -14 LUFS must be exact on short clips.
- Whether the gain plus `alimiter` step from the Ep3 assembly goes into `build_short.py`.

**Content in flight**
- None recorded. Making AI Personal Ep3 is closed: all three parts are posted (Sydney,
  2026-12-13).

### History

- 2026-11-27: factory set up. Folders, loops, transcription, builder, OpenFilm
  template and this file created. End-to-end self-test with a synthetic 30 s
  voice clip ("um"/"ah" included): CUDA transcription 3.2 s, 66 words; cut to
  19.0 s in 9 segments with both fillers removed; 2 overlays; 25 caption cues.
  Both engines produced 1080x1920, 30 fps, h264 + AAC 192k. Loudness -15.3 LUFS
  (ffmpeg engine, single-pass loudnorm) and -14.8 LUFS (OpenFilm engine). Test
  files were removed.
- 2026-11-27: switched to per-content-project work folders (raw/, transcripts/,
  projects/, output/ inside each content folder); root work folders removed.
  Retested with a folder name containing spaces: transcribe, build --all, skip
  of already-built videos, and OpenFilm look all pass. No git repo, by Sydney's choice.
- 2026-11-27: upgrades 1-3 of rules.md built and tested on a synthetic take with a retake,
  a restart, a tangent, fillers and hiss: content-aware plan (plan_edit.py + review),
  voice polish (noise floor -12 dB), two-pass loudness (-14.1 LUFS), speech-tail
  edge extension, end hold, ASS captions matched to OpenFilm, face-anchored punch-ins.
  Upgrades 4-8 (contextual B-roll, sound design, caption craft, QC gate, packaging)
  still manual; 4 waits for a real take in a content project's raw/.
- 2026-11-29: Making AI Personal Ep3 (RAM series), three rough drafts built outside the factory
  pipeline, in `Making ai personal/raw/Ep3/` (proxies/, audio/, transcripts/, cuts/, exports/,
  tools/). Drafts: `exports/ep3-part{1,2,3}-draft.mp4` (90.5 / 89.6 / 96.2 s, -14.0 LUFS) with
  placeholder cards; `clip-map-verified.md` and `ep3-edit-report.md` hold the verified clip map,
  takes, pickup list and graphics list. faster-whisper `large-v3-turbo` is now cached
  (more accurate than `small` on numbers; used to verify "288" and "no new GPU").
  Deviation: `Ep3/tools/assemble.py` puts gain plus `alimiter` before two-pass loudnorm because
  the quiet phone audio (-27 LUFS, sharp peaks) made linear loudnorm miss -14. Not in
  `build_short.py`; needs Sydney's yes before it goes there.
  Next for Ep3: pickups (P1 L5 "sold out for all of 2026", P1 L1 "This S10", P3 outro "If your"
  and "in your budget", P3 L2 shrinkflation sentence), fix the OpenAI card label ("letters of
  intent"), then OpenFilm or Blender graphics for the placeholder cards.
- 2026-11-29 (later): Ep3 Part 1 motion graphics built with Lemo-Opuscar (Dark Tech Keynote,
  accent #FFD400, silent), project `Making ai personal/raw/Ep3/ep3-mg/` (`sh build.sh 1` renders
  all beats; each under 6 s, timed to words from `tools/assemble.py 1 --plan`). Part 1 draft
  rebuilt with them. Next: Sydney's verdict on the look, then Parts 2 and 3 the same way.
  Library bugs on Windows (setup.sh: MSYS path rewrite breaks `demo`, `.venv/bin` vs `Scripts`)
  were reported, not patched.
- 2026-11-29 (latest): Sydney asked for a whiteboard story. Part 1 motion graphics v2 in
  `Making ai personal/raw/Ep3/ep3-wb/` (Lemo-Opuscar Whiteboard Explainer, engine ported to
  1080x1920, one continuous board, 17 beats under 6 s each, `sh build.sh 1`). The reel now uses it
  (`EP3_MG=ep3-mg` switches back to the keynote set). Next: Sydney's verdict, then Parts 2 and 3
  on the same board style; marker and magnet sounds are an optional next pass.
- 2026-11-29 (v3): Part 1 whiteboard now has board foley (ep3-wb/tools/foley.py, numpy only,
  mixed at FOLEY_REL_DB = -7 in tools/assemble.py; limiter 0.7), smaller pens, numbers that land
  clean, camera drift and punch-ins. Parts 2 and 3 still have placeholder cards; P1 pickups
  (line 5 "sold out for all of 2026", line 1 "This S10") still open before posting.
- 2026-12-07: Lucklotter Ep1 ad, built outside the factory pipeline from
  `lucklotter/raw/Ep1/Lucklotter_Ep1_Edit_Plan.md`. Current cut: **v5, 48.0 s**, 1080x1920, 24 fps,
  -14.1 LUFS, true peak -1.9 dBTP. Files: `lucklotter/edit/Ep1/Lucklotter_Ep1_RoughCut_v5.mp4` and
  `_v5_nocaptions.mp4`, `VO_v5.wav`, `music_sfx_v5.wav`, `captions_v5.srt`. Earlier versions are
  kept, and v2 to v5 MP4s are also copied into `raw/Ep1` at Sydney's request. The source clips in
  raw are never modified (checked against `edit/Ep1/check/raw_sha256_before.txt`).
  - Rebuild: `sh tools/make_all.sh` (vo.py, then audio.py, then build.py; build alone is about
    6 min). `build.py --frames 1.0,2.0` writes QC stills to `check/`. Every output name carries
    the version, so bump the names in audio.py and build.py for a new version.
  - Story (PAS): a 3.5 s cold open on the empty towel chair: text "You'd notice if a regular
    stopped coming." with a brass "Right?" landing on the VO word. Sydney picked this hook:
    overconfidence plus a curiosity gap, paid off by "Brian never saw it". Then the ritual (F1),
    the cold empty shop with a Day counter (F3), and Brian too busy (F4). Then the numbers, narrated
    over the empty chair and the book: "Otis visited twenty-six times a year, spending eight hundred
    shillings each time." / "That's twenty thousand, eight hundred shillings a year, gone." /
    "And Otis is only one." (F5B chairs). Then Lucklotter spots the gap: Sydney's live shot (F6L,
    the phone lights up, Brian never touches it), the phone UI ("Sent automatically", "No action
    needed from you"), Otis walks back in (F7), and the golden-hour laugh (F8, Sydney's
    regeneration). End card: wordmark, "Regulars stay. Revenue builds. It still feels personal.",
    and "Book a demo, link in bio." in cream.
  - Timing lives in `tools/config.py`. COLD = 3.5 is the cold open in front. INS = 4.5 is inserted
    at v1 time 21.0. S() maps v1 times to film time and OLD() maps back for v1 overlays. F4_END
    and F5A_SPEED are also set there. `tools/vo.py` has its own DUR (48.0) and absolute paragraph
    slots that must be kept in step by hand. The HOOK env var (A/B/C) in build.py is obsolete:
    the old hook text is no longer drawn.
  - Voice: edge-tts en-US-AndrewMultilingualNeural, rate -6% (+3% on the last line), default
    pitch. Sydney wants the best tone over a native accent (memory vo-voice-choice).
  - Finish: captions sit on adaptive plates, at least 5.3:1 contrast. Burned captions skip the
    cold open, but the SRT keeps it. The full-frame end dim was dropped at Sydney's request; a
    soft local plate holds the end card at 5.4:1 or better. Music is numpy-synthesised (original):
    out on the numbers, back on the relief, and absent in the cold open.
  - Deviations from this file's specs, by the brief: 24 fps, 14 Mbps VBR, AAC 320k, and the
    length grew from 40 s to 48 s with Sydney's approval.
  - Open items, all closed 2026-12-07 (Sydney is handling them himself):
    - (1) edge-tts is not a commercial licence. Re-voice through Azure AI Speech (same voice,
      F0 free tier) before the ad runs; creating the resource needs Sydney's yes.
    - (2) The wordmark is a typeset placeholder until Sydney supplies the real logo.
    - (3) Whisper writes the brand as "Le Clotter" in context at 35.2 s. It sounds like
      Lucklotter, but needs Sydney's ear.
    - (4) Unconfirmed: Sydney asked to drop "the fade out". The picture dim was removed; the
      music's 1 s fade at the end was kept.
- 2026-12-07 (later): Lucklotter Ep1 **v6, 53.9 s** (-14.0 LUFS, true peak -1.9 dBTP), same folder and
  file pattern (`_v6`), also copied into `raw/Ep1`. v5 scripts and VO are kept in `edit/Ep1/tools/v5/` and
  `audio/vo/v5/`.
  - Sydney's rule from this cut: tone and pacing come before clip time. The voice now leads and the
    picture follows. `tools/vo.py` speaks each line in a tone preset (TONES: wpm target, pitch in Hz,
    volume) with designed pauses, then writes `audio/vo/warp.json`. `config.py` exposes WARP (v6 to v5
    time) and UNWARP; build.py renders frame t from WARP(t), and audio.py places SFX and music sections
    at UNWARP(v5 time). Shots may tighten to 85% or stretch as far as the voice needs. The slowed shots
    (F3, F6L, F7, F8) now use frame blending.
  - Tone map, from prosody research (Niebuhr on charisma: higher peak pitch, wider range, short
    phrases; Van Zant and Berger 2019: volume variation signals confidence; speech rate helps only up
    to a point): hook about 205 wpm with +12 Hz, "Right?" +22 Hz, story about 165 wpm, tension and
    numbers about 140 wpm with lower pitch and quieter, the "gone." punch after a 0.45 s beat, a
    brighter turn on the Lucklotter line, a slow close. Pauses are 0.15 to 0.65 s.
  - Hook text is now centred on the frame (y 905 and 1075) at Playfair 78 and 132 on a soft dark
    plate, with "Right?" punching in from 135%. The on-screen line is still "You'd notice if a
    regular stopped coming." (the VO says "your best regular").
  - Whisper now transcribes the brand as "Lucklotter", which closes open item (3). The close is
    spoken "Regulars... stay." because at the slow rate "Regulars stay" was heard as "regular stay".
  - Not rebuilt for v6: the side graphics in `graphics/` (still on v5 timing). Run without
    `--skip-graphics` if they are needed. Open items (1), (2) and (4) were closed by Sydney on 2026-12-07.
- 2026-12-07 (latest): Lucklotter Ep1 **v7, 47.2 s** (-14.1 LUFS, true peak -1.8 dBTP), `_v7` files, also in
  `raw/Ep1`. v6 scripts and VO kept in `tools/v6/` and `audio/vo/v6/`. Sydney found v6 slow after the hook:
  every tone after the hook is about 20 wpm faster (story 188, tension 168, numbers 162, turn 190,
  relief 182, close 158; turn fixed at rate +0%), pauses are 30% shorter (PAUSE_SCALE 0.70), TAIL 0.22, END_HOLD 1.2, and shots
  may tighten to 78% (MIN_FIT). The hook text now matches the VO: "You'd notice if your best regular
  stopped coming." The Lucklotter line stays at edge-tts rate +0% (about 173 wpm): at +5% and above
  Whisper hears "Lucklotters spotted". Final length 47.2 s.
  - Ep1 is finished. Sydney closed every remaining Ep1 item on 2026-12-07 and is handling them
    himself: the Azure re-voice, the real logo, the end music fade, the v5-timed side graphics in
    `graphics/`, and the listening check. Nothing is open for Claude on Ep1.
- 2026-12-07 (factory upgrade): `--engine remotion` built with per-video looks (see
  "Motion graphics engine"). Tested end to end on a 10 s copy of series-intro in `_e2e/`
  (`_e2e/three-looks.mp4`). Plan and ledger: `docs/superpowers/`. Reviewed and fixed the same day
  (63 tests pass; a recut reuses finished cut-out frames). Deferred minors are listed in
  the ledger. `_e2e/` and `_e2e two/` are test projects, safe to delete on Sydney's yes. Next: Sydney films a
  real take (one side lamp, away from a plain wall, 4K 30 fps), then the remaining
  effects, Lemo-Opuscar inserts and the Google Flow handoff get their own plan. Open:
  short phone takes land near -14.7 LUFS (linear loudnorm limited by peaks).
- Next: drop real footage in `raw/` and run the batch; pick a music bed (licensed,
  not Spotify) and decide whether `--beats auto` snapping feels right.
- Open decisions: the GPU model mismatch above; whether the crt-scanlines-dark
  cutaway should carry a big keyword title (a page) instead of plain captions;
  two-pass loudnorm if -14 LUFS has to be exact on short clips.
- 2026-12-07 (night): 15 full-screen effects added to the remotion engine
  (`remotion/src/effects/screen/`, table under "Motion graphics engine"). Sydney approved
  them from `_lab/effects-preview-v5.mp4`. Phantom hand uses the Google Flow clip in
  `fx-assets/`. Tear away and paper scraps are ported from HyperFrames (Apache-2.0, see
  `vendor/REGISTRY.md`). 93 tests pass; all 15 rendered through the pipeline and checked
  on still frames. Next, as Sydney set it: lighting and shading, then camera shots. Still
  open: first real 4K take.
- 2026-12-08: deleted the test material on Sydney's yes (`_lab/`, `remotion/src/lab/`,
  `_e2e/`, `_e2e two/`, the `.bak-fx2` backups), so the `_e2e/` and `_lab/` paths above no
  longer exist. The Flow prompt for the phantom hand now sits in
  `fx-assets/phantom-hand-flow-prompt.md`.
