# Shared Timeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The factory drafts an OpenFilm timeline that Sydney and Claude both edit, and exports the final video from it without ever overwriting those edits.

**Architecture:** A new `timeline.py` holds everything about the shared timeline: the pinned OpenFilm version, the speech and caption files, the none/draft/edited state, export and opening Studio. `build_short.py` calls it.

**Tech Stack:** Python 3.12, OpenFilm 0.5.4 through `npx`, ffmpeg with NVENC, pytest.

**Spec:** `docs/superpowers/specs/2026-12-08-shared-timeline-design.md`

## Global Constraints

- OpenFilm is `openfilm@0.5.4` in code and docs.
- Export: 1080x1920, 30 fps, the export flags in `template.json`, -14 LUFS, true peak -1.5, at most `spec.max_seconds` (120), written with `render_into` and listed in `finished/`.
- A timeline in state edited is never rebuilt without `--redraft`.
- `ffmpeg` stays the default engine. No `remotion` effects in the timeline.

## Review Focus

- A video longer than 120 s after hand edits: export refuses with the length.
- Export before any draft: a message naming `--studio`, not a traceback.
- Studio open while the factory exports: the person's files end as they were.
- A caption word containing `&` or `<`: the fingerprint still matches Studio's.
- An export that changes `film.html` itself: the state must not turn to edited.

### Task 1: Speech and caption files

**Files:** Create `timeline.py`, `tests/test_timeline.py`. Modify `build_short.py` (`write_vtt`, `write_film`, `build_one`).

**Interfaces, produces:**
- `timeline.OPENFILM = "openfilm@0.5.4"`, `timeline.CAPTIONS = "captions/captions.vtt"`
- `timeline.speech_print(lines: list[str]) -> str` (FNV-1a over UTF-16 units of each line plus newline)
- `build_short.write_vtt(cues, path, speech: bool = False)`: with `speech`, adds the Studio speech note with the print, and escapes `&` and `<`
- `build_short.transcript_cues(words, duration) -> list[Cue]`: `plan_captions` over the whole source, so Studio groups lines as the factory does

- [ ] Tests: `speech_print` of the trial's lines gives Studio's value; captions file carries note, STYLE, safe-zone settings; film.html points at `captions/captions.vtt` and links `s1` with `v1`; transcript cues are in source time.
- [ ] RED, implement, GREEN, commit.

### Task 2: Timeline state

**Interfaces, produces:**
- `class Timeline(Enum): NONE, DRAFT, EDITED`
- `state(proj) -> Timeline`
- `start_draft(proj, replaced: Path, redraft: bool) -> None`: raises `TimelineEdited` for EDITED without `redraft`; with it, copies `film.html` and `captions/` to `replaced/<name>-timeline-<stamp>/`; removes the old mark
- `finish_draft(proj) -> None`: writes `.factory-draft`

- [ ] Tests, one per move: none to draft; draft to edited by clips, words, style; retimed captions stay draft; no mark means edited; edited refuses; redraft saves a copy and ends draft.
- [ ] RED, implement, GREEN, commit.

### Task 3: Export and commands

**Interfaces, produces:**
- `timeline.add_emphasis(captions: str, film: str, starts: list[float]) -> str`: wraps in `<c.em>` each caption word whose source time (through the voice clips) is within 0.05 s of an emphasised start
- `timeline.export(proj, out_candidate, cfg, run) -> None`: emphasis on, `film render` without `--loudness`, captions restored, two-pass loudnorm, export flags, length check
- `timeline.open_studio(proj) -> None`: `open`, then the system browser unless Studio says it is already open
- `build_short.py`: `--studio`, `--export`, `--redraft`; `--engine openfilm` drafts if none, then exports; `edit.json` gains `emphasis_starts`

- [ ] Tests: emphasis mapping across a moved clip; command routing (export without draft, edited skip, redraft).
- [ ] RED, implement, GREEN, commit.

### Task 4: Real run and docs

- [ ] On a real clip: `--studio`, move and trim in the browser, confirm rebuild is refused, `--export`, check size, fps, LUFS, peak, emphasis frame, state still edited, then `--redraft`.
- [ ] Update `CLAUDE.md` (commands, pinned version, session state), `rules.md`, `template-short/README.md`. Close #1 from the PR.
- [ ] Full tests, push, draft PR.
