# Lighting and shading: warm look and mood moments

2026-12-11. Status: waiting for Sydney's approval.

## Intent

Colour should carry the story. Videos can have a warm, shaded look like the reference
(WhatsApp video 3.49.02 PM: warm tone, dark corners, face brighter than the room), and the
picture can turn gloomy while Sydney delivers bad news.

## Goals

- A `warm` look: warm film tone, dimmed room, dark corners, speaker brighter than the room.
- Mood moments timed to words. The first mood is `gloomy`: a darkening film fades in, colour
  turns colder and flatter, the edges close in, then it all fades back.
- Claude proposes looks and moods when reviewing the plan. Sydney approves them.

## Non-goals

- Faked relighting (a shadow side painted onto the face). A real side lamp does that.
- The `ffmpeg` and `openfilm` engines. This is `--engine remotion` only.
- More moods than `gloomy`, and film grain or halation. Later, if wanted.

## Anti-goals

- A face that cannot be read in a gloomy moment.
- Captions, text or cards that get tinted or darkened.

## Approaches

- **A (chosen).** Grade inside Remotion, one setting set per mood. It can treat the room and
  the speaker differently and can fade on any frame. Needs a Remotion upgrade.
- B. LUT files applied by `ffmpeg` before layering. No upgrade, but the whole picture is
  treated the same and fading a mood is awkward.

## Where each repository fits

| Repository | Licence | Used for |
|---|---|---|
| `remotion-dev/skills` | none stated, guidance only | How to use `colorCorrection()` and `lut()`. The code comes from the `@remotion/effects` package (Remotion licence). |
| `kurbaitaev/ghost-editor` | MIT | The warm base: its Kodak Portra 400 film look, generated once as a `.cube` file with Spectral Film LUT (MIT) and kept in `vendor/`. |
| `heygen-com/hyperframes` | Apache-2.0 | Starting numbers for the vignette and the grade presets. |
| `kajisho5/ffmpeg-skill` | MIT | HDR phone footage: tone map it to normal (SDR) colour before grading. The factory does not handle HDR today. |

Every borrowed file or number set is recorded in `vendor/REGISTRY.md`.

## Design

**Look.** `warm` joins `natural`, `soft`, `studio` and `solid` in `fx.looks`. It is chosen per
video like the others: there is still no default.

**Mood moments** in the plan, with the same word indices and `occurrence` as effects:

```
"moods": [{"first": 12, "last": 19, "name": "gloomy"}]
```

- A mood covers the whole picture: speaker, room and stock footage (my recommendation, to be
  confirmed by approving this design).
- It fades in and out over 0.4 s.
- It may run over an effect or a footage moment. Two moods may not overlap.
- It does not count towards the "something changes every 10 s" rule.
- Moods are fixed plan entries with no stages, so no new state machine.

**Face check.** The build rejects a face darker than 80. Inside a mood the floor is 55 (to be
tuned on a real take), so a gloomy moment passes but an unreadable face does not.

**Remotion upgrade.** `lut()` needs 4.0.526 or newer and the project is on 4.0.517. All
Remotion packages move to one newer version. The effects need WebGL, so renders pass
`--gl=angle`.

**Without a cut-out** the grade applies to the whole frame: the room cannot be dimmed
separately, and the build says so.

## Risks

- WebGL in a headless render on this PC is untested. If it fails, the LUT is applied by
  `ffmpeg` to the base video and cut-out frames, and moods use CSS filters. Sydney is told.
- The upgrade could change existing effects. All 15 are rendered again and checked.
- Generating the LUT needs a one-off Python environment. If it will not install on Windows,
  a ready grade from `@remotion/luts` stands in, and Sydney is told.
- No HDR clip is on hand. The tone map is tested on a made one until Sydney films one.

## Done means

- Tests pass.
- Stills of the same take in `natural`, `warm` and `gloomy` are shown to Sydney.
- A real video with one gloomy moment is rendered and watched in motion by Sydney.
