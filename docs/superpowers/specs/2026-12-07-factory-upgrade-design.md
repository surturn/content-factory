# Video factory upgrade: design (v2)

Status: approved by Sydney, 7 Dec 2026, with the decisions below.

## Intent

Sydney films, but the edits do not look like the references. Make talking-head shorts keep the
speaker on screen, with depth, a dark grade and motion graphics around and behind them, without
making each video a one-off build. Build on existing open source work instead of writing every
effect from scratch.

References (look, judged from sampled frames):
- https://vt.tiktok.com/ZSsTPDKq5/
- https://vt.tiktok.com/ZSsTf3VoQ/
- https://vt.tiktok.com/ZSsTfshwo/

For product launch videos later: `ZSsTfc65F`, `ZSsTPyGLw`, `ZSsTPkEVG`.

## Goals

- Speaker cut out, so text and graphics can sit behind them.
- One reusable dark grade with vignette and background blur.
- A small library of named effects, called from the edit plan.
- Remotion and Lemo-Opuscar for motion graphics.
- Anything needing AI generation becomes a Google Flow prompt that Sydney runs.
- Reuse vetted community code and skills.

## Non-goals

- New camera angles from a single take.
- Paid AI editors or paid model APIs.
- Auto-posting.
- Linking shipped product features to posts (next design).

## Anti-goals and their checks

| Anti-goal | Check |
|---|---|
| Speaker hidden behind full-screen graphics | Speaker visible at least 80% of runtime. Full-screen inserts at most 6 s each. |
| Flickering or chewed hair edges | Matte edge difference over 30 consecutive frames, plus a 3x look at hair. Fails on visible jitter at playback speed. |
| Setup slows the 2 posts a week | First real video: under 45 minutes of Sydney's attention from reviewed plan to first render. |
| Effect soup, or a flat stretch | Something changes at least every 6 to 10 s. At most one new effect per 3 s. Each effect states its intent: emphasis, proof, pattern break or transition. |
| Face goes dark under the grade | Mean luma of the face region stays above a floor set during the proof. Build fails below it. |

New-style videos do not use the old fixed glitch and artifact cutaways.

## Constraints

- Windows, 6 GB VRAM. Run transcription, cut-out and rendering one at a time.
- 1080x1920, 30 fps, 120 s max, existing NVENC flags, caption safe zone, -14 LUFS.
- Raw footage is never modified.
- Cropping is allowed where the picture needs it (Sydney, 7 Dec 2026). This relaxes the factory's
  never-crop rule.
- Held zoom at most 115%. Zoom-through transitions may go higher for under 0.5 s.
- Third-party code is copied at a pinned commit and read before it runs.

## Approach

Upgrade the factory, add Remotion and Lemo-Opuscar, borrow vetted code. Rejected: rebuilding
everything in Remotion (throws away working cuts and captions) and paid AI editors.

## Reuse

Rules: check the licence first (MIT, BSD, ISC, Apache-2.0 fine; GPL and AGPL risky); read every
script that uses the network, spawns processes or downloads models; use a throwaway virtual
environment; copy only the needed files into `vendor/<name>/` with the LICENSE; record each
source in `vendor/REGISTRY.md` (URL, licence, commit, what was taken, date). Re-check licences
every 6 months and before client work. Stars are a weak signal.

| Source | Licence | Take | Watch out |
|---|---|---|---|
| Dryxio/effects-skill (commit `033fae2`) | MIT | Effect library, Remotion compositions, BiRefNet-portrait cut-out | `trust_remote_code=True`, so pin the model revision and read its code. About 1 GB download. Shell setup needs a Windows port. French, 4K by default. Cut-out samples at 15 fps unless smooth (30). Scales and crops input. |
| remotion-dev/template-tiktok | No LICENSE file; `package.json` says `UNLICENSED` | Word-by-word captions, only if needed | Official Remotion template. Sydney approved use when needed. Check its font. |
| haidrrrry/claude-remotion-skill | MIT | Motion rules (easing, staggers, layers) | Mostly prompt text |
| Rythamo8055/kinetic-typography-kit | MIT | Text behind subject, MediaPipe roto | New, untested reference |
| luisadrianpuga/DepthCaptions | MIT | Reference for captions behind a person | `numpy<2`, per-frame shimmer |
| AgriciDaniel/claude-shorts | MIT | Caption styles | Built for long-to-short clipping |
| cloofsiu/text-behind-subject | MIT | Idea only: smooth the mask over frames | Depends on AGPL `ultralytics`, do not copy |

Excluded: MatAnyone and similar (unclear licence), OpenMontage and OpenChatCut (AGPL), unlicensed
template collections, sprited-ai/birefnet-video (paid hosting).

## How it works

1. `batch_transcribe.py` and `plan_edit.py` run as today.
2. The reviewed plan gains an `effects` list: name, intent, start word, end word, text or asset.
3. A cut-out step mattes the kept segments only, with temporal smoothing.
4. Remotion composes: graded background, behind layer, speaker, front layer, captions. It
   replaces OpenFilm and the ffmpeg overlay step for new videos. Old engines stay.
5. ffmpeg mixes voice and music and exports with the existing flags.

If a matte fails the edge check, text goes in front with a soft shadow, the plan records the
fallback, and the video still ships.

- **Remotion:** everything layered with the speaker, and captions. Used for personal and Invonics
  content. Invonics is Sydney and Finley, so it is within Remotion's free licence.
- **Lemo-Opuscar:** full-screen inserts and background plates under 6 s.
- **Google Flow:** images, frames and clips that code cannot draw well.

First effects: cut-out grade, text behind speaker, zoom-through, floating cards, phone mockup,
chart grow.

### Google Flow handoff

For each asset, Claude writes an entry in `<project>/assets-needed/<video>.md` and sends it in
chat: file name, type (image, frame or clip), 9:16, clip length, timestamp and spoken line, full
prompt, and the reference still to upload if needed. Sydney generates and saves into
`<project>/generated/`. Claude asks before using a substitute. Realistic generated shots are
noted for AI labelling when posting.

## States

One status per video in `<project>/status/<video>.json`, changed by one function:
`transcribed`, `planned`, `reviewed`, `waiting_assets` (only if needed), `built`, `approved`.
No build before `reviewed`. No build with a missing asset unless Sydney skips it. `approved` only
on Sydney's word. A rebuild returns `approved` to `built`.

## Build order

1. **Proof clip:** vendor only what it needs. 8 s of real footage with cut-out, grade, text behind,
   one floating card and slow camera drift. Before and after. Go or no-go.
2. **First real video:** grade, captions, text behind, zoom-through, floating card.
3. **Rest:** remaining effects, Lemo-Opuscar inserts, Flow handoff.

Proof compares, on the same clip: BiRefNet-portrait per frame, BiRefNet with mask smoothing,
MODNet (Apache-2.0), MediaPipe roto, and Robust Video Matting (GPL-3.0, comparison only; decide
separately if it wins). Judge hair edges, flicker, and processing seconds per video second. The
Dryxio author reports about 1 s per frame on a GPU, which would be about 45 minutes for 90 s of
video at 30 fps.

## Measuring engagement

Record effect set, hook type, length and first-3-seconds treatment per video. Compare watch time,
completion, shares and saves with Sydney's own earlier videos, using the old-style ones as the
control. Change one thing at a time. One post proves nothing.

## Filming checklist

One lamp to the side, other lights off, well away from a plain wall, clothes that differ from the
wall, fixed focus and exposure, 4K at 30 fps.

## Left to the builder

Effect timing and easing, Remotion folder layout, matte file format, and tests for status moves,
the `effects` list, the 80% visibility check and the face-brightness check.

## Amendment, 2026-12-07: the look is chosen per video

Sydney approved the proof's direction but not as a fixed default. Each edit plan names its look
(`natural`, `soft`, `studio`, `solid`, or a preset with overrides); there is no default. Presets
live in `template-short/template.json` under `fx.looks`.
