# Episode layout: drop footage in, find exports (design, 2026-12-13)

## Why

Sydney works from the episode folder and can never find exports. A finished or draft video
can sit in four places today: `final/`, `work/exports/` (Ep3), loose in `work/` (Lucklotter
v1 to v7) and the root `finished/` listing, which shows 3 videos and misses Ep3. Sydney also
drops new takes straight into the episode folder (Ep4, Ep5, Ep6 have no `raw/`), and the
factory cannot see them because it only reads `raw/`.

## Goals

- One episode folder Sydney opens, with the takes at the top and one `exports/` folder.
- The factory reads takes where Sydney already drops them.
- Not one byte of Sydney's footage is lost or changed by the move (Sydney, 2026-12-13).
- The move can be undone with one command, as `tools/move_content.py --undo` could.

## Non-goals

- Tidying the inside of `work/` (Ep3 hand-made projects, Lucklotter v1 to v6). Sydney does not
  open it; it stays as it is apart from `work/exports/` leaving.
- Moving the code at the root (option C, not picked).
- `_captures/` and `_proof/` at the root: left in place. Which episode each capture belongs to
  is Sydney's call, later.
- Renaming episodes (`Ep-4 dwarf-planet`, `Ep5-kenya ranked`): the names are Sydney's.

## Anti-goals

- Any footage file deleted, overwritten, re-encoded or copied over another.
- The factory moving files Sydney drops in, behind Sydney's back (option B, not picked).

## Approaches considered

- **A. Drop and find (picked by Sydney).** Takes loose in the episode folder, `exports/`,
  `work/`. No `raw/`, no `final/`, no root `finished/`.
- **B. Rename only.** Keep `raw/`, rename `final/` to `exports/`, sweep loose drops into
  `raw/`. Smallest change, but the factory moves Sydney's files without asking.
- **C. A plus a clean root.** Code under `factory/`. Every command changes, and Sydney does not
  live in the root.

## The layout

```
content/<Project>/<Episode>/
    <takes, screenshots, music, folders like "Part 1">    drop here, as now for Ep4 to Ep6
    exports/      every video worth watching: factory renders and hand-made drafts
    work/         everything else
        transcripts/  plans/  status/  projects/   as today
        stock/        approved stock clips (was raw/footage/), stock/candidates/ for the sheet
        footage/      stock moment records and contact sheets, as today
        .handmade     as today
```

- A take is a video file directly in the episode folder (`.mp4 .mov .mkv`, top level only).
  Subfolders are never scanned, so `exports/`, `work/` and folders like `Ep3/Part 1/` hold no
  takes as far as the factory knows.
- Stock clips go in `work/stock/`, not the top, or the factory would read them as takes. A
  moment's `file` becomes `work/stock/<name>.mp4`. Picture assets in a plan are named from
  the episode folder (`"assets": ["dashboard.png"]`).
- `build_short.py` renders to `exports/<name>.mp4`. Rejected renders stay in
  `work/<name>.rejected.mp4`. `--piece` output stays in `work/projects/<name>/piece.mp4`.
- Root `finished/` goes, and with it `refresh_finished`, `work/replaced/` and the
  `python factory.py` refresh. `factory.py` stays the only code that knows the layout.
- `new_episode.py` makes `exports/` and `work/` only.
- `batch_transcribe.py` takes every episode with takes at its top, except hand-made ones.
  Ep4, Ep5 and Ep6 become visible to it; nothing runs until Sydney runs it.

## The move (`tools/move_episodes.py`)

Per episode: every entry in `raw/` (files and folders) to the episode folder, every entry in
`final/` and `work/exports/` to `exports/`, `raw/footage/` (none today) to `work/stock/`, then
the emptied `raw/`, `final/`, `work/exports/` are removed. In `finished/`, a file is removed
only if it is a hardlink to a file now in some `exports/`; then the empty `finished/` folders go.

Today that is: Assetflow 1 file, Lucklotter 8 + 2, Making AI Personal Ep1 5, Ep3 4 folders +
19 exports, Why ME 10 + 1, and 3 links in `finished/`. Ep4, Ep5, Ep6 have nothing to move.

### Footage safety (Sydney's rule for this move)

1. Renames only, inside the same disk. No copy, no re-encode, no delete of a file. The only
   things removed are empty folders and the 3 `finished/` hardlinks whose twin is checked first.
2. Dry run by default: prints every move. `--apply` refuses to start if any target already
   exists, if two moves share a target, or if a take's name would clash with `exports` or `work`.
3. Before `--apply`: a manifest of every file under `raw/`, `final/`, `work/exports/` and
   `finished/` (path, size, SHA-256), saved next to the journal.
4. After the move: every manifest file is found at its new path with the same size and
   SHA-256 (a `finished/` link: its twin). Any miss and the script undoes the whole move by
   itself and says what failed.
5. The journal is written before each step and again after it, each time to a temporary file
   swapped in with `os.replace`, so a crash mid-write cannot lose or corrupt it (this fixes
   GitHub issue #5's problem). `--undo` handles a step left half done by checking which side
   exists. `tools/move_content.py` gets the same atomic write.
6. `--undo` puts everything back, `finished/` links included, then checks the manifest again.

Journal and manifest: `docs/superpowers/2026-12-13-episode-moves.json` and
`2026-12-13-episode-manifest.json` (file names only, no media).

## Code and docs touched

`factory.py`, `build_short.py`, `batch_transcribe.py`, `plan_edit.py`, `footage.py`,
`new_episode.py`, `fx/footage.py`, `fx/status.py`, `fx/pipeline.py` (if it reads `raw/`),
tests, `.gitignore`, `CLAUDE.md` (folder map and every path example), `rules.md`, and the Ep3
hand-made scripts (`tools/assemble.py`, `tools/make_proxies.sh`, an `ep3-paper` comment).
Lucklotter's scripts read their own `work/src/` copies and need nothing.

## Undo

`python tools/move_episodes.py --undo`, then `git revert` the merge. The undo goes first,
because a revert would remove the journal.

## Left to the builder

Function names, test layout, how the dry run prints, whether the journal helper is shared
with `move_content.py`.
