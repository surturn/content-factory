# Shared timeline in OpenFilm

Date: 2026-12-08. Status: approved by Sydney.

## Intent

Sydney wants OpenFilm to be the editor both of us work in, "a CapCut for us both": the
factory drafts the timeline, Claude and Sydney change it, and the finished video is
exported from it.

## What is true today

- The timeline files the factory writes open and draw correctly in OpenFilm 0.5.4.
- `--engine openfilm` fails: the render command changed (GitHub issue #1).
- Rebuilding a video deletes and rewrites its timeline, so hand edits are lost.
- Each shot and its voice are separate, unlinked clips, and captions are timed to the
  film. Moving or trimming a shot in Studio would leave voice and captions behind.

## Goals

- One command drafts a timeline and opens it in Studio.
- An edit by either of us is never overwritten by the factory.
- Moving, trimming or deleting a shot keeps its voice and captions with it.
- Export gives 1080x1920, 30 fps, the mandatory export flags and -14 LUFS in `final/`,
  listed in `finished/`.

## Non-goals

- The `remotion` effects (approach B, possibly later).
- Making `openfilm` the default engine. `ffmpeg` stays the default.
- Music ducking that follows later edits. The ducking is set when the timeline is
  drafted. After moving speech, Claude adjusts it.

## Approaches

- **A (chosen).** The timeline holds cuts, captions, b-roll and music. Smallest, and it
  proves the shared workflow.
- B. `remotion` effects also land as clips that can be moved and trimmed but not
  retyped. More work, and effects that need the speaker cut-out are harder.

## Commands

```
python build_short.py "P/E" take1.mp4 --studio    draft if there is none, then open Studio
python build_short.py "P/E" take1.mp4 --export    render the timeline as it is now
python build_short.py "P/E" take1.mp4 --redraft   start again; the old timeline is saved
```

`--engine openfilm` stays and means: draft if there is none, then export.

## States

A video's timeline is in one of three states, worked out by one function from a
fingerprint saved when the factory drafts it.

| State | Meaning | Factory may rebuild |
|---|---|---|
| none | no timeline | yes |
| draft | as the factory wrote it, or only retimed captions | yes |
| edited | clips changed, caption words changed, or caption style or position changed | no, with any engine |

Moves: none to draft (build), draft to edited (any change), edited to draft (only
`--redraft`, which first copies the old timeline and captions to `work/replaced/`).
Export does not change the state. A timeline with no fingerprint counts as edited.
Each move has a test.

## First step: a trial

Before building, confirm in Studio that a linked shot and voice move and trim together,
and that captions stored beside the voice file follow them. If either fails, work stops
and the design comes back to Sydney.

## Trial results (Studio, OpenFilm 0.5.4)

- Linked shot and voice trim and move together, and captions follow.
- Studio rebuilds captions from a transcript beside the voice file, and keeps our style
  and safe-zone position when the caption file carries its word fingerprint.
- Studio also rebuilds them the first time a draft is opened. So "edited" cannot mean
  "any byte changed". It uses Studio's own rule: captions are still the factory's while
  their words match the fingerprint. A change to caption timing alone is therefore not
  detected, and Studio would replace it at the next cut anyway.
- The rebuild drops the yellow emphasis words. Export adds them back from the edit plan,
  so the video has them although the Studio preview does not.

## Version

OpenFilm is pinned to 0.5.4 in code and docs, and moved up on purpose. `@latest` is what
broke the render. This replaces the "always run as `openfilm@latest`" line in CLAUDE.md.

## Done means

- Tests for the state moves and the export pass.
- On a real clip, driven in the Studio page: move and trim a shot, and voice and
  captions follow.
- A rebuild of that edited video is refused, and `--redraft` saves the old one.
- The export meets the specs above.
