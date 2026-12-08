# Content layout: project, then episode

Date: 2026-12-08. Status: waiting for Sydney's approval.

## Intent

Sydney wants to know where to drop raw cuts, where to find finished videos, and to
keep content projects cleanly apart. Today code, shared assets and content sit side
by side in the root, and the real episodes do not follow the factory's folders.

## Goals

- One obvious drop folder and one obvious finished folder per episode.
- One place that lists every finished video.
- Existing episodes follow the same layout and their scripts still find their files.
- Every change can be reversed.

## Non-goals

- Moving or renaming the factory code (`tools/venv-matte` would need rebuilding).
- New editing features, and any change to how videos look.
- Rewriting the hand-made Ep1, Ep3 and Why ME scripts. Only their paths change.

## Approaches

1. **Project, then episode (chosen).** Each episode is self-contained. Cost: a folder
   per new video.
2. Project only. Fewer folders, but clips from different episodes pile up together.
3. By stage (`inbox/`, `finished/`, `work/`). One place per stage, but each project
   is split across three places.

## Layout

```
content/<Project>/<Episode>/raw/     everything Sydney gives: footage, screenshots, music
content/<Project>/<Episode>/final/   finished videos
content/<Project>/<Episode>/work/    transcripts, plans, status, projects, scripts, drafts
finished/<Project>/<Episode>_<file>  every video in every final/ (hardlinks, no extra space)
```

Code and shared assets stay where they are in the root.

## Using it

- New episode: `python new_episode.py Lucklotter Ep2` creates the three folders.
- Commands take `"<Project>/<Episode>"`:
  `python build_short.py "Why ME/Reel1" take1.mp4`.
- `python batch_transcribe.py` with no argument covers every episode. A project name
  covers all of its episodes.
- The factory renders into `final/`. A rejected render goes into `work/`.
- Picture paths in a plan are relative to the episode folder (`raw/dashboard.png`).
- `finished/` refreshes after each build, or by hand with `python factory.py` for
  videos made outside the factory. A refresh never removes the last copy of a file.

## Moving what exists

Nothing is deleted. A script moves the files, with a dry run first, an undo, and a
log of every move.

| Now | Becomes | `raw/` | `final/` | `work/` |
|---|---|---|---|---|
| `lucklotter` | `Lucklotter/Ep1` | source clips, edit plan | v7 and v7 no captions (hardlinks) | all of `edit/Ep1`, the v2 to v7 copies in `raw/Ep1` |
| `Making ai personal` Ep1 | `Making AI Personal/Ep1` | the clips and voiceover | empty | `run_mashup.py` |
| `Making ai personal` Ep3 | `Making AI Personal/Ep3` | `Part 1`, `part 2`, `part 3` | empty (all three are drafts) | everything else |
| `Why ME` | `Why ME/Reel1` | cuts, screen recording, screenshots | `WhyMe_Reel_v1.mp4` | `build/`, `ai-salon/` |
| `Assetflow` | `Assetflow/Ep1` | `assetflow1.wav` | empty | empty |

Empty work folders left from the old layout (`raw/`, `transcripts/` and so on) are
removed once they hold nothing.

## Code that changes

- `factory.py`: finds episodes under `content/`, drops the `SHARED` exclusion list,
  refreshes `finished/`.
- `build_short.py`, `plan_edit.py`, `batch_transcribe.py`, `fx/status.py`,
  `fx/pipeline.py`: new folder names.
- New `new_episode.py`.
- Episode scripts: path lines only.
- Tests, `CLAUDE.md` (folder map and commands) and `rules.md` where they name folders.

## Constraints

- All moves stay on one drive, so they are renames and do not copy data.
- Git covers code and text only. The move log is what reverses the media moves.
- Work happens on branch `agent/content-layout`. Sydney merges and pushes.

## Done means

- File count and total bytes of the content folders match before and after the move.
- Tests pass.
- A short test clip goes from `raw/` through a real build to `final/` and appears in
  `finished/`.
- Lucklotter still renders QC stills, and Ep3 `assemble.py <part> --plan` gives the
  same plan before and after for all three parts.
- Every file path in the Why ME build script exists.

## Open for Sydney

The `*.bak-fx` copies and `_proof/` (348 MB) are leftovers. They stay unless Sydney
says to delete them.
