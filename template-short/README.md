# template-short

OpenFilm master template for 1080x1920, 30 fps shorts. `build_short.py` clones
it into the episode's `work/projects/<name>/` for every video.

- `film.html`: the stage (`width=1080, height=1920`) and the shared CSS.
  Its `<head>` is copied into every project, so restyle hooks here once:
  - `.cut-punch`: cut hook, a 0.18 s punch-in on every jump cut after the first.
  - `.fx` + `.fx-screen` / `.fx-cutaway`: b-roll hook, artifact loops snap in,
    fade out over their last 0.2 s, blended with `mix-blend-mode: screen` or shown
    opaque as a cutaway.
  - `.insert`: Lemo-Opuscar / WebGL inserts (under 6 s).
  The `<body>` here is only a demo; projects get generated tracks.
- `captions.vtt`: the caption look (STYLE block: font, stroke, pop-in, `:future`
  dimming, `.em` highlight). Projects reuse the STYLE block with their own cues.
  Every cue sits in the safe zone: `line:72%,end position:50%,center size:80% align:center`.
- `template.json`: every number the builder uses (specs, export flags, cut
  thresholds, b-roll cadence and blend modes, ducking, caption safe zone, hook names).
- `assets/broll/`: hardlinks to `../broll-library/`. Refresh with
  `python build_short.py --link-template`.

Preview: `cd template-short; npx -y openfilm@latest open .`
