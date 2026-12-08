# Content Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put all content under `content/<Project>/<Episode>/{raw,final,work}` with one `finished/` folder that lists every finished video.

**Architecture:** `factory.py` is the only place that knows the folder layout; every script asks it. A journalled move script migrates the existing material and can reverse itself. Code and shared assets do not move.

**Tech Stack:** Python 3.12 (standard library only for the new code), pytest, ffmpeg, git.

**Spec:** `docs/superpowers/specs/2026-12-08-content-layout-design.md`

## Global Constraints

- Layout: `content/<Project>/<Episode>/raw|final|work`, and `finished/<Project>/<Episode>_<file>`.
- Factory work folders are `work/transcripts`, `work/plans`, `work/status`, `work/projects`.
- Code and shared assets stay in the root. `tools/venv-matte` is never moved.
- Nothing is deleted. Only empty folders are removed. `*.bak-fx` and `_proof/` stay.
- A refresh of `finished/` never removes the last copy of a file.
- Branch `agent/content-layout`. Never push `main`. No AI attribution in commit messages.
- Tests: `tools/venv-matte/Scripts/python -m pytest tests -q` (baseline: 93 passed).
- Run every command from `C:\Users\semutryr\Desktop\Content`. Never leave a shell inside a folder that will move.
- Video specs, export flags and editing rules do not change.

## Review Focus

1. An episode typed in another case or with a trailing slash (`why me/reel1/`) resolves to the real folder (Task 1).
2. A project name given where an episode is needed fails and lists the episodes (Task 1).
3. A video rebuilt by replacing the file shows the new render in `finished/`, and the old one is kept (Task 2).
4. A final video deleted by hand leaves its `finished/` copy in place with a warning (Task 2).
5. A move that fails halfway (a file open in another program) can be undone completely (Task 3).

---

### Task 1: The factory uses the new layout

**Files:**
- Modify: `factory.py` (all of it), `batch_transcribe.py`, `plan_edit.py`, `build_short.py`, `fx/status.py`, `fx/qc.py`, `fx/pipeline.py` (docstring), `fx/effects.py:78`, `fx/looks.py:39`
- Test: `tests/test_factory.py` (new), `tests/test_status.py`, `tests/test_qc.py`

**Interfaces (produces):**
- `factory.ROOT`, `factory.CONTENT = ROOT / "content"`, `factory.FINISHED = ROOT / "finished"`
- `episodes(content: Path = CONTENT) -> list[Path]`: every `content/<P>/<E>` folder, sorted; names starting `.` or `_` are skipped at both levels
- `episode_name(episode: Path) -> str`: `"<Project>/<Episode>"`
- `resolve_episodes(arg: str, content: Path = CONTENT) -> list[Path]`: a project name gives all its episodes, `Project/Episode` gives one; case-insensitive; `\` and a trailing slash are accepted; an existing path to an episode folder is accepted; otherwise `sys.exit` listing the known episodes
- `resolve_episode(arg: str, content: Path = CONTENT) -> Path`: as above, but a bare project name is a `sys.exit` that lists its episodes
- `ensure_layout(episode: Path) -> dict[str, Path]`: creates and returns keys `raw`, `final`, `work`, `transcripts`, `plans`, `status`, `projects`
- `raw_videos(episode: Path) -> list[Path]`: unchanged behaviour
- `fx.qc.publish(candidate: Path, out: Path, dark: list, rejected: Path) -> Path`

- [ ] **Step 1: Write `tests/test_factory.py`**

```python
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factory import ensure_layout, episode_name, episodes, resolve_episode, resolve_episodes


@pytest.fixture
def content(tmp_path):
    for p in ("Why ME/Reel1", "Lucklotter/Ep1", "Lucklotter/Ep2", "_old/Ep1", "Lucklotter/_scrap"):
        (tmp_path / p).mkdir(parents=True)
    return tmp_path


def test_episodes_skip_hidden_folders(content):
    assert [episode_name(e) for e in episodes(content)] == ["Lucklotter/Ep1", "Lucklotter/Ep2", "Why ME/Reel1"]


@pytest.mark.parametrize("arg", ["Why ME/Reel1", "why me/reel1", "Why ME\\Reel1\\", "WHY ME/Reel1/"])
def test_an_episode_resolves_however_it_is_typed(content, arg):
    assert resolve_episode(arg, content) == (content / "Why ME" / "Reel1").resolve()


def test_a_full_path_to_an_episode_resolves(content):
    assert resolve_episode(str(content / "Why ME" / "Reel1"), content).name == "Reel1"


def test_a_project_gives_all_its_episodes(content):
    assert [e.name for e in resolve_episodes("lucklotter", content)] == ["Ep1", "Ep2"]


def test_a_project_is_not_one_episode(content):
    with pytest.raises(SystemExit) as err:
        resolve_episode("Lucklotter", content)
    assert "Lucklotter/Ep1" in str(err.value) and "Lucklotter/Ep2" in str(err.value)


@pytest.mark.parametrize("arg", ["Nope", "Lucklotter/Ep9", "_old/Ep1", ".", ".."])
def test_unknown_names_are_refused(content, arg):
    with pytest.raises(SystemExit):
        resolve_episodes(arg, content)


def test_layout(content):
    ep = content / "Why ME" / "Reel1"
    dirs = ensure_layout(ep)
    assert dirs["raw"] == ep / "raw" and dirs["final"] == ep / "final"
    for key in ("transcripts", "plans", "status", "projects"):
        assert dirs[key] == ep / "work" / key and dirs[key].is_dir()
```

- [ ] **Step 2: Update the two existing tests to the new paths**

`tests/test_status.py`: the fixture makes `work/transcripts`, `work/plans`, `final` (with `parents=True`); `put` and the assertions use `work/status`, `work/plans`, `final/t.mp4`.

`tests/test_qc.py`: replace the rejected test body with:

```python
def test_a_rejected_render_leaves_the_earlier_video_alone(tmp_path):
    out, new = tmp_path / "final" / "clip.mp4", tmp_path / "render.mp4"
    bad = tmp_path / "work" / "clip.rejected.mp4"
    out.parent.mkdir()
    out.write_bytes(b"good")
    new.write_bytes(b"dark")
    assert publish(new, out, dark=[(1.0, 40.0)], rejected=bad) == bad
    assert out.read_bytes() == b"good" and bad.read_bytes() == b"dark"
    assert list(out.parent.iterdir()) == [out]
```

and pass `rejected=tmp_path / "bad.mp4"` in `test_a_passing_render_replaces_the_video`.

- [ ] **Step 3: Run the tests, expect failures** in `test_factory.py` (ImportError), `test_status.py` and `test_qc.py`.

- [ ] **Step 4: Rewrite `factory.py`** to the interfaces above. Drop `SHARED`, `content_projects` and `resolve_project`. Update the docstring to the new layout.

- [ ] **Step 5: Switch the callers**
  - `batch_transcribe.py`: `transcript_path` returns `video.parent.parent / "work" / "transcripts" / f"{video.stem}.json"`; arguments go through `resolve_episodes` (flattened, then `ensure_layout`); no argument means every episode in `episodes()` that has `raw/`; `mkdir(parents=True, exist_ok=True)` before writing; messages use `episode_name`.
  - `plan_edit.py`, `build_short.py`: `resolve_episode`; `dirs["final"]` replaces `dirs["output"]`; every printed command and message uses `episode_name(content)` instead of `content.name`; help text says `"Project/Episode"`; `edit.json` records `work/plans/<stem>.json`.
  - `build_short.py` remotion branch: `publish(candidate, out, dark, dirs["work"] / f"{name}.rejected.mp4")`.
  - `fx/status.py`: `work/status`, `work/plans`, `final/<stem>.mp4`.
  - `fx/qc.py`: new `publish` signature.
  - `fx/effects.py`, `fx/looks.py`, `fx/pipeline.py`, module docstrings: say "episode folder" and the new paths.

- [ ] **Step 6: Run all tests.** Expected: all pass.

- [ ] **Step 7: Check nothing still uses the old names**

Run: `git grep -nE 'resolve_project|content_projects|dirs\["output"\]|SHARED' -- '*.py'`
Expected: no output.

- [ ] **Step 8: Commit** `factory: use content/<project>/<episode> layout`

---

### Task 2: `finished/` and `new_episode.py`

**Files:**
- Modify: `factory.py`, `build_short.py` (`main`)
- Create: `new_episode.py`
- Test: `tests/test_factory.py`

**Interfaces:**
- Consumes: `CONTENT`, `FINISHED`, `VIDEO_EXTS`, `episodes`, `ensure_layout`
- Produces: `refresh_finished(content: Path = CONTENT, finished: Path = FINISHED) -> list[str]` (warnings); `new_episode(project: str, episode: str, content: Path = CONTENT) -> Path` in `new_episode.py`

- [ ] **Step 1: Add the failing tests**

```python
from factory import refresh_finished
from new_episode import new_episode


def final(tmp_path, data=b"one"):
    f = tmp_path / "content" / "Why ME" / "Reel1" / "final" / "a.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)
    return f


def run(tmp_path):
    return refresh_finished(tmp_path / "content", tmp_path / "finished")


def linked(tmp_path):
    return tmp_path / "finished" / "Why ME" / "Reel1_a.mp4"


def test_a_final_video_is_listed_without_a_copy(tmp_path):
    src = final(tmp_path)
    assert run(tmp_path) == [] and run(tmp_path) == []
    assert linked(tmp_path).samefile(src)


def test_a_replaced_render_updates_the_list_and_keeps_the_old_one(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    new = tmp_path / "new.mp4"
    new.write_bytes(b"two")
    new.replace(src)
    run(tmp_path)
    assert linked(tmp_path).read_bytes() == b"two"
    old = list((src.parent.parent / "work" / "replaced").iterdir())
    assert [o.read_bytes() for o in old] == [b"one"]


def test_the_last_copy_is_never_removed(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    src.unlink()
    warnings = run(tmp_path)
    assert linked(tmp_path).read_bytes() == b"one" and "Reel1_a.mp4" in warnings[0]


def test_a_listing_with_another_copy_is_removed(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    work = src.parent.parent / "work"
    work.mkdir(exist_ok=True)
    src.rename(work / "a.mp4")
    assert run(tmp_path) == [] and not linked(tmp_path).exists()


def test_new_episode_makes_the_drop_folders(tmp_path):
    (tmp_path / "Lucklotter").mkdir()
    ep = new_episode("lucklotter", "Ep2", tmp_path)
    assert ep.parent.name == "Lucklotter"
    assert all((ep / d).is_dir() for d in ("raw", "final", "work"))


@pytest.mark.parametrize("episode", ["Ep2", "a/b", "_x", ".x", "bad?", "dot.", ""])
def test_new_episode_refuses_bad_or_taken_names(tmp_path, episode):
    (tmp_path / "P" / "Ep2").mkdir(parents=True)
    with pytest.raises(SystemExit):
        new_episode("P", episode, tmp_path)
```

- [ ] **Step 2: Run them, expect ImportError.**

- [ ] **Step 3: Implement `refresh_finished`.** For every video in every `final/`, hardlink it as `finished/<Project>/<Episode>_<name>`. When that name holds a different file: if it has other links, replace it; if it is the only link, first move it to the episode's `work/replaced/<stem>_<mtime>.<ext>`. A video in `finished/` with no source is removed only when `st_nlink > 1`, otherwise kept and reported. Add `if __name__ == "__main__":` that runs it and prints the warnings and the number of videos listed.

- [ ] **Step 4: Implement `new_episode.py`.** `python new_episode.py <Project> <Episode>`. Reuse the casing of an existing project. Refuse an existing episode, empty names, names starting `.` or `_`, ending in a dot or space, or containing `<>:"/\|?*`. Print the `raw/` path to drop files into.

- [ ] **Step 5: Call `refresh_finished()` in `build_short.main`** after a single build and after `--all` (also when some videos failed), print any warnings. Skip it for `--engine none`.

- [ ] **Step 6: Run all tests.** Expected: all pass.

- [ ] **Step 7: Commit** `factory: finished/ listing and new_episode.py`

---

### Task 3: The move script

**Files:**
- Create: `tools/move_content.py`
- Test: `tests/test_move.py`

**Interfaces:**
- `expand(root: Path, rules: list[tuple[str, str]]) -> tuple[list[tuple[Path, Path]], list[str]]` returns moves and problems. A source may be a glob; the first rule that matches a path claims it. A destination ending `/` means "into this folder", otherwise "rename to". Problems: a source that matches nothing, a destination that exists, two moves to one destination.
- `apply(root: Path, rules, links: list[tuple[str, str]], episode_dirs: list[str], old_roots: list[str], journal: Path) -> None`: refuses if the journal exists or `expand` reports problems (nothing is touched). Moves with `os.rename` in rule order, creates `raw`, `final`, `work` in each of `episode_dirs`, makes the hardlinks, then removes empty folders under `old_roots`, bottom up. Appends `{"op": "mkdir"|"move"|"link"|"rmdir", ...}` to the journal after each single operation, with paths relative to `root`.
- `undo(root: Path, journal: Path) -> None`: replays the journal backwards, leaves any folder that is no longer empty, then renames the journal to `<name>.undone.json`.
- Command line: no flag prints the moves and problems (dry run), `--apply`, `--undo`. Journal: `docs/superpowers/2026-12-08-moves.json`.

- [ ] **Step 1: Write `tests/test_move.py`**

```python
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import move_content as mc

RULES = [("old/edit", "content/P/E/work"), ("old/raw/Cut_*", "content/P/E/work/copies/"),
         ("old/raw/*", "content/P/E/raw/")]
LINKS = [("content/P/E/work/v7.mp4", "content/P/E/final/v7.mp4")]


@pytest.fixture
def root(tmp_path):
    for f, data in {"old/edit/v7.mp4": b"v7", "old/raw/clip.mp4": b"c", "old/raw/Cut_v7.mp4": b"v7"}.items():
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes(data)
    (tmp_path / "old" / "plans").mkdir()
    return tmp_path


def tree(root):
    return sorted((p.relative_to(root).as_posix(), p.read_bytes() if p.is_file() else None)
                  for p in root.rglob("*") if "journal" not in p.name)


def go(root):
    mc.apply(root, RULES, LINKS, ["content/P/E"], ["old"], root / "journal.json")


def test_apply_moves_everything(root):
    go(root)
    ep = root / "content" / "P" / "E"
    assert (ep / "raw" / "clip.mp4").is_file() and (ep / "work" / "copies" / "Cut_v7.mp4").is_file()
    assert (ep / "final" / "v7.mp4").samefile(ep / "work" / "v7.mp4")
    assert not (root / "old").exists()


def test_undo_restores_the_tree(root):
    before = tree(root)
    go(root)
    mc.undo(root, root / "journal.json")
    assert tree(root) == before


@pytest.mark.parametrize("spoil", [
    lambda r: (r / "old" / "edit" / "v7.mp4").unlink() or (r / "old" / "edit").rmdir(),
    lambda r: (r / "content" / "P" / "E" / "work").mkdir(parents=True),
])
def test_nothing_moves_when_something_is_wrong(root, spoil):
    spoil(root)
    before = tree(root)
    with pytest.raises(SystemExit):
        go(root)
    assert tree(root) == before


def test_a_second_apply_is_refused(root):
    go(root)
    with pytest.raises(SystemExit):
        go(root)


def test_a_failure_halfway_can_be_undone(root, monkeypatch):
    before, real, calls = tree(root), os.rename, []

    def flaky(a, b):
        calls.append(a)
        if len(calls) == 2:
            raise PermissionError("file is open")
        real(a, b)

    monkeypatch.setattr(mc.os, "rename", flaky)
    with pytest.raises(PermissionError):
        go(root)
    monkeypatch.setattr(mc.os, "rename", real)
    mc.undo(root, root / "journal.json")
    assert tree(root) == before
```

- [ ] **Step 2: Run them, expect ImportError.**

- [ ] **Step 3: Implement `tools/move_content.py`** with these constants:

```python
LL, MAP, WHY = "content/Lucklotter/Ep1", "content/Making AI Personal", "content/Why ME/Reel1"
M = "Making ai personal/raw"
RULES = [
    ("lucklotter/edit/Ep1", f"{LL}/work"),
    ("lucklotter/raw/Ep1/Lucklotter_Ep1_RoughCut_*", f"{LL}/work/raw-copies/"),
    ("lucklotter/raw/Ep1/*", f"{LL}/raw/"),
    (f"{M}/Ep1/run_mashup.py", f"{MAP}/Ep1/work/"),
    (f"{M}/Ep1/*.mp4", f"{MAP}/Ep1/raw/"),
    (f"{M}/Ep3/Part 1", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3/part 2", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3/part 3", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3", f"{MAP}/Ep3/work"),
    ("Why ME/WhyMe_Reel_v1.mp4", f"{WHY}/final/"),
    ("Why ME/*.mp4", f"{WHY}/raw/"),
    ("Why ME/*.png", f"{WHY}/raw/"),
    ("Why ME/build", f"{WHY}/work/"),
    ("Why ME/ai-salon", f"{WHY}/work/"),
    ("Assetflow/assetflow1.wav", "content/Assetflow/Ep1/raw/"),
]
LINKS = [(f"{LL}/work/Lucklotter_Ep1_RoughCut_v7{s}.mp4", f"{LL}/final/Lucklotter_Ep1_RoughCut_v7{s}.mp4")
         for s in ("", "_nocaptions")]
EPISODES = [LL, f"{MAP}/Ep1", f"{MAP}/Ep3", WHY, "content/Assetflow/Ep1"]
OLD_ROOTS = ["lucklotter", "Making ai personal", "Why ME", "Assetflow"]
```

- [ ] **Step 4: Run all tests.** Expected: all pass.

- [ ] **Step 5: Commit** `tools: reversible content move script`

---

### Task 4: Move the content and fix the episode scripts

**Files:**
- Modify (at their new paths): `content/Making AI Personal/Ep3/work/tools/make_proxies.sh`, `.../tools/assemble.py:51`, `content/Making AI Personal/Ep1/work/run_mashup.py`, `content/Why ME/Reel1/work/build/build.py`
- Create: `docs/superpowers/2026-12-08-moves.json` (written by the script)

- [ ] **Step 1: Record the baseline in the scratchpad, before anything moves**
  - File count and total bytes under the four old roots.
  - From `lucklotter/edit/Ep1`: `python tools/build.py --frames 1.0,20.0,45.0`, copy the three stills out.
  - From `Making ai personal/raw/Ep3`: `python tools/assemble.py <N> --plan` for N = 1, 2, 3, keep the output and `cuts/part<N>_beats.json`.
  - Return to the project root.

- [ ] **Step 2: Dry run** `python tools/move_content.py`. Expected: a list of moves and no problems. Read the list against the spec's table.

- [ ] **Step 3: Apply** `python tools/move_content.py --apply`, then compare count and bytes under `content/` with the baseline. Expected: identical, except two extra names (the v7 hardlinks) with their sizes. The old roots are gone.

- [ ] **Step 4: Fix the paths**
  - `make_proxies.sh`: loop over `"../raw/Part 1"/*.mp4 "../raw/part 2"/*.mp4 "../raw/part 3"/*.mp4`, and take the part slug from `basename "$(dirname "$f")"` so proxy names stay the same.
  - `assemble.py`: `DEVICE_CARE = EP3.parent / "raw" / "Part 1" / ...`
  - `run_mashup.py`: input folder and voiceover from `<script>/../raw`, output to `<script>/../final`.
  - `build.py` (Why ME): add `RAW = ROOT.parent / "raw"`; footage and screenshots come from `RAW`, `build/...` stays under `ROOT`, the final file goes to `ROOT.parent / "final" / "WhyMe_Reel_v1.mp4"`.

- [ ] **Step 5: Verify**
  - Lucklotter stills from `content/Lucklotter/Ep1/work` are byte-identical to the baseline.
  - Ep3 `--plan` output and beats files equal the baseline.
  - `sh -n` passes on `make_proxies.sh`, and every name it would build already exists in `proxies/`.
  - Both edited Python scripts compile, and every media path in the Why ME `build.py` and `run_mashup.py` exists.
  - Return to the project root.

- [ ] **Step 6: List the finished videos** `python factory.py`. Expected: 3 videos (two Lucklotter, one Why ME), no warnings.

- [ ] **Step 7: Commit** `content: move episodes to the new layout` (`git add -A`, check `git show --stat HEAD` lists renames and no media).

---

### Task 5: Real run and docs

**Files:**
- Modify: `CLAUDE.md`, `rules.md` (lines that name folders), `template-short/README.md`

- [ ] **Step 1: End to end with a real clip.** `python new_episode.py "Zz check" E2E`, copy `content/Making AI Personal/Ep3/raw/part 2/series_intro.mp4` to its `raw/`, then:
  - `python batch_transcribe.py "Zz check"`
  - `python plan_edit.py "Zz check/E2E" series_intro.mp4`
  - `python build_short.py "Zz check/E2E" series_intro.mp4 --no-plan` (ffmpeg engine)
  - set `"reviewed": true` in the throwaway plan, then `python build_short.py "Zz check/E2E" series_intro.mp4 --engine remotion --look natural --name fx`
  - Expected: both videos 1080x1920 in `final/` and listed in `finished/Zz check/`, and a status file in `work/status/`. A face-brightness rejection must land in `work/`, not `final/`.
  - Look at one frame of each render.

- [ ] **Step 2: Clear the check episode without deleting.** Move `content/Zz check` to the scratchpad, run `python factory.py`, remove the then-empty `finished/Zz check` folder. Expected: 3 videos listed.

- [ ] **Step 3: Update `CLAUDE.md`**: folder map, "Batch-processing new files" (new commands; PowerShell line `Get-ChildItem content\*\* -Directory | ForEach-Object { python build_short.py "$($_.Parent.Name)/$($_.Name)" --all }`), every `<project>/...` and `output/` path, Ep1, Ep3 and Why ME paths under "What remains", and a Session state entry (git repo `surturn/content-factory`, this move, the undo command). Update `rules.md` and `template-short/README.md` paths.

- [ ] **Step 4: Run all tests** and `git status`. Expected: all pass, tree clean after commit.

- [ ] **Step 5: Commit** `docs: new content layout`, push the branch, open a draft PR.
