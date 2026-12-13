# Episode layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Takes loose in the episode folder, one `exports/` per episode, no `raw/`, `final/` or root `finished/`, moved with a verified, undoable script.

**Architecture:** `factory.py` keeps owning the layout. A new `tools/move_episodes.py` plans the moves from the folders on disk, fingerprints every file first, renames, verifies, and undoes by itself on any mismatch. Its journal is written before and after each step through a temp file and `os.replace`.

**Tech Stack:** Python 3.12 standard library, pytest (`tools/venv-matte/Scripts/python -m pytest tests -q`).

**Spec:** `docs/superpowers/specs/2026-12-13-episode-layout-design.md`

## Global Constraints

- Renames only on the same disk. No file copied, re-encoded, overwritten or deleted, except empty folders and `finished/` hardlinks whose twin in an `exports/` is the same file (`samefile`).
- A take is a file with suffix in `VIDEO_EXTS` (`.mp4 .mov .mkv`) directly in the episode folder.
- Stock clips: `work/stock/`, candidates `work/stock/candidates/`.
- Journal `docs/superpowers/2026-12-13-episode-moves.json`, manifest `docs/superpowers/2026-12-13-episode-manifest.json`.
- Commits carry no AI attribution.

## Review Focus

- A take dropped at the top with the same name as an entry coming from `raw/` (Ep4 style mixed with old raw/): the move refuses, nothing moves. Test in Task 1.
- A file locked by another program (open in a player) mid-move: rename raises, the journal shows the step planned, `--undo` restores the steps done. Test in Task 1.
- A crash while writing the journal: the old journal file is still whole (write goes through `os.replace`). Test in Task 1.
- An episode with `raw/` but nothing else, or with no `raw/` at all (Ep4): no error, nothing planned for it. Test in Task 1.
- `--apply` run twice: refused while a journal exists. Test in Task 1.

---

### Task 1: Move script with manifest, atomic journal, auto-undo

**Files:**
- Create: `tools/move_episodes.py`, `tests/test_move_episodes.py`
- Modify: `tools/move_content.py` (atomic journal write, journal before act), `tests/test_move.py` if it needs the new behaviour

**Interfaces:**
- Produces: `plan(root: Path) -> tuple[list[tuple[Path, Path]], list[Path], list[str]]` (moves, finished links to drop, problems); `fingerprint(paths) -> dict[str, list]` (rel path -> [size, sha256]); `apply(root, journal, manifest) -> None`; `verify(root, manifest, moves, links) -> list[str]`; `undo(root, journal) -> None`; CLI: no flag = dry run (exit 1 on problems), `--apply`, `--undo`.

- [ ] Tests (tmp tree with `content/P/E/{raw/a.mp4, raw/Part 1/b.mp4, final/v.mp4, work/exports/d.mp4}`, `content/P/E2/loose.mp4`, `finished/P/E_v.mp4` hardlinked to `final/v.mp4`):
  - `test_plan_moves_raw_up_and_exports_together`: targets are `E/a.mp4`, `E/Part 1`, `E/exports/v.mp4`, `E/exports/d.mp4`; E2 has none.
  - `test_apply_keeps_every_byte`: after apply, same bytes at the new paths, `raw/`, `final/`, `work/exports/`, `finished/` gone, `exports/v.mp4` exists.
  - `test_name_clash_moves_nothing`: `E/a.mp4` already at top -> SystemExit, tree unchanged, no journal.
  - `test_finished_copy_that_is_not_a_link_is_kept`: a plain file in `finished/` is not removed and is reported.
  - `test_undo_restores_everything`: apply then undo -> original tree, `finished` link `samefile` again, journal renamed `.undone.json`.
  - `test_mismatch_undoes_by_itself`: monkeypatch `verify` to return a problem -> SystemExit, tree is the original.
  - `test_locked_file_stops_and_undo_recovers`: monkeypatch `os.rename` to raise on the 2nd call -> journal last step state `planned`; `undo` restores.
  - `test_journal_write_is_atomic`: monkeypatch `os.replace` to raise during a journal write -> the journal on disk still parses.
  - `test_second_apply_is_refused`.
- [ ] Run: fail. Implement. Journal steps `{"op": "mkdir|move|unlink|rmdir", "src"?, "dst", "state": "planned|done"}`; `unlink` stores `src` = its twin so undo calls `os.link(twin, dst)`.
- [ ] `move_content.py`: `note()` writes through temp + `os.replace`; journal the step before the op.
- [ ] Run `pytest tests/test_move_episodes.py tests/test_move.py -q`: pass. Commit.

### Task 2: Factory code reads the new layout

**Files:** `factory.py`, `build_short.py`, `batch_transcribe.py`, `plan_edit.py`, `footage.py`, `new_episode.py`, `fx/status.py`; tests `test_factory.py`, `test_handmade.py`, `test_footage.py`, any test that builds `raw/` or `final/`.

**Interfaces:**
- Produces: `ensure_layout(episode) -> dict` with keys `episode, exports, work, transcripts, plans, status, projects`; `raw_videos(episode)` = top-level takes; `EXPORTS_DIR = "exports"`; `refresh_finished`, `FINISHED`, `list_finished` removed.

- [ ] Tests: `test_layout` (keys above, no `raw`/`final` made), `test_takes_are_top_level_videos_only` (`a.mp4`, `b.MOV` yes; `exports/x.mp4`, `Part 1/y.mp4`, `n.png` no), `test_new_episode_makes_the_drop_folders` (`exports`, `work`), handmade tests with takes at the top, `test_footage` build lands in `exports/` and keeps clips in `work/stock/`, status `built` from `exports/<stem>.mp4`. Remove the `refresh_finished` tests.
- [ ] Implement; `batch_transcribe.chosen` = episodes with a take at the top and no `.handmade`; `transcript_path(video) = video.parent / "work" / "transcripts"`.
- [ ] Run full non-render tests: pass. Commit.

### Task 3: Hand-made Ep3 scripts

- [ ] `assemble.py`: `DEVICE_CARE` from `EP3.parent / "Part 1" / ...`, output `EP3.parent / "exports"`. `make_proxies.sh`: `"../Part 1"` etc. `ep3-paper/tools/build.sh` comment: `../../pexels/sources.txt`.
- [ ] Check with `python -c "import ast; ast.parse(open(...).read())"` and `bash -n`. Commit.

### Task 4: Real move

- [ ] Dry run: `python tools/move_episodes.py`, read every line, 0 problems.
- [ ] `--apply`; it verifies by itself. Then spot check: Ep3 `Part 1` count and sizes match the manifest, Lucklotter `exports/` holds v7 + nocaptions, Ep4 to Ep6 untouched.
- [ ] Commit the journal, manifest and moved text files (`git add -A content docs`).

### Task 5: Docs and PR

- [ ] `CLAUDE.md` folder map, batch steps, footage commands and examples; `rules.md` paths; factory.py docstring; `.gitignore` unchanged unless a pattern names `final`/`raw`.
- [ ] Full test run. Push `agent/content-restructure`, draft PR "Episode layout: takes at the top, one exports folder", body says `Closes #5`.
