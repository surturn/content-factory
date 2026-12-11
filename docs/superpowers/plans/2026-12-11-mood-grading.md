# Warm look and mood moments Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `warm` look and word-timed `gloomy` moments to `--engine remotion`.

**Architecture:** Python resolves `"moods"` from the plan into film times and puts them in the Remotion props. Remotion grades the media elements (base video, cut-out frames, stock clips) with `@remotion/effects`, and lays a dark film over the room and clips, under all text. Videos with no LUT and no mood render through the same elements as today.

**Tech Stack:** Python 3.12, pytest, Remotion 4.0.549, `@remotion/effects`, `@remotion/media`, ffmpeg 9.

**Spec:** `docs/superpowers/specs/2026-12-11-mood-grading-design.md`

## Global Constraints

- 1080x1920, 30 fps, h264_nvenc export flags as in `CLAUDE.md`.
- Only `--engine remotion`. Other engines print `note: moods ignored (needs --engine remotion)`.
- No default look. `warm` is one more preset in `template-short/template.json`; all numbers live there.
- Captions, text effects and cards are never tinted by a mood.
- Face floor 80 outside a mood, 55 inside (`fx.mood_face_luma_floor`).
- Mood fade 0.4 s in and out. Moods do not overlap each other and are not passed to `check_effects`.
- Borrowed files and numbers are recorded in `vendor/REGISTRY.md`.
- Every render and still passes `--gl=angle`.
- Many files are CRLF. Keep each file's line endings.
- Tests: `tools/venv-matte/Scripts/python -m pytest tests -q`. Render tests need internet.

## Review Focus

1. A plan with no `moods` and a non-LUT look: props and picture are what they are today.
2. Mood on a cut word, or on words a moved hook splits: build stops, naming the mood.
3. Mood shorter than the two fades, or ending at the film end: no jump, no crash.
4. Cut-out fallback with `warm`: grade still applies, warning says the room is not dimmed.
5. Unknown mood name or missing `first`: message lists the choices, no traceback.

---

### Task 1: Remotion upgrade and WebGL proof (gate)

**Files:**
- Modify: `remotion/package.json`, `remotion/package-lock.json`, `fx/pipeline.py` (`render_remotion`)
- Create: `tests/fixtures/effects/index.tsx` (a tiny composition for this proof only)
- Test: `tests/test_effects_render.py`

**Interfaces:**
- Produces: all `remotion` and `@remotion/*` packages at exactly `4.0.549`, plus `@remotion/effects` and `@remotion/media`; every `npx remotion` call carries `--gl=angle`.

- [ ] **Step 1:** Write `test_color_correction_darkens_a_frame` (an `<Img effects={[colorCorrection({exposure: -1})]}>` of mid grey 128 renders below 100) and `test_lut_inverts_a_video` (a `<Video effects={[lut({content: INVERT_CUBE})]}>` of red renders cyan: r < 60, g > 200, b > 200).
- [ ] **Step 2:** Run. Expected: FAIL, package `@remotion/effects` not found.
- [ ] **Step 3:** `cd remotion && npm install --save-exact remotion@4.0.549 @remotion/cli@4.0.549 @remotion/google-fonts@4.0.549 @remotion/layout-utils@4.0.549 @remotion/effects@4.0.549 @remotion/media@4.0.549`. Add `--gl=angle` to every render and still in `fx/pipeline.py` and the tests.
- [ ] **Step 4:** Run the two tests. Expected: PASS. **If WebGL fails here, stop and ask Sydney**: the fallback in the spec changes Tasks 3 and 5.
- [ ] **Step 5:** Add `test_every_screen_effect_still_renders` (parametrised over the 15 names, one still at mid-effect, red or blue test media). Run the full suite and `npm run check`. Expected: all pass.
- [ ] **Step 6:** Commit `mood grading: remotion 4.0.549 with effects`.

### Task 2: The warm LUT

**Files:**
- Create: `vendor/ghost-editor/gen_luts.py` (copied, trimmed to `portra400`), `vendor/ghost-editor/LICENSE`, `vendor/ghost-editor/portra400.cube`
- Modify: `vendor/REGISTRY.md` (ghost-editor and Spectral Film LUT, with the pinned commit)
- Test: `tests/test_lut.py`

**Interfaces:**
- Produces: `vendor/ghost-editor/portra400.cube`, `LUT_3D_SIZE 33`, input and output Rec.709.

- [ ] **Step 1:** Write `test_cube_is_complete` (`LUT_3D_SIZE 33` and 35937 data lines) and `test_cube_keeps_grey_warm_and_readable` (mid grey through ffmpeg `lut3d`: r >= b, luma between 90 and 170).
- [ ] **Step 2:** Run. Expected: FAIL, file missing.
- [ ] **Step 3:** In a throwaway venv `tools/venv-lut` (already ignored by `venv*/`): `pip install spectral_film_lut==0.18.12`, run the vendored script. If the install fails on Windows, write the cube from a small script of our own curves instead, ledger a ruling, and tell Sydney.
- [ ] **Step 4:** Run the tests. Expected: PASS. If grey is not warm, keep the cube and let `temperature` in Task 3 supply the warmth; ledger it and drop `r >= b`.
- [ ] **Step 5:** Commit `mood grading: portra 400 film look`.

### Task 3: The `warm` look

**Files:**
- Modify: `template-short/template.json` (`fx.looks`), `fx/looks.py`, `fx/pipeline.py`, `remotion/src/types.ts`, `remotion/src/layers/Background.tsx`, `remotion/src/layers/Speaker.tsx`, `remotion/src/Short.tsx`
- Create: `remotion/src/grading.ts`
- Test: `tests/test_looks.py`, `tests/test_footage_render.py`

**Interfaces:**
- Produces: every preset has `"lut": ""` and `"temperature": 0`. `warm` = `{"backdrop": "dim", "grade": 1.05, "vignette": 0.8, "drift": 0.04, "temperature": 0.15, "lut": "vendor/ghost-editor/portra400.cube", accent, color, image as the others}`. `BACKDROPS` gains `"dim"` (`blur(4px) brightness(0.6) saturate(0.95)`).
- Produces: `render_remotion` copies the LUT to `.fx/fx/look.cube` and sets `look.lut` to that name. `grading.ts`: `useGradeEffects(look, strength, mood?): EffectsProp | null` (null when there is nothing to apply), loading the cube once with `delayRender`.

- [ ] **Step 1:** Tests: `test_warm_needs_the_cut_out`, `test_every_preset_has_every_setting`, and a render test: the same grey base in `natural` and `warm` (no cut-out) gives `warm` a higher r minus b; `natural` stays within 3 levels of the source.
- [ ] **Step 2:** Run. Expected: FAIL, unknown look `warm`.
- [ ] **Step 3:** Implement. `Background` and `Speaker` use `<Video>` / `<Img effects>` only when `useGradeEffects` returns a list; otherwise they are unchanged. Update the fallback warning to say the room is not dimmed.
- [ ] **Step 4:** Run the suite. Expected: PASS.
- [ ] **Step 5:** Commit `mood grading: warm look`.

### Task 4: Moods in the plan (Python)

**Files:**
- Create: `fx/moods.py`
- Modify: `template-short/template.json` (`fx.moods`, `fx.mood_face_luma_floor`), `build_short.py` (`build_one`), `fx/pipeline.py` (`write_props`, `render_remotion`), `fx/qc.py` (`dark_faces`)
- Test: `tests/test_moods.py`, `tests/test_qc.py`

**Interfaces:**
- Consumes: `fx.effects.word_span(label, entry, words, segs)`.
- Produces: `MoodError`; frozen `MoodEvent(name: str, start: float, end: float, number: int)`; `load_moods() -> dict`; `resolve_moods(plan, words, segs, presets) -> list[MoodEvent]` (sorted; raises `MoodError` on unknown name, missing `first`, cut or split words, overlap).
- Produces: `fx.moods.gloomy` = `{"exposure": -0.7, "temperature": -0.35, "saturation": 0.55, "contrast": 1.08, "vignette": 1.0, "film": 0.32, "fade": 0.4}`.
- Produces: props `"moods": [{"start", "end", "name", ...preset}]`; `dark_faces(video, floor, duration, step=2.0, skip=(), low=(), low_floor=55.0)`, which samples every `low` span's middle as well.

- [ ] **Step 1:** Tests: resolve gives film times; unknown name lists `gloomy`; missing `first`; cut word; two overlapping moods; `occurrence`; a face of luma 65 passes inside a `low` span and fails outside; a 1 s mood between two samples is still checked.
- [ ] **Step 2:** Run. Expected: FAIL, no module `fx.moods`.
- [ ] **Step 3:** Implement. `build_one` resolves moods next to footage, prints `skip <name>: <reason>` on `MoodError`, passes them to `render_remotion` and `dark_faces`, and records `moods` in the status file.
- [ ] **Step 4:** Run the suite. Expected: PASS.
- [ ] **Step 5:** Commit `mood grading: moods in the plan`.

### Task 5: Moods on screen

**Files:**
- Modify: `remotion/src/types.ts`, `remotion/src/grading.ts`, `remotion/src/Short.tsx`, `remotion/src/layers/Background.tsx`, `remotion/src/layers/Footage.tsx`
- Create: `remotion/src/layers/Film.tsx`
- Test: `tests/test_mood_render.py`; read the vignette in `heygen-com/hyperframes` and record it in `vendor/REGISTRY.md` only if its numbers are used

**Interfaces:**
- Consumes: props `moods` from Task 4.
- Produces: `moodAt(moods, seconds): {mood, k}` with `k = clamp(min((t - start) / fade, (end - t) / fade), 0, 1)`; a context so layers inside `Sequence`s read film time; `Film` = a layer of `rgba(8,14,28, film * k)`.

Layer order: `Film` sits inside `Background` and over each stock clip, so it is under text effects, cards and captions. The speaker is darkened by `colorCorrection` only, so the face stays brighter than the room. The mood vignette raises the existing vignette layer's opacity from the look's value towards the mood's.

- [ ] **Step 1:** Render tests: middle of a mood is at least 30 levels darker than before it, in `natural` and `warm`; the first mood frame is within 5 levels of ungraded; a caption pixel is the same inside and outside the mood; a split footage clip is darker inside the mood; a 0.5 s mood renders.
- [ ] **Step 2:** Run. Expected: FAIL, brightness unchanged.
- [ ] **Step 3:** Implement. Exposure, temperature, saturation and contrast interpolate from the look's values towards the mood's by `k`.
- [ ] **Step 4:** Run the suite and `npm run check`. Expected: PASS.
- [ ] **Step 5:** Commit `mood grading: gloomy on screen`.

### Task 6: HDR phone footage

**Files:**
- Modify: `build_short.py` (`probe`), `fx/pipeline.py` (`make_base`), `vendor/REGISTRY.md`
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Produces: `probe()` returns `"transfer": str`; `hdr_filter(info) -> str`, empty unless `transfer` is `smpte2084` or `arib-std-b67`, else the zscale and hable tonemap chain ending in `format=yuv420p,` (after `kajisho5/ffmpeg-skill`, MIT).

- [ ] **Step 1:** Tests: `test_sdr_gets_no_tonemap`; `test_hdr_base_comes_out_bt709` (a made clip tagged `smpte2084` / `bt2020` goes through `make_base` and probes as `bt709`).
- [ ] **Step 2:** Run. Expected: FAIL, no `hdr_filter`.
- [ ] **Step 3:** Implement, tags set to bt709 on the output.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `mood grading: tone map HDR footage`.

### Task 7: Real run and docs

**Files:**
- Modify: `CLAUDE.md` (looks list, a "Moods" section, session state), `rules.md`

- [ ] **Step 1:** Make `content/Test/Mood1` from a copy of `content/Making AI Personal/Ep3/raw/Part 1/series-intro.mp4`, plan with one `gloomy` moment. Build with `--look natural`, then `--look warm`.
- [ ] **Step 2:** Put one still each of natural, warm and gloomy on a sheet; check face, captions, size, fps, codec, loudness and the `cutout` field.
- [ ] **Step 3:** Update the docs, run the full suite, commit `mood grading: docs`.
- [ ] **Step 4:** Send Sydney the sheet and the video path. Sydney watches it in motion. Leave the test episode until Sydney says to delete it.
