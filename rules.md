# Workflow rules for every short

These are the working rules for every edit in this factory. Read this file
before touching any video, and follow it over default habits. CLAUDE.md holds
the hard specs (1080x1920, 30 fps, 120 s max, NVENC flags) and the folder map;
this file holds how an edit is made. Where the two disagree on a creative call,
this file wins; the hard specs in CLAUDE.md always win.

Each rule carries a status:
- **[built]**: `build_short.py` does it.
- **[manual]**: not automated yet. Claude does it by hand for each video and
  says so in the report. Building the automation needs Sydney's go-ahead.

---

## 0. Assets first: always ask

Quality comes from the material, not the effects. Before editing a video, read
its transcript and list what is missing, then ask Sydney in one round of
questions. Never silently fill a gap with generic stock, a glitch loop or a
made-up visual.

Ask for, whenever it applies:
- **Visual proof for claims**: screen recordings, product shots, app screens,
  Figma frames, GitHub pages, results or numbers on screen. Name the exact
  moment: "at 0:14 you say the dashboard loads in 2 s; do you have a screen
  recording of it?"
- **Music bed**: a licensed track or a royalty-free source Sydney picks.
  Spotify is mood reference only, never in a video.
- **Brand kit**: fonts, colors, logo, handle, for captions and text cards.
- **Spelling of names and terms** that Whisper may get wrong (people, products,
  tools), as a glossary for captions.
- **The CTA and the topic** of the video, if the transcript does not make them
  clear.
- **Cover frame preference** and any text for it.

First look in the project's own episode folders (for example
`content/Why ME/Reel1/raw/` already has screen recordings and screenshots), then propose: "I found X and Y for
these moments; still missing Z." If Sydney has nothing for a moment, say what
will stand in (a kinetic text card, a Lemo-Opuscar insert under 6 s) and get a
yes before using it.

## 1. Content-aware edit pass [built: draft + builder; the review is Claude's job]

Silence cutting only removes dead air. Before cutting, Claude reads the full
transcript and settles an edit plan in `work/plans/<stem>.json` of the episode:
1. `python plan_edit.py "<Project>/<Episode>" <video>` drafts it: sentences, likely
   retakes, restarts inside a sentence (`drop_words`), hook candidates, emphasis.
2. Claude reviews every line (`--show --index` prints word indices), fixes keep /
   drop, picks the hook, trims emphasis to what matters, writes a short `notes`
   line, and only then sets `"reviewed": true`.
3. `build_short.py` refuses a plan that is not reviewed.

What the review decides:
- **Retakes and false starts**: when a sentence is said more than once, keep
  the best take (usually the last complete, fluent one) and drop the others.
  Drop sentences that break off and restart.
- **Tangents**: cut asides that do not serve the one point of the video.
- **Cold-open hook**: pick the strongest line (a bold claim, a result, a
  question, a conflict) and move it to the first 2 s. The video must earn the
  next 3 s in its first 2.
- **Emphasis words**: mark the 1 to 2 words per sentence that carry the meaning,
  for captions (rule 6) and sound hits (rule 5).
- **Structure check**: hook, setup, payoff, CTA. If a part is missing in the
  footage, tell Sydney instead of faking it.

Show Sydney the plan (hook line, what is cut and why, new length) before the
render when cuts remove meaning, not just mistakes.

## 2. Voice polish [built]

Bad audio loses viewers faster than plain visuals. Every voice goes through this
chain, in this order (starting values; adjust by ear and by measurement):

1. `highpass=f=80` (rumble, handling noise)
2. `afftdn=nf=-25` (broadband noise; back off if the voice turns watery)
3. `equalizer=f=250:t=q:w=1:g=-2` (mud) and `equalizer=f=3500:t=q:w=1.2:g=2.5` (presence)
4. `acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=2`
5. `deesser=i=0.4`
6. Two-pass `loudnorm` to exactly -14 LUFS integrated, true peak at or under
   -1.5 dBTP (first pass measures, second pass applies the measured values).

Built as: the chain runs once over the whole recording into
`work/projects/<name>/assets/voice.wav` (`voice.chain` in template.json); both
engines play the voice from that file. The ffmpeg engine measures the final mix
and applies two-pass loudnorm. Measured on the test clip: -14.1 LUFS, noise floor
down 12 dB. AAC encoding can lift the true peak to about -1.3 dBFS.
Cut edges are pushed out while the audio is still speech (up to 0.35 s after a
word, 0.15 s before), because Whisper often ends words before their last
consonant, and the last line is held 0.4 s so the ending breathes.

Over-processing is worse than none: no pumping, no lisping from the de-esser,
no underwater denoise. If the source is bad (echo, clipping, wind), tell Sydney
and ask for a cleaner take or a separate mic track before polishing.

Colour carries the story (`--engine remotion`): when reviewing the plan, propose the look
and mark the moments that need a mood, such as `gloomy` on bad news. Sydney approves both.

## 3. Punch-in framing on cuts [built]

Jump cuts should look intentional. Alternate framing on consecutive talking-head
segments: 100%, then about 112%, then back, centred on the face.
- Hard limit 115% (`spec.punch_in_max`), approved by Sydney 2026-11-27. Never
  crop to change the aspect ratio.
- No two zoom changes within 1 s; very short segments keep the previous framing.
- Return to 100% after a B-roll cutaway.
- Keep the face clear of the caption band (rule 6).

Built as: `build_short.py` finds the face in each segment with OpenCV's YuNet
detector (`tools/models/face_detection_yunet_2023mar.onnx`, 3 frames per
segment, largest face wins), alternates 1.0 / 1.12 from the second segment on,
and anchors the zoom on the face so it stays in place and only grows. Every cut
also gets a short punch that eases back over 0.18 s, capped so the peak stays
at or under 1.15. No face found: anchor falls back to `punch_in.fallback`
(centre, 35% down). `--no-punch` turns it off. Not built yet: resetting to
100% after a contextual cutaway (comes with rule 4).

## 4. Contextual B-roll, glitches as transitions only [manual]

Cutaways still land every 6 to 10 s (2 to 4 s each), but they show something
that matches what is being said. Fill them in this order:
1. The project's own material in its episode folders (screen recordings, screenshots, Figma,
   GitHub, product footage), matched to keywords in the transcript.
2. Assets Sydney provides after the rule 0 ask. Then stock footage Sydney approved from
   the sheet (`footage.py`, `--engine remotion` only). Stock never goes in without that
   approval.
3. Kinetic text cards on key claims (OpenFilm pages) or Lemo-Opuscar / WebGL
   inserts, strictly under 6 s.

The glitch loops in `broll-library/` are demoted to 0.3 to 0.6 s transitions on
topic changes only, never as 2 to 4 s overlays on top of the speaker. If a
stretch has nothing relevant to show, ask (rule 0) rather than glitching it.

**On `--engine remotion` videos** there are no fixed glitch cutaways at all: the
plan's effects carry the pacing, each with an intent (CLAUDE.md, "Motion graphics
engine"). The glitch loops stay for the older engines only.

## 5. Sound design [manual]

- Whoosh on cutaway and topic transitions, a soft hit on emphasis words (at
  most one every 5 s), a riser into the payoff line.
- Sources: OpenFilm's free library (`npx -y openfilm@latest get ...`) or
  assets Sydney provides. Nothing unlicensed.
- Keep effects under the voice (roughly -18 to -12 dB relative to it) so they
  are felt more than heard. Never mask a word.

## 6. Caption craft [built: safe zone, word timing; manual: the rest]

- Captions stay in the safe zone: centred, 80% wide, between 25% and 72% of the
  height. [built]
- Highlight only the 1 to 2 emphasis words per cue from rule 1, not every word
  in turn.
- Correct spelling from the rule 0 glossary; never ship a misspelled name.
- At most one sticker or emoji per 10 s, only where it adds meaning.
- Captions never cover the face: check the face position per segment and move
  the caption up or down within the 25 to 72% band when they would overlap.

## 7. QC gate before the final render [manual]

No final render goes out unchecked:
1. Render a fast proxy (low resolution or `--engine none` plus `openfilm look`).
2. `npx -y openfilm@latest look --full` on the render: no black frames, white
   flashes, frozen pictures or jumping frames.
3. Run the `motion-design-critic` skill on the edit and fix what it finds.
4. Check the numbers: 1080x1920, 30 fps, at most 120 s, h264_nvenc and AAC
   192k, -14 LUFS (plus or minus 0.5), true peak at or under -1.5 dBTP.
5. Check the first frame works as a cover and the hook lands in 2 s.
6. Only then render the final NVENC file, and report what was checked, where
   the screenshots are, and anything that could not be verified.

## 8. Packaging [manual]

- Check the vidIQ credit balance first and say what the run will cost.
- vidIQ for title ideas, hook-line scoring and thumbnail scoring.
- Export a clean cover frame (1080x1920 PNG) from the strongest moment.
- Drafts only. Never post, publish or schedule anything without Sydney's
  explicit yes.

## 9. When something breaks

Find and fix the root cause. Never swap in a workaround (a different decoder,
a skipped step, a fake asset) without asking Sydney first. Explain the cause,
the proper fix and its trade-offs, then wait for a yes.
