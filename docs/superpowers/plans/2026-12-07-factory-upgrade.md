# Video Factory Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Talking-head shorts with the speaker cut out, graded, and motion graphics behind and around them, driven by the reviewed edit plan.

**Architecture:** ffmpeg joins the kept segments into one silent `base.mp4`; a Python matte step turns its frames into a transparent speaker layer; Remotion composes background, behind layer, speaker, front layer and captions; ffmpeg adds the audio and exports.

**Tech Stack:** Python 3.12, ffmpeg 9.0.2 (NVENC), PyTorch (CUDA) in its own venv, Remotion 4.0.517, React 19.2.0, Node 26, pytest.

**Spec:** `docs/superpowers/specs/2026-12-07-factory-upgrade-design.md`

Covers the spec's build steps 1 and 2. Step 3 (remaining effects, Lemo-Opuscar inserts, Google Flow handoff) gets its own plan after the first real video.

## Global Constraints

- Work in `C:\Users\semutryr\Desktop\Content`. It is not a git repo (Sydney's choice), so there are no commit steps. Before editing an existing file, copy it to `<name>.bak-fx`.
- Output 1080x1920, 30 fps, 120 s max, `-c:v h264_nvenc -preset p4 -cq 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`, -14 LUFS, true peak under -1.5 dBTP.
- Raw footage is never modified.
- Crop only when the picture needs it (aspect differs from 9:16). Held zoom at most 1.15; a zoom-through may exceed it for under 0.5 s.
- Captions: 80% width, between 25% and 72% of height, 3 words per cue, active word highlighted.
- 6 GB VRAM: never run transcription, matte and Remotion render at the same time.
- Read third-party code before running it. Copy at a pinned commit into `vendor/<name>/` with its LICENSE and add a row to `vendor/REGISTRY.md`.
- Matte dependencies go in `tools/venv-matte`, never in the system Python (PyAV 18.1.1 pin).
- Old engines `ffmpeg` and `openfilm` keep working. `ffmpeg` stays the default until Sydney approves the first `remotion` video.
- No paid APIs.

## Review Focus

1. Rotated or low-resolution phone footage (720x1280 with rotation 90) comes out upright at 1080x1920. Test in Task 5.
2. A frame with no person (hand over lens, screen recording) gives an empty matte and a recorded fallback, not a crash. Test in Task 1.
3. An effect pointing at a word that was cut fails with a message naming the effect and word. Test in Task 4.
4. A matte run stopped halfway resumes and never counts a half-written frame. Test in Task 1.
5. Long text behind the speaker shrinks to 80% width instead of running off screen. Check in Task 6.

---

## Part A: proof (go or no-go)

### Task 1: Matte interface with BiRefNet

**Files:**
- Create: `fx/__init__.py`, `fx/matte.py`, `tools/venv-matte/`, `vendor/effects-skill/` (`scripts/cutout.py`, `LICENSE` at commit `033fae29602e5a8068266bceaa319482429f8d5b`), `vendor/REGISTRY.md`, `tests/test_matte.py`
- Modify: `factory.py` (add `"fx"`, `"tests"`, `"vendor"`, `"remotion"`, `"docs"` to `SHARED`)

**Interfaces:**
- Produces: `matte_frames(frames: Path, out: Path, model: Callable[[Image], np.ndarray], smooth: float = 0.0) -> MatteStats`
- Produces: `MatteStats(frames: int, empty: int, seconds: float, jitter: float)`
- Produces: `edge_jitter(alphas: list[np.ndarray]) -> float` (alphas in 0..1; mean absolute frame-to-frame change over pixels that are between 0.05 and 0.95 in either frame; 0.0 when there are none)
- Produces: `load_model(name: str) -> Callable` for `"birefnet"`
- Output files: `out/<frame stem>.webp`, RGBA

- [ ] **Step 1:** Create the venv and install `torch torchvision` (CUDA build from the PyTorch index), `"transformers<5" timm kornia einops pillow numpy pytest`. Verify: `tools/venv-matte/Scripts/python -c "import torch;print(torch.cuda.is_available())"` prints `True`.
- [ ] **Step 2:** Read `cutout.py` and the model's remote code on Hugging Face for `ZhengPeng7/BiRefNet-portrait`. Record the model revision hash in `vendor/REGISTRY.md` and pass it as `revision=` when loading.
- [ ] **Step 3:** Write the failing tests, using a fake model so no download is needed.

```python
def test_edge_jitter_zero_for_identical_frames():
    a = np.full((8, 8), 0.5)
    assert edge_jitter([a, a.copy()]) == 0.0

def test_edge_jitter_measures_change():
    assert edge_jitter([np.full((8, 8), 0.4), np.full((8, 8), 0.6)]) == pytest.approx(0.2)

def test_empty_matte_is_counted(tmp_path):        # three black frames, model returns zeros
    stats = matte_frames(frames_dir, tmp_path / "out", lambda im: np.zeros(im.size[::-1]))
    assert (stats.frames, stats.empty) == (3, 3)

def test_resume_redoes_partial_frame(tmp_path):   # out/000002.webp.tmp left behind
    stats = matte_frames(frames_dir, out, fake_model)
    assert len(list(out.glob("*.webp"))) == 3 and not list(out.glob("*.tmp"))
```

- [ ] **Step 4:** Run `tools/venv-matte/Scripts/python -m pytest tests/test_matte.py -v`. Expected: FAIL on import.
- [ ] **Step 5:** Implement `fx/matte.py`. Write each frame to `.tmp` then rename. `smooth` is the weight of the previous alpha (`a = smooth*prev + (1-smooth)*cur`). A frame is empty when its maximum alpha is below 0.5. On resume, load the previous finished frame's alpha so smoothing continues.
- [ ] **Step 6:** Run the tests. Expected: 4 pass.

### Task 2: Matte comparison

**Files:**
- Create: `tools/compare_mattes.py`; add loaders to `fx/matte.py`; update `vendor/REGISTRY.md`
- Output: `_proof/` (frames, mattes, `compare.jpg`, `compare.mp4`, `results.md`)

**Interfaces:**
- Consumes: `matte_frames`, `load_model`
- Produces: `load_model` also accepts `"modnet"`, `"mediapipe"`, `"rvm"`

- [ ] **Step 1:** Extract the first 8 s of `Making ai personal/raw/Ep3/Part 1/series-intro.mp4` at 30 fps, scaled to 1080x1920, into `_proof/frames/` (240 frames).
- [ ] **Step 2:** Add loaders. MODNet weights come from the link in the `ZHKKKe/MODNet` README; if that download is unavailable, drop MODNet and say so in `results.md`. MediaPipe uses `selfie_segmenter.tflite` from Google. RVM loads `mobilenetv3` from `PeterL1n/RobustVideoMatting` at a pinned commit, comparison only: do not copy its code into the factory.
- [ ] **Step 3:** Run five variants: `birefnet`, `birefnet` smooth 0.5, `modnet`, `mediapipe`, `rvm`.
- [ ] **Step 4:** Write `results.md` with, per variant: seconds per video second, `jitter`, empty frames. Make `compare.jpg` (same frame, 3x crop of hair, over a flat dark colour) and `compare.mp4` (side by side at playback speed).
- [ ] **Step 5:** Look at both and note visible flicker or chewed edges per variant. Verify: `results.md` has a row for every variant that ran.

### Task 3: Proof composition, then Sydney's go or no-go

**Files:**
- Create: `remotion/package.json` (versions from `vendor/effects-skill` upstream: remotion, @remotion/cli, @remotion/renderer all `4.0.517`; react, react-dom `19.2.0`), `remotion/src/index.tsx`, `remotion/src/Short.tsx`, `remotion/src/layers/Background.tsx`, `remotion/src/layers/Speaker.tsx`, `remotion/src/effects/TextBehind.tsx`, `remotion/src/effects/FloatingCard.tsx`
- Vendor: the matching effect and kit files from `Dryxio/effects-skill` at the pinned commit

**Interfaces:**
- Produces: composition id `Short`, props type:

```ts
type ShortProps = {
  durationInFrames: number; base: string; cutDir: string | null; matteOk: boolean;
  cues: {start: number; end: number; words: {t: number; text: string; em: boolean}[]}[];
  effects: {name: string; start: number; end: number; text?: string; asset?: string}[];
};
```

Times are seconds. `base` and `cutDir` are paths inside Remotion's public dir.

- [ ] **Step 1:** Build `Short`, 1080x1920, 30 fps. Layer order: graded and blurred base, behind effects, speaker cut-out (same grade, brighter than the background), front effects, vignette. Video through `OffthreadVideo`. Slow camera drift from scale 1.00 to 1.06.
- [ ] **Step 2:** When `matteOk` is false or `cutDir` is null, draw no speaker layer and place `TextBehind` in front with a soft shadow.
- [ ] **Step 3:** Render 8 s with the best matte from Task 2, one text behind and one floating card.
- [ ] **Step 4:** Make `_proof/before-after.mp4` (raw left, new right). Pull 6 frames and look at them: face clearly lit, text readable, edges clean.
- [ ] **Step 5:** Measure mean luma of the face box (use `FaceFinder` from `build_short.py`) on those frames; record the value in `results.md` as the starting point for the floor.
- [ ] **Step 6:** **STOP.** Send Sydney `before-after.mp4`, `compare.mp4` and the timings. Continue only on a yes. Sydney picks the matte model and the face-brightness floor is set from the approved look.

---

## Part B: first real video

### Task 4: Status moves and effect rules

**Files:**
- Create: `fx/status.py`, `fx/effects.py`, `tests/test_status.py`, `tests/test_effects.py`

**Interfaces:**
- Produces: `STATES = ("transcribed", "planned", "reviewed", "waiting_assets", "built", "approved")`
- Produces: `read_status(project: Path, stem: str) -> str` (no file: inferred from existing transcript, plan, reviewed flag and output)
- Produces: `move(project: Path, stem: str, to: str, *, missing: Sequence[str] = (), skipped: bool = False, by_sydney: bool = False) -> str`, raising `StatusError`
- Produces: `FxEvent(name: str, intent: str, start: float, end: float, text: str | None, asset: str | None)`
- Produces: `resolve_effects(plan: dict, words: list[dict], segs: list[Seg]) -> list[FxEvent]`, raising `EffectError`
- Produces: `check_effects(events: list[FxEvent], total: float) -> list[str]` (problem messages, empty when fine)
- Plan format: `"effects": [{"name": "text-behind", "intent": "emphasis", "first": 12, "last": 17, "text": "NO NEW GPU", "asset": null}]`
- Names: `text-behind`, `floating-card`, `zoom-through`. Intents: `emphasis`, `proof`, `pattern-break`, `transition`.

Allowed moves: `transcribed>planned`, `planned>reviewed`, `reviewed>waiting_assets`, `reviewed>built`, `waiting_assets>built`, `built>built`, `built>approved`, `approved>built`, and any state back to `planned` (redraft).

- [ ] **Step 1:** Write one test per allowed move, plus these refusals:

```python
@pytest.mark.parametrize("start,to,kw", [
    ("planned", "built", {}),                        # not reviewed
    ("reviewed", "built", {"missing": ["a.png"]}),   # asset missing
    ("built", "approved", {}),                       # not Sydney
])
def test_refused(project, start, to, kw): ...        # raises StatusError

def test_skip_allows_missing_asset(project):
    assert move(project, "t", "built", missing=["a.png"], skipped=True) == "built"
```

- [ ] **Step 2:** Write the effect tests:

```python
def test_cut_word_is_named():
    with pytest.raises(EffectError, match=r"text-behind.*word 5"): resolve_effects(...)

def test_unknown_name_and_intent_refused(): ...      # EffectError

def test_gap_over_10s_reported():
    assert any("10" in p for p in check_effects([ev(0, 2), ev(15, 17)], 20.0))

def test_two_starts_within_3s_reported():
    assert check_effects([ev(0, 1), ev(2, 3)], 8.0)

def test_good_spacing_passes():
    assert check_effects([ev(1, 3), ev(9, 11)], 15.0) == []
```

The gap rule also covers the start of the film to the first effect and the last effect to the end. The spec's 80% speaker visibility rule has no full-screen effect to count until the inserts plan, which adds it.

- [ ] **Step 3:** Run both test files. Expected: FAIL on import.
- [ ] **Step 4:** Implement. Map word index to film time the way `plan_captions` does (`s.at + max(0, w["start"] - s.src_in)`).
- [ ] **Step 5:** Run `tools/venv-matte/Scripts/python -m pytest tests -v`. Expected: all pass.

### Task 5: `--engine remotion` in the builder

**Files:**
- Create: `fx/pipeline.py`, `tests/test_pipeline.py`
- Modify: `build_short.py` (`--engine` choices, `build_one`, split the audio and loudness part of `render_ffmpeg` into `mux_audio`)

**Interfaces:**
- Consumes: `resolve_effects`, `check_effects`, `move`, `matte_frames`, `ShortProps`
- Produces: `make_base(raw: Path, segs: list[Seg], dst: Path) -> None` (silent, 1080x1920, 30 fps; scale to cover and centre-crop on the face anchor only if the aspect differs)
- Produces: `write_props(proj: Path, cues: list[Cue], events: list[FxEvent], matte_ok: bool, total: float) -> Path`
- Produces: `render_remotion(proj: Path, segs, music: Path | None, out: Path) -> None`
- Produces: `mux_audio(proj: Path, video: Path, segs, music: Path | None, out: Path) -> None`

- [ ] **Step 1:** Write the failing test with a generated clip:

```python
def test_base_is_upright_1080x1920(tmp_path):
    # 1280x720 testsrc with rotation 90 metadata, two 1 s segments
    make_base(src, segs, dst)
    info = probe(dst)
    assert (info["width"], info["height"]) == (1080, 1920)
    assert info["duration"] == pytest.approx(2.0, abs=1 / 30)
```

- [ ] **Step 2:** Run it. Expected: FAIL on import.
- [ ] **Step 3:** Implement `make_base`, then run the test. Expected: PASS.
- [ ] **Step 4:** Wire the `remotion` engine: no `plan_broll` overlays, effect problems from `check_effects` stop the build with every message printed, matte runs through `tools/venv-matte`, `matte_ok` is false when `empty > 0` or `jitter` exceeds the limit chosen in Task 3, then Remotion renders silent video and `mux_audio` finishes it. Move the status to `built`.
- [ ] **Step 5:** Verify the old path: build any reviewed plan with the default engine and compare `edit.json` segments to before the change. Expected: identical.

### Task 6: Captions and zoom-through

**Files:**
- Create: `remotion/src/layers/Captions.tsx`, `remotion/src/effects/ZoomThrough.tsx`
- Modify: `remotion/src/Short.tsx`, `remotion/src/effects/TextBehind.tsx`

**Interfaces:**
- Consumes: `ShortProps.cues`, `effects` with names `zoom-through`, `text-behind`, `floating-card`

- [ ] **Step 1:** Captions from `cues`: safe zone from Global Constraints, bold sans for words, serif italic for words with `em`, active word highlighted. `@remotion/captions` or `template-tiktok` only if this proves hard.
- [ ] **Step 2:** `ZoomThrough`: under 0.5 s, then return to at most 1.15.
- [ ] **Step 3:** `TextBehind` fits its text to 80% width.
- [ ] **Step 4:** Render stills with a 3-character text and a 40-character text. Expected: both inside the frame, captions inside the safe zone.

### Task 7: Quality gate, rules, first video

**Files:**
- Create: `fx/qc.py`, `tests/test_qc.py`
- Modify: `build_short.py`, `template-short/template.json` (add `"fx": {"face_luma_floor": <from Task 3>, "jitter_limit": <from Task 3>, "matte_model": "<picked>"}`), `CLAUDE.md`, `rules.md`

**Interfaces:**
- Produces: `face_luma(frame_bgr: np.ndarray, box: tuple[int, int, int, int]) -> float`

- [ ] **Step 1:** Test: a frame of solid grey 128 returns `pytest.approx(128, abs=1)`; a box partly outside the frame is clipped, not an error.
- [ ] **Step 2:** Implement. After rendering, sample one frame every 2 s; if a detected face is below the floor, exit non-zero naming the timestamp and leave the status unchanged.
- [ ] **Step 3:** Update `CLAUDE.md` (new engine, crop rule, zoom-through exception, venv, session state) and `rules.md` (no fixed glitch cutaways on `remotion` videos).
- [ ] **Step 4:** Run all tests. Expected: all pass.
- [ ] **Step 5:** Build one real video end to end from Sydney's next take (4K 30 fps, filmed to the spec's checklist). Check size, length, loudness and 8 frames. Record Sydney's hands-on minutes (target under 45) and the render time.
- [ ] **Step 6:** In the video's status file, record `effects` used, `hook` type, `seconds` and `first_3s` (what happens on screen), so posts can be compared later.
- [ ] **Step 7:** Send it to Sydney. Move to `approved` only on a yes.
