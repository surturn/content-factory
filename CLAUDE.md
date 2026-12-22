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

### Overlay effects (both engines)

Built once in `fx/overlays.py` (seconds in, one event dict out), drawn by Remotion from
`props.json` and by hand-made Lemo-Opuscar pages with `fx/lemo/kit.js`.

- `counter`: a number that counts up and lands on the word that says it.
  `{"name": "counter", "intent": "proof", "first": 40, "last": 44, "from": 0, "to": 10000,
  "prefix": "+", "suffix": "", "decimals": 0, "label": "followers"}`. `last` is the word it
  lands on. It sits in the floating card's slot, so the two may not overlap.
- Colours per source or section: `"palette": {"micron": "#4DA3FF", "skhynix": "#FF7A1A"}`
  in the plan (at most 6, tags in lowercase letters, digits and `-`, each at least 4.5:1 on
  `fx.palette_ground`). `"tag": "skhynix"` on a `text-behind`, `floating-card` or `counter`
  gives it that colour; `"tag_words": [{"first": 40, "last": 44, "tag": "micron"}]` lights those
  caption words up in it (`occurrence` works as for effects). No tag keeps the look's `accent`.
  An unknown tag, a dark colour or a tag on any other effect stops the build.
- Focus: `"focus": true` on a `floating-card` or `counter` dims and blurs the picture behind it
  (room and speaker, or the page's capture) for that moment, ramping in and out over 0.3 s; the
  card, captions and footage stay sharp. Numbers in `fx.focus` (`blur` px up to 30, `dim` up to
  0.8, `ramp` s). The face brightness check skips those moments, since the face is dimmed on
  purpose. On any other effect it stops the build. The blur darkens the outer edge of the frame
  slightly, like a light vignette.
- `caption-arrow`: the outro. `{"name": "caption-arrow", "intent": "transition", "first": 210,
  "text": "SOURCES IN THE CAPTION"}` shows that line (one line, up to 32 characters) and draws
  an arrow down to where the post caption sits, held to the end of the video. It must start in
  the last 4 s and at least 1 s before the end; one per video, nothing may start after it, and
  captions stop where it starts. `tag` colours the arrow. Position and timing are in
  `fx.caption_arrow` (`tip` is a guess at the TikTok and Reels caption, kept above the bottom
  bar at 88% and left of the side buttons at 85%). The build prints the line the post caption
  must open with: packaging (rules.md upgrade 8) has to deliver what the video promised.
- `interjection`: a viewer's question pops up as a grey chat bubble with a small `VIEWER` label,
  as a second voice. `{"name": "interjection", "intent": "pattern-break", "after": 57, "text":
  "wait, so build faster?"}` starts just after word `after` ends (no `first` or `last`) and stays
  0.3 s a word, at least 1.4 s. One line, up to 7 words and 40 characters. There is no pause in
  the cut: the bubble sits over the next words. It counts as an effect for the 10 s and 3 s rules.
  `tag` colours the label.
- `verdict`: a stamp at the top right that says how far the demo or claim on screen was checked.
  `{"name": "verdict", "intent": "proof", "first": 0, "last": 30, "verdict": "UNVERIFIED", "note":
  "demo only"}`. Verdicts and colours: VERIFIED green `#2EC27E`, UNVERIFIED amber `#FFB020`, SATIRE
  purple `#B57BFF`, OPINION blue `#4DA3FF` (each at least 4.5:1 on `#0B0C0E`). It holds from word
  `first` to word `last`, at least 1.5 s; `note` is an optional line under it, up to 28 characters,
  upper-cased. It slams in from 1.6x over 0.25 s and its right edge sits at x 1030, so its top stays
  below the 260 px top bar. Two verdicts may not overlap. It counts for the 10 s rule but not the
  3 s rule, since it sits on top of the demo it stamps. The verdict itself is Sydney's call per item,
  set when the item is sourced; any other value stops the build and lists the four.
- Icon strip and open-loop ring: black icons on a light pill tell the example story beat by beat,
  just above the captions (1020 to 1170 px), and a red ring at its right end spins while a question
  is open and closes on its payoff. Plan keys, not effects:
  `"icons": [{"first": 12, "icon": "user", "label": "you"}, {"first": 20, "icon": "car", "label":
  "airport"}]` (each pops in at the start of word `first` and stays until 4 s after the last one;
  up to 6, labels up to 10 characters, upper-cased) and `"loop": {"open": 3, "close": 88}` (word
  starts; it must stay open at least 1.4 s). The ring moves hidden, opening, spinning, closing,
  closed, gone, only through `move_loop` in `fx/overlays.py`. Icons and ring beats count for the
  10 s rule but not the 3 s rule. Neither may overlap footage or the caption-arrow. Icons: Tabler
  outline (MIT), vendored in `fx-assets/icons.json` (user, users, car, plane, building, home,
  phone, mail, inbox, calendar, clock, cash, credit-card, chart-bar, map-pin, world, robot, cpu,
  server, lock, key, shield, search, file-text, briefcase, school, shopping-cart, truck, heart,
  diamond, trophy, bulb, message, camera). An unknown name stops the build and suggests close ones.
  To add icons, put the Tabler name in `WANTED` in `tools/make_icons.py` and run it (it needs npm
  and the network; builds never do).

Lemo kit in a page: `python tools/lemo_kit.py <page folder>` copies `kit.js` in; the page adds
`<script src="kit.js"></script>`. In the page's `build.py`, build the events with `fx.overlays`
(import it with `sys.path.insert(0, str(Path(__file__).resolve().parents[5]))`), taking seconds
from `film.json` with `film_time(film, "job4", "salons")`, and store them in `film["fx"]`. Draw
with `KIT.drawCounter(x, t, ev, o)`. Focus: `focus_event([(a, b), ...])` in `build.py`, and
`KIT.drawFocus(x, t, ev)` after the capture is drawn and before the card. Outro:
`caption_arrow_event(start, total, "SOURCES IN THE CAPTION", load_fx()["caption_arrow"])` and
`KIT.drawCaptionArrow(x, t, ev, o)`; the page stops drawing its own captions from `ev.start`.
Viewer bubble: `interjection_event(film_time(film, "job2", "faster", edge="e") + 0.05, "wait, so
build faster?")` and `KIT.drawInterjection(x, t, ev, o)`.
Icon strip: `strip_event([(t, "car", "airport"), ...], end, load_icons())` and `loop_event(open, close,
total)` in `build.py`, stored as `film["strip"]` and `film["loop"]`; the page adds
`<script src="icons.js"></script>` (written by `tools/lemo_kit.py`), awaits
`KIT.loadIcons(strip.svgs)` before `window.READY`, then draws `KIT.drawStrip(x, t, strip, imgs,
{loop})` and `KIT.drawLoop(x, t, loop, {strip})`. Verdict: `verdict_event(a, b, "UNVERIFIED", "demo only")` and
`KIT.drawVerdict(x, t, ev, o)` (`o.right` and `o.y` move it; defaults 1030 and 360). Colours: `film["palette"] = check_palette({...}, "#0B0C0E")`
(the page background), `tag=` on the builders, `o.palette` to the draw calls, and
`KIT.tagColourAt(spans, t, fallback)` for the page's own caption words. `python tools/lemo_kit.py --demo` refreshes the demo page
in `fx/lemo/demo/`; its stills come from `node core/render/still.mjs <demo> 1.0 3.0` in `LEMO_LIB`.
Tests that render it run only when `LEMO_LIB` is set.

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
- Dark clips go nearly black with `grey-dots`: set `"look": "natural"` on that moment.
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

## Production team

`/produce <Notion brief | "Project/Episode" | idea>` runs one episode through four specialist
subagents in `.claude/agents/`, stopping at Sydney's calls (links and verdicts, hook and voice,
style, the final watch). The producer is a skill, not an agent, because subagents cannot start
other subagents. Progress per episode: `work/PRODUCTION.md`.

| agent | does |
|---|---|
| `researcher` | checks a Content Briefs item's claims, finds post links for carousel images or clips, writes them back to Notion and `work/RESEARCH.md` |
| `editor` | takes and reads, edit plan or spec, dead air, voice, mix at -14 LUFS |
| `motion-designer` | Lemo-Opuscar pages or the remotion plan's looks and effects, render, stills checked |
| `qc-packager` | rules.md rule 7 QC gate, then title, caption, hashtags, cover in `exports/<video>.post.md` |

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

Git (repo `surturn/content-factory`, private) holds the factory's code and text only. Nothing
under `content/` is versioned: no footage, renders or an episode's `work/` folder, hand-made page
code and notes included (Sydney, 2026-12-22; `.gitignore` ignores all of `content/`). The 157
episode files tracked before that were untracked the same day; their old versions stay in git
history, so git is no longer a backup for them.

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
   - `--engine none` only builds the project. `--engine openfilm` is broken: the OpenFilm
     CLI changed (GitHub issue #1).
5. Check `exports/<name>.mp4` in the episode folder. Rerunning `build_short.py` rebuilds
   the project and overwrites any hand edits in `work/projects/<name>/`.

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
  `large-v3-turbo` is cached too: more accurate on numbers, use it to check a doubtful word.
- Remotion 4.0.549; every render uses `--gl=angle`.
- Gemini review (`python review.py <video>`): a Gemini Flash model watches a finished video
  (2 frames a second, sound on) and writes `<video>.review.md` and `.review.json` beside it:
  hook verdict, then notes with time, kind, severity 1 to 10 and a fix. The key is
  `GOOGLE_API_KEY` in `.env` (free tier; the script reads it, never print it). Google may use
  free-tier uploads, so review only videos that will be posted anyway, never client footage.
  The upload is deleted after the review. Every Gemini call goes through `fx/gemini.py` (key,
  model choice, retries, uploads): its `check_sendable` refuses any file outside an episode's
  `exports/`, `work/stock/`, `work/footage/` or `docs/references/` before upload, and anything in
  `_captures/` always. `review.py --public` sends a video from elsewhere that is public on purpose.
  The free tier has no Google Search grounding and no image generation (checked 22 Dec); the
  Gemini plan is issues #35 to #40. Machine notes are leads, not facts: on Ep3 Part 3
  one severity-8 note was wrong and its time pointed at the wrong scene. Check each by eye.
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

Current as of 2026-12-22. The full dated log up to 2026-12-13 is in git at commit 126275e.

**Layout (2026-12-13).** Takes sit loose in the episode folder, every video worth watching is in
the episode's `exports/`, everything else in `work/`. `raw/`, `final/`, `work/exports/` and the
root `finished/` are gone; stock clips moved from `raw/footage/` to `work/stock/`. Design and plan:
`docs/superpowers/*/2026-12-13-episode-layout*`. Undo: `python tools/move_episodes.py --undo`,
which puts the old layout back and re-checks every file by SHA-256. Run it before any
`git revert`, and before `move_content.py --undo` (the 2026-12-08 move). Old notes, commits and
docs use the old paths: `<episode>/raw/X` is now `<episode>/X`; `final/` and `work/exports/` are
now `exports/`.

**Branches.** `main`, plus one feature branch per issue in its own worktree under `Content.wt/`
(named after the feature, no prefix). Merged branches and worktrees are deleted on Sydney's yes.
Since 22 Dec Claude may merge a PR when Sydney says so for that PR in the conversation;
`guard.py` asks Sydney to confirm each merge. `agent/content-restructure` was retired on 22 Dec. The unfinished shared OpenFilm
timeline is the tag `archive/shared-timeline` (restore:
`git checkout -b agent/shared-timeline archive/shared-timeline`).

### Episodes

- **Dead-air pass, 2026-12-19 (Ep4 to Ep7)**: `exports/ep4-v7.mp4` (67.3 s), `ep5-v2.mp4` (59.4 s),
  `ep6-v2.mp4` (69.4 s), `ep7-v2.mp4` (68.5 s), all -14.0 to -14.2 LUFS, none seen by Sydney yet. Sydney's
  calls: pauses capped at 0.25 s, end cards about 1.5 s after the last word. New shared helper
  `tools/vo_tighten.py` (tests in `tests/test_vo_tighten.py`): finds silences by level (AI voice -40 dB,
  phone takes -40 dB with `lead=0.10`), never cuts within 0.2 s after a Whisper word end (capped 0.15 s into
  the silence, because Whisper also stretches words over pauses) and moves every page time to match. -36 dB
  clipped word endings ("Minis", "meeting"); the onset guard is off because Whisper starts words early.
  Built in new folders (`lemo-v7` for Ep4, `lemo-v2` for Ep5 to Ep7); the old ones still rebuild the old
  versions. Ep5's page and score have hard-coded times: `tools/retime.py` moves them all, and keeps the
  designed beat 54.40 to 57.20 s. Pronunciation: the wav2vec2 phoneme model
  (`facebook/wav2vec2-lv-60-espeak-cv-ft`, Apache-2.0, in the HF cache, run from `tools/venv-matte`) hears
  George say all three Ep4 "Rongai" the same (/rVNgaI/), and Sydney's Ep7 "as you" as "as". Whisper's
  "rongi", "Nelapa" and "us you" were Whisper's errors, so no voice was changed. Ep5's end card is now too
  short to read: its CC BY credits go in the post caption (text in Ep5 `work/lemo-v2/NEXT.md`).

- **Lucklotter Ep1**: finished (v7, 47.2 s, 24 fps, -14.1 LUFS). Hand-made in `work/` from
  `Lucklotter_Ep1_Edit_Plan.md`: `sh tools/make_all.sh` rebuilds (vo.py, audio.py, build.py),
  timing in `tools/config.py`, every output name carries the version. Spec deviations approved by
  Sydney: 24 fps, 14 Mbps VBR, AAC 320k, 47 s. Sydney handles the rest: Azure re-voice
  (edge-tts is not a commercial licence), the real logo, the listening check. Sydney's rule from
  this ad: tone and pacing come before clip time; the voice leads, the picture follows.
- **Making AI Personal Ep3** (the RAM series): closed, all three parts posted. Hand-made in
  `work/`: `tools/assemble.py <part>` cuts each part from `proxies/` and `audio/`; motion graphics
  in `ep3-mg/` (keynote), `ep3-wb/` (whiteboard, Parts 1 to 3) and `ep3-paper/` (paper desk,
  Part 3); on-camera pieces built with `build_short.py --piece`. Pexels sources in `pexels/`.
- **Making AI Personal Ep4** (dwarf planet / Rongai clinics, script "Sun 13" in
  `_captures/2026-w50/scripts-matched.md`): **v6** `exports/ep4-v6.mp4` (70.4 s, -14.0 LUFS,
  peak -2.0) built 2026-12-19, Sydney likes it ("Cool, i like it"); not yet marked approved or
  posted. Open before posting: Whisper heard "Rongai" as "rongi"/"Rungai" in the found and gap
  lines, so George may mispronounce it (captions are fixed; a re-voice of one line costs 28
  vidIQ credits, 122 left); the search-overview shot holds about 10 s with only highlights
  changing; the AI voice may need the platform AI label. Sydney's direction: AI voiceover
  (vidIQ, George, 28 credits, tags set the tone per line), Sydney not on screen at all, motion
  graphics in Lemo-Opuscar's "Visual Investigation" style (no "Vox" style exists in the
  library), "Making AI Personal, Not Boring" as the header and end card. Built in
  `work/lemo-v6/`: `python build.py prep`, then from `~/lemo-opuscar`
  `node core/render/video.mjs <lemo-v6> --size 1080x1920 --fps 30`, then `python build.py final`.
  Voice lines in `lemo-v6/vo/` (mp3 + Whisper large-v3-turbo word times). The AI voice may
  trigger platform AI labels. v5 swaps the jumbled on-camera
  "telescope" (take 195629, 1.58-2.23 s) for the voice-over take's reading (195532, 37.40-37.96,
  -5 dB), picture unchanged (`swap` in the edit spec). Whisper's word edges were wrong there; the
  window was found by transcribing cut candidates. Gemini A/B: 7.5/10, a faint room-tone change at
  the seams. v4 fixes v3's audio: loudnorm in the
  same ffmpeg graph as the video dropped 3 s after the cold open, so "On Tuesday" was lost and
  the voice ran 3 s early. `ep4.py` now normalises to `work/cuts/audio/mix_ln.wav` first.
  `build_short.py` (`audio_graph`) and Ep3's `assemble.py` also run loudnorm beside the video:
  not checked for the same fault yet. v2 drops the hook line: after the rewind
  it goes straight to "On Tuesday, Anthropic said" (Sydney). v3 takes each on-camera sentence from
  the take with the best eye contact (Sydney: "less like I'm reading"), scored by
  `work/tools/gaze.py` (MediaPipe face landmarker, eyeLook blendshapes; model `face_landmarker.task`,
  Apache-2.0, from storage.googleapis.com/mediapipe-models, not in the repo). Sydney reads from a
  screen below the lens on most takes, so even the best takes score only 0.30 to 0.43. Hand-made: `work/tools/ep4.py all` (edit spec
  at the top of the file: segments, shots, highlights, cards). Cold open "the map was just
  missing them", a rewind, then the reel; cut-out bottom-left over the captures, voice only on
  the Anthropic post and the Google Maps scroll, keyword highlights placed from OCR boxes. No
  music, Chrome bar kept. Ep4's folder also holds the 8 Mon 14 encryption takes
  (20261212_200734 to 202002), and `Ep6 internet sec/` holds a byte-identical copy of Ep4's
  20261212_195802 (Rongai take): where they belong is Sydney's call.
- **Transcription**: `batch_transcribe.py` now forces English (`--language`, default `en`):
  auto-detect heard Sydney as Swahili on 10 of 16 Ep4 takes and returned garbage.
- **Making AI Personal Ep5** ("Kenya ranked", script "Tue 15: Kenya and AI" in
  `_captures/2026-w50/scripts-matched.md`): **v1** `exports/ep5-v1.mp4` built 2026-12-19 (64.0 s, -14.1 LUFS,
  true peak -1.7), not yet seen by Sydney. Sydney's direction: Lemo-Opuscar `kino-montage` (Constructivist
  Montage) mixed with City Symphony, Kenya footage in intervals wherever Kenya comes up; Ep4's AI voice (vidIQ
  George, 14 credits); Sydney not on screen, screen captures of the source pages instead; the tagline spoken right
  after the hook. Hand-made in `work/lemo-v1/` (`sh build.sh`, or `sh build.sh final` for the export only): page
  `index.html`, assets from `tools/prep.py`, score and mix `audio/mix.py` (synthesised in numpy: the library's
  sample packs were not downloaded), claims and quotes in `FACTS.md`, credits in `CREDITS`, open points in
  `NEXT.md`. Footage (Wikimedia Commons CC BY, Pexels, Pixabay) is in `work/stock/` with `SOURCES.jsonl`. Gotcha:
  on this machine MASM sets a system-wide `LIB`, so the Lemo-Opuscar path goes in `LEMO_LIB`. Open before posting:
  AI label for the voice; Whisper hears "Lelapa" as "Nelapa" in the final mix (listen at 40.8 s); motion checked
  on stills only.
- **Making AI Personal Ep6** (`Ep6 internet sec/`, script "Mon 14: AI labs found cracks in encryption"): **v1**
  `exports/ep6-v1.mp4` built 2026-12-19 (72.2 s, -14.0 LUFS, peak -2.5); Sydney: "done" (19 Dec), not posted yet. Sydney's calls:
  Visual Investigation (the Ep4 v6 page), vidIQ George voice (14 credits, 94 left), Sydney not on screen, no music,
  Co-op not named ("three of four"). News clips cut from a company reel Sydney supplied (Fox News segments, cut to
  1.4 to 3 s, plus the company's own cards); **never name that company anywhere in the video**; the ATM shot was
  dropped. Hand-made in `work/lemo-v1/` (`python build.py prep`, render from `~/lemo-opuscar`, `python build.py
  final`); clip table in `work/stock/company-reel/SOURCES.md`; open points in `work/lemo-v1/NOTES.md`. Ep4's 8
  encryption takes were copied in (Ep4 keeps its own), unused in v1. Open before posting: the Fox clips can trigger
  copyright matching; the AI voice may need a label; the Bitcoin line says "still under $50,000" (true on 19 Dec,
  about $47,000), recheck before posting; motion checked on stills only.
- **Making AI Personal Ep7** (`Ep7 agent email/`, created 2026-12-19): **v1** `exports/ep7-v1.mp4` built
  2026-12-19 (75.8 s, -14.2 LUFS, peak -2.0), not yet seen by Sydney. Hand-made in `work/lemo-v1/` (`python asr.py`,
  `python build.py prep`, render from `~/lemo-opuscar`, `python build.py final`); stills from the captures, blur and
  highlight boxes from Windows OCR (`work/tools/ocr.ps1`, Sydney allowed it); Sydney's Gmail address is blurred too.
  Open before posting: listen to "Rongai" in the leads line; motion checked on stills only. Earlier notes: Script "Thu 17: AI agents
  get their own email" in `_captures/2026-w50/scripts-matched.md`, screen captures in
  `_captures/2026-w50/thu-17-agent-email/`. All 10 phone takes (20261212_203131 to 204908) transcribed, one take per
  script line (hook, minis, wait, job1 to job5, catch, close). Sydney's calls (19 Dec): Lemo-Opuscar "Visual
  Investigation" (the Ep4 v6 / Ep6 page), **Sydney's own voice from the takes, but Sydney never on screen** (audio
  only; every line is covered by screen captures or cards), no music, the intern-week close ("So this week I'm giving
  one an inbox, follow to see what it does"), "This week" trimmed from the Gemini Minis line, salon names and phone
  numbers blurred in the leads footage. Whisper gotchas: "Rongai" heard as "Rungai", "outreach" as "out-read",
  "internships" as "in turn ships", "chased" as "it's just" (large-v3-turbo confirms "chased"; "Rongai" still needs a
  listen). Edit spec with the chosen read per line, the picture per line and the sources:
  `work/lemo-v1/NOTES.md`. The Gemini Minis line has no capture of Sydney's, so Claude grabbed the two cited pages
  (Google Workspace blog and Android Headlines, both 10 Dec) with `work/tools/grab.mjs` into `work/stock/minis/`
  (Sydney's yes, 19 Dec). `work/tools/gaze.py` and `work/models/face_landmarker.task` were set up before
  the off-screen call and are unused.
  Ep6's folder still holds the byte-identical copy of Ep4's Rongai take 20261212_195802 (where it belongs is
  Sydney's call).
- **Daily Posts** (`content/Daily Posts/`, 22 to 23 Dec): three carousels from the 22 Dec Content Briefs
  (Claude Opus 5.6 + 3D Builds, OpenAI GPT-Ada, Google Antigravity mobile), 1080x1350 PNG and MP4 slides plus
  `exports/<name>.post.md`. Built with `_kit/` (`node _kit/render.mjs "<episode>"`; `carousel.html` draws the slide,
  a `media` slide with `video` gets the clip laid in by ffmpeg, no sound). Sydney's calls (23 Dec): no UNVERIFIED
  stamps, no analogies (the brief's Analogy field is ignored), own words minimal, lead with the real use case.
  Clips in each `work/stock/clips/` were downloaded on Sydney's yes. Not posted; reposted clips risk copyright claims.
- **Making AI Personal Ep1, Why ME Reel1**: hand-made, done. **Assetflow Ep1**: one WAV, nothing
  started.

### Open

**Waiting on Sydney**
- Film the first real take: one side lamp, other lights off, away from a plain wall, fixed
  focus and exposure, SDR (HDR is handled only in the remotion engine), 4K 30 fps.
- Approve the first real `--engine remotion` video. `ffmpeg` stays the default until then.
- Where `_captures/2026-w50/` (this week's screen recordings, by day and topic) and `_proof/`
  belong. Both still sit at the root.
- Floating card kicker sits under the TikTok and Reels top bar (issue #14, placement call).

**Next, in Sydney's order (when Sydney asks)**
1. Lighting and shading.
2. Camera shots.

**Post style (2026-12-22).** Daily posts are now faceless explainer reels (screen captures, stock,
motion graphics, voiceover, nobody on camera), hand-made as Lemo-Opuscar pages. Organic talking-head
videos still go through `--engine remotion`, so new effects are built for both engines.

**Overlay effects, built in Claude Code** (Sydney, 22 Dec: these are built here, not by Copilot;
all `coder:claude`). All seven are merged (22 Dec): number counter (#17, PR #24, adds the shared
base), one colour per source or section (#18, PR #26), picture dim and blur behind a card (#20,
PR #27), outro arrow to the caption (#21, PR #29), viewer interjection bubble (#19, PR #30), icon
strip with an open-loop ring (#16, PR #31; Tabler icons vendored, `tools/make_icons.py`), verdict
stamp on demos and claims (#23, PR #32; right edge at x 1030, centre y 360, not the spec's centre,
so it stays in frame and below the top bar). Shared design:
`fx/overlays.py` builds one event format from seconds; remotion reads it from `props.json`, Lemo
pages read it from `film.json` and draw with `fx/lemo/kit.js` (copied in by `tools/lemo_kit.py`).
All are checked on stills only; none has been in a real take yet.

**Production team** (PR #25, merged 22 Dec): project subagents in `.claude/agents/`
(researcher, editor, motion-designer, qc-packager) and the producer as the `/produce` skill. Drawn from reference reels seo.bros "open and close
loops" and bymoussari "caption selling" (both -14.2 LUFS, no gap between words over 0.2 s), and
hon_walubengo (b-roll cut on the first word of the phrase it shows, one cut per word in the hook,
long takes after, "Now," opening each section).

**Gemini plan (approved 22 Dec, free tier only).** Issues #35 to #40, all `coder:claude`. The free
key has no Google Search grounding and no image generation, so claim checks use Claude's web search
and Firecrawl with Gemini only reading the pages, and missing pictures come from vidIQ on Sydney's yes.
Done: #35 shared client `fx/gemini.py` with the send guard (PR #41) and #42 the hang fix (PR #43:
300 s HTTP timeout, timeouts retried like a 503, progress lines in `review.py`). Next, in order: #36
claim checks, #37 required review in the QC gate, #39 stock pre-screen, #38 reel breakdowns, #40
voice test. First live review: Ep4 `exports/ep4-v7.review.md` (22 Dec). Its severity-7 note was
wrong (it called the real "Claude Fable 5.2" and "Dec 8, 2026" made up, past Gemini's knowledge);
worth a look: header in the top 150 px, map labels in the bottom 384 px, small "PROMPT TO CLAUDE"
text at 00:25. A 41 MB upload takes 50 to 110 s here, and Gemini answered 503 "high demand" often.

**Planned, not built**
- Google Flow prompt handoff (prompts in the episode's `work/assets-needed/<video>.md`,
  files saved in the episode folder).
- Lemo-Opuscar inserts and b-roll in the remotion engine (`--insert` is refused there).
- Chart grow effect.

**To check on the first real take**
- Face brightness floor (80) and cut-out jitter limit (0.25) are tuned on one clip only.
- Time from reviewed plan to first render: target under 45 minutes of Sydney's attention.
- Full-screen effects in motion (checked on still frames only).
- Short phone takes land near -14.7 LUFS.

**Known minor issues** (details in `docs/superpowers/progress.md`, issues #8 and #10)
- A render needs internet, because fonts load from Google.
- No command to skip a missing picture or to mark a video approved.
- No progress output during the cut-out.
- A long text effect and a card can overlap at the top.
- A resumed cut-out can pop slightly at the edge.
- `--name` splits the status across two files.
- An effect without `first` raises `KeyError`.
- `--engine openfilm` fails (issue #1, closed 22 Dec as won't fix: use `remotion` or `ffmpeg`).

**Open decisions**
- The GPU model mismatch noted under "Hardware".
- Pick a licensed music bed (not Spotify) and whether `--beats auto` feels right.
- Whether the crt-scanlines-dark cutaway carries a big keyword title instead of captions.
- Two-pass loudnorm if -14 LUFS must be exact on short clips.
- Whether the gain plus `alimiter` step from Ep3's `assemble.py` goes into `build_short.py`
  (quiet phone audio, -27 LUFS with sharp peaks, made linear loudnorm miss -14).
- rules.md upgrades 4 to 8 (contextual b-roll, sound design, caption craft, QC gate,
  packaging) are still done by hand.
