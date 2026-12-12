# Stock Footage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (or superpowers:subagent-driven-development) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `--engine remotion` shorts can show approved stock clips in three layouts with the speaker visible.

**Architecture:** The edit plan gets a `footage` list. `footage.py` fetches candidates from Pixabay and records Sydney's picks per moment; `build_short.py` refuses to render an unapproved moment, ffmpeg conforms each approved clip to its slot, and Remotion draws the layout from geometry computed in Python.

**Tech Stack:** Python 3.12 (stdlib `urllib`, Pillow, pytest), ffmpeg, Remotion/React. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-11-stock-footage-design.md`

## Global Constraints

- Output 1080x1920, 30 fps; export flags and -14 LUFS as in CLAUDE.md.
- `--engine remotion` only. The other engines warn that footage is ignored.
- No clip renders without Sydney's approval.
- The API key is never printed, logged or put in an error message. `.env` stays unversioned.
- Pixabay API terms: cache each search for 24 hours, no mass downloads (3 clips per moment), show the source on the sheet, no hotlinking.
- Layouts: `split`, `overlay`, `background`. Looks: `grey-dots` (default), `natural`.
- Tests: `tools/venv-matte/Scripts/python -m pytest tests -q`.
- Commit messages carry no AI attribution.

## Review Focus

- A query with no hits: the moment stays `wanted`, the command names it and suggests a new query.
- The plan's words or query change after a pick: the old approval is dropped.
- A clip shorter than its moment, at another frame rate or smaller than its slot: looped, resampled, scaled up.
- Missing, wrong or rate-limited key: a clear message, no key in it, `--add` still works.
- A footage moment on a cut word or at the very end of the film: refused by name, or clipped to the film.

---

### Task 0: Clear the working tree

**Files:** `timeline.py`, `tests/test_timeline.py`, `CLAUDE.md` (shared-timeline task 2, already written)

- [ ] **Step 1:** On `agent/shared-timeline`, run the tests. Expected: all pass. If any fail, stop and tell Sydney.
- [ ] **Step 2:** Commit the three files: `timeline: draft and edited states`.
- [ ] **Step 3:** Remove the temporary worktree (its work is committed on the branch) and switch the main folder, which has the venv, `node_modules`, `.env` and footage:

```bash
git worktree remove ../Content.wt/stock-footage
git checkout agent/stock-footage
```

### Task 1: Moment states and record

**Files:** Create `fx/footage.py`, `tests/test_footage.py`

**Interfaces produced:**
- `STATES = ("wanted", "fetched", "approved")`, `class FootageError(Exception)`
- `record_file(content: Path, stem: str) -> Path` (`work/footage/<stem>.json`)
- `load_record(content, stem) -> list[dict]`, `save_record(content, stem, moments) -> None`
- `sync(moments: list[dict], plan: dict) -> list[dict]`: one moment per `plan["footage"]` entry, `{"state","first","last","query","candidates":[],"file":None,"source_url":None,"creator":None}`. An old moment is kept only if `first`, `last` and `query` all match.
- `move(moment: dict, to: str, *, candidates=None, file=None, source_url=None, creator=None, by_sydney=False) -> None`

- [ ] **Step 1: Failing tests**

```python
def fresh():
    return sync([], {"footage": [{"first": 1, "last": 3, "query": "busy cafe", "layout": "split"}]})[0]

def test_search_then_pick():
    m = fresh()
    move(m, "fetched", candidates=[{"letter": "a"}])
    move(m, "approved", file="raw/footage/x.mp4", by_sydney=True)
    assert (m["state"], m["file"]) == ("approved", "raw/footage/x.mp4")

def test_add_skips_search():
    m = fresh(); move(m, "approved", file="raw/footage/x.mp4", by_sydney=True)
    assert m["state"] == "approved"

@pytest.mark.parametrize("to,kw", [("approved", {"file": "x.mp4"}),   # not by Sydney
                                   ("approved", {"by_sydney": True}),  # no file
                                   ("fetched", {"candidates": []})])   # nothing found
def test_guards(to, kw):
    with pytest.raises(FootageError): move(fresh(), to, **kw)

@pytest.mark.parametrize("start", ["fetched", "approved"])
def test_back_to_wanted_clears(start):
    m = fresh(); move(m, "fetched", candidates=[{"letter": "a"}])
    if start == "approved": move(m, "approved", file="x.mp4", by_sydney=True)
    move(m, "wanted")
    assert (m["candidates"], m["file"]) == ([], None)

def test_changed_query_drops_approval():
    m = fresh(); move(m, "approved", file="x.mp4", by_sydney=True)
    [n] = sync([m], {"footage": [{"first": 1, "last": 3, "query": "empty cafe", "layout": "split"}]})
    assert n["state"] == "wanted"

def test_changed_layout_keeps_approval():
    m = fresh(); move(m, "approved", file="x.mp4", by_sydney=True)
    [n] = sync([m], {"footage": [{"first": 1, "last": 3, "query": "busy cafe", "layout": "overlay"}]})
    assert n["state"] == "approved"
```

- [ ] **Step 2:** Run. Expected: FAIL, no module `fx.footage`.
- [ ] **Step 3:** Implement. One `MOVES` table: wanted to {fetched, approved}, fetched to {approved, wanted}, approved to {wanted}.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `footage: moment states`.

### Task 2: Film-time events and pacing

**Files:** Modify `fx/effects.py` (extract the word-to-time code; extend `check_effects`), `fx/footage.py`; test `tests/test_footage.py`

**Interfaces:**
- `effects.word_span(label: str, entry: dict, words: list[dict], segs: list) -> tuple[float, float]`, used by `resolve_effects` and footage.
- `LAYOUTS = ("split","overlay","background")`, `CORNERS = ("bottom-right","top-left")`, `LOOKS = ("grey-dots","natural")`
- `FootageEvent(name="footage", start, end, layout, corner, look, query, file: str | None, number: int)` (frozen dataclass; `number` is 1-based plan order)
- `resolve_footage(plan, words, segs, moments) -> list[FootageEvent]`

- [ ] **Step 1: Failing tests** (use `WORDS`, `SEGS` from `tests/test_effects.py`)

```python
def plan(*entries):
    return {"footage": [{"first": 8, "last": 10, "query": "q", "layout": "split", **e} for e in entries]}

def resolve(p): return resolve_footage(p, WORDS, SEGS, sync([], p))

def test_film_time():
    [e] = resolve(plan({}))
    assert (e.start, e.end, e.look, e.file) == (4.0, 6.4, "grey-dots", None)

def test_corners_alternate_and_can_be_set():
    p = plan({"layout": "overlay", "first": 0, "last": 0}, {"layout": "overlay", "first": 2, "last": 2},
             {"layout": "overlay", "first": 9, "last": 9, "corner": "bottom-right"})
    assert [e.corner for e in resolve(p)] == ["bottom-right", "top-left", "bottom-right"]

def test_end_clipped_to_film():
    [e] = resolve(plan({"first": 11, "last": 11}))
    assert e.end == 8.0

@pytest.mark.parametrize("bad", [{"layout": "pip"}, {"corner": "top-right"}, {"look": "sepia"},
                                 {"query": ""}, {"first": 5}])
def test_refused(bad):
    with pytest.raises((FootageError, EffectError)): resolve(plan(bad))

def foot(a, b): return FootageEvent("footage", a, b, "split", None, "natural", "q", None, 1)

def test_footage_may_change_fast():
    assert check_effects([foot(0, 2), foot(2, 4)], 10.0) == []

@pytest.mark.parametrize("name", ["text-behind", "floating-card", "collage"])
def test_footage_never_overlaps_another_effect(name):
    other = FxEvent(name, "proof", 5.0, 7.0, "x", None)
    assert any("overlap" in p for p in check_effects([foot(1, 6), other], 12.0))

def test_two_footage_moments_cannot_overlap():
    assert any("overlap" in p for p in check_effects([foot(0, 3), foot(2, 5)], 10.0))
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Hold at least `MIN_HOLD` (1.2 s). The 3 s step rule is skipped only when both events are footage.
- [ ] **Step 4:** Run all tests. Expected: PASS, existing effect tests unchanged.
- [ ] **Step 5:** Commit `footage: plan entries and pacing`.

### Task 3: Search, sheet, pick, add

**Files:** Create `fx/stock.py`, `footage.py`, `tests/test_stock.py`

**Interfaces:**
- `api_key(name: str = "PIXABAY_API_KEY", root: Path = ROOT) -> str | None`: environment first, then the `NAME=value` line in `root/.env` (quotes stripped).
- `search(query: str, key: str, cache: Path, *, fetch=<urllib GET returning bytes>, now=time.time) -> list[dict]` with `{"source":"pixabay","id","page","creator","url","width","height","duration"}`, portrait first, popularity order kept within each group. Request `https://pixabay.com/api/videos/?key=..&q=..&per_page=20&safesearch=true`.
- Rendition: the smallest with width >= 1080 or height >= 1920, else the largest; empty URLs skipped.
- `footage.py "P/E" <video> [--pick 1b 2a] [--add N PATH --source URL]`

- [ ] **Step 1: Failing tests** with a fake `fetch` returning a recorded response of one landscape and one portrait hit:

```python
def test_portrait_first(tmp_path):
    assert [h["id"] for h in search("cafe", "K", tmp_path, fetch=fake)] == [2, 1]

def test_cached_for_24_hours(tmp_path):
    calls = []
    for t in (0, 86_399, 86_401):
        search("cafe", "K", tmp_path, fetch=counting(calls), now=lambda: t)
    assert len(calls) == 2

def test_no_hits(tmp_path):
    assert search("zzz", "K", tmp_path, fetch=lambda u: b'{"hits": []}') == []

@pytest.mark.parametrize("code", [400, 429])
def test_error_never_shows_key(tmp_path, code):
    with pytest.raises(FootageError) as e:
        search("cafe", "SECRET123", tmp_path, fetch=raising(code))
    assert "SECRET123" not in str(e.value) and str(code) in str(e.value)

def test_key_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    (tmp_path / ".env").write_text('PIXABAY_API_KEY="abc"\n')
    assert api_key(root=tmp_path) == "abc"
```

Plus, driving `footage.main(argv, content=..., fetch=...)` on a temporary episode with a reviewed plan:
`test_pick_copies_clip_and_records_source` (after `--pick 1a`, `raw/footage/1-<id>.mp4` exists and the record has `source_url`, `creator`, state `approved`), `test_add_without_key` (`--add 1 clip.mp4 --source https://www.pexels.com/video/1/` approves), `test_no_hits_names_the_moment` (state stays `wanted`, output contains the query).

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Search downloads the top 3 per `wanted` moment to `raw/footage/candidates/`; approved moments are left alone. The sheet `work/footage/<stem>.jpg` has one row per candidate: 3 frames (ffmpeg) and a Pillow label `1a  pixabay  <creator>  <w>x<h>`. Print "check: no logos, brands or recognisable people used badly".
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `footage: search, sheet, pick and add`.

### Task 4: Geometry, staging and the build gate

**Files:** Modify `fx/footage.py`, `fx/pipeline.py` (`stage_effects`, `write_props`, `render_remotion`), `build_short.py` (`build_one`); test `tests/test_footage.py`, `tests/test_pipeline.py`

**Interfaces:**
- `boxes(layout: str, corner: str | None, ay: float) -> dict` with `footage`, `speaker` as `[x, y, w, h]`, `cropY: int`, `captionBottom: int` (pixels from the top).

| layout | footage | speaker | captionBottom |
|---|---|---|---|
| split | 0,0,1080,960 | 0,960,1080,960; `cropY = clamp(ay - 384, 0, 960)` | 1040 |
| overlay bottom-right | 0,0,1080,1920 | 480,960,540,960 | 960 |
| overlay top-left | 0,0,1080,1920 | 0,120,540,960 | 1382 |
| background | 90, clamp(ay + 330, 880, 1060), 900,506 | 0,0,1080,1920 | 1382 |

- `conform(src: Path, dst: Path, w: int, h: int, seconds: float) -> None`: ffmpeg `-stream_loop -1`, scale to cover, centre crop, 30 fps, `-an`, `-t seconds`.
- Props: each footage item is `{"start","end","layout","look","src","boxes"}` in `props["footage"]`. `ay` is the median anchor of the segments the moment covers.

- [ ] **Step 1: Failing tests:** one assertion per table row, `cropY` clamps at both ends, `conform` on a 1 s 320x180 24 fps clip into 1080x960 for 3 s probes as 1080x960, 30 fps, 3.0 s, no audio; and:

```python
def test_overlay_needs_the_cutout():
    assert needs_matte({"backdrop": "original"}, ["footage:overlay"]) is True
```

plus a `build_one` test: reviewed plan with an unapproved moment leaves status `waiting_assets`, prints `footage 1`, renders nothing.

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. In `build_one`: `sync`, `resolve_footage`, pass `events + footage` to `check_effects`, treat unapproved moments and missing files like missing assets. Other engines print `note: footage ignored (needs --engine remotion)`. `needs_matte` (in `fx/looks.py`) counts `footage:overlay`.
- [ ] **Step 4:** Run all tests. Expected: PASS.
- [ ] **Step 5:** Commit `footage: layouts geometry and build gate`.

### Task 5: Remotion layouts

**Files:** Create `remotion/src/layers/Footage.tsx`; modify `remotion/src/types.ts`, `remotion/src/Short.tsx`, `remotion/src/layers/Captions.tsx`; test `tests/test_render.py`

**Interfaces:** consumes `props.footage` from Task 4. `Captions` gets `bottomAt?: number` (pixels from the top; default 1382).

- [ ] **Step 1: Failing test:** in the style of `tests/test_render.py`, render one still per layout with a solid red clip and a solid blue speaker base; assert pixel colours: split (540,200) red and (540,1700) blue; overlay bottom-right (100,200) red; background (540,200) blue and the card centre red. Use `look: "natural"` so colours are exact.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. `grey-dots` is `grayscale(1) contrast(1.15) brightness(0.9)` plus a 6 px radial-gradient dot layer. `split` shows `base.mp4` offset by `-cropY`. `overlay` draws the cut-out frames scaled into the speaker box; with no cut-out, the base video cropped into that box with a 24 px radius. The footage layer sits above effects' picture and below captions.
- [ ] **Step 4:** Run, then `npx tsc --noEmit` in `remotion/`. Expected: PASS, no errors.
- [ ] **Step 5:** Commit `footage: split, overlay and background layouts`.

### Task 6: Real run and docs

**Files:** Modify `CLAUDE.md` (motion engine section, the `split` crop exception, session state), `rules.md` (rules 0 and 4: approved stock after own material)

- [ ] **Step 1:** Make a test episode from an existing take, with three moments, one per layout. Run `footage.py`; it reads the key itself.
- [ ] **Step 2:** Show Sydney the sheet; record their picks. Add one Pexels clip: find it in Chrome, show it, download only after their yes to that file, `--add` it.
- [ ] **Step 3:** Build with `--engine remotion`. Check frames of each layout (face clear of captions and corner), watch it in motion, probe size, fps, codec and loudness.
- [ ] **Step 4:** Update the two docs. Run all tests. Commit `footage: docs`.
- [ ] **Step 5:** Report what was checked and what was not. Draft PR only on Sydney's yes.
