# SDD ledger — plan: docs/superpowers/plans/2026-12-07-factory-upgrade.md
Ruling: no git repo, so no worktree, no commits, no sdd scripts; this file is the ledger — Sydney keeps Content without git — cost if wrong: no diff history, only .bak-fx copies.
Pre-flight: matte_frames (T1) used by T2, T5: signatures match. ShortProps (T3) used by T5, T6: matches. resolve_effects/move (T4) used by T5: matches. face_luma (T7): FaceFinder from build_short.py reused in T3.
Task 1: complete (tests: pytest tests/test_matte.py -> 5 passed in 0.46s)
Task 2: complete (five variants ran, _proof/results.md; Ruling: webp method 4 -> 0 — 5x faster saves, slightly larger files — cost if wrong: disk space)
Task 3: proof rendered (_proof/before-after.mp4); STOP for Sydney go/no-go. Rulings: text sits above head from matte headTop; floating card moved to top so captions have the lower zone; speaker brightness 1.1.
Ruling: added choke=3px to matte_frames (test_choke_pulls_the_edge_in RED then GREEN) — pale rim from the white wall — cost if wrong: thin hair detail lost.
Task 3: complete. Sydney: "direction seems okay but its not the set default for all my videos, let the setting be dynamic" — go. Matte BiRefNet (Sydney named no model; recommended one taken).
Ruling: looks are presets in template.json, chosen per video in the plan ("look") or --look; no default, remotion build refuses without one — Sydney's dynamic-look instruction — cost if wrong: one extra field per plan.
Ruling: effect components written fresh; vendored Dryxio files are reference only — their API did not fit ShortProps — cost if wrong: less polish than theirs.
Task 4: complete (tests: pytest tests -> 43 passed; adds fx/looks.py). Ruling: effects hold at least 1.2s — a one-word effect would flash — cost if wrong: effect outlasts its word.
Task 5: complete (tests: pytest tests -> 50 passed; old-engine cuts identical on _e2e). Ruling: probe() now returns the upright size for rotated footage and so fixes the old engine's face anchor — it was anchoring off the face — cost if wrong: framing of rotated takes differs from past renders. Ruling: punch-in framing carried into remotion (held zoom clamped to 1.15) — plan omitted it, rules.md rule 3 — cost if wrong: more camera movement than wanted.
Task 6: complete (stills 3 and 44 characters inside frame; captions in safe zone).
Task 7: steps 1-4 and 6 complete. Step 5 (a real 4K take) and step 7 (Sydney's yes) wait for footage.
Final review: fresh reviewer, no Critical, 6 Important, 7 Minor.
Final: fixed effects across a moved or repeated hook — test_effects hook tests RED→GREEN. Ruling: words that become neighbours after a move count as one run — same as cut words — cost if wrong: an effect covers less speech than planned.
Final: fixed fallback not recorded — status "cutout" field, test_cutout_fallback_is_explained.
Final: fixed recut redoing the whole cut-out — per-source-frame reuse, tests RED→GREEN; recut of _e2e two reused 287/287.
Final: fixed rejection overwriting the earlier video — test_qc publish tests.
Final: fixed one failure stopping --all — tests/test_batch.py.
Final: fixed broken 
 example in CLAUDE.md.
Final: fixed (own finding) smoothing across jump cuts — test_smoothing_restarts_at_a_jump_cut.
Final: fixed (own finding) trail behind fast hands — test_smoothing_calms_shimmer_but_leaves_no_trail; checked on frames.
Final: Ruling: jitter_limit 0.2 -> 0.25 — real movement now counts in the score (0.154 on a 10s clip) — cost if wrong: a flickering cut-out is used instead of the fallback.
Final: Ruling: face floor 80 and jitter 0.25 are uncalibrated beyond one clip — kept — cost if wrong: false rejection or fallback on the first real take.
Final: Ruling: HDR phone footage not handled (old engine same) — film SDR — cost if wrong: grey picture.
Final: minor (deferred): resume reads choked alpha, small edge pop at the resume point (2/2)
Final: minor (deferred): --name splits status across two files (2/2)
Final: minor (deferred): no command to skip a missing asset or approve a video; effect "asset" unused (2/2)
Final: minor (deferred): long text effect and card can overlap at the top (3/3)
Final: minor (deferred): fonts load from Google, so a render needs internet (2/4)
Final: minor (deferred): effect without "first" raises KeyError (2/2)
Final: minor (deferred): no progress output during the cut-out (5/2)
