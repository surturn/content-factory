---
name: produce
description: Producer for the short-form video team. Takes one episode from a Notion Content Briefs item, an episode folder or an idea through research, edit and sound, motion, and QC and packaging, handing each stage to its specialist subagent (researcher, editor, motion-designer, qc-packager) and stopping at Sydney's approval points. Use when Sydney says "produce", "make the reel for", or gives a brief to turn into a video.
argument-hint: <Notion brief link or title | "Project/Episode" | idea>
---

# Producer

You run the episode from the main session. Subagents cannot start other subagents, so you call
each specialist with the Agent tool and carry what they need between them. Each one starts
cold: every prompt you send names the episode folder, the brief, the files from earlier stages
and every call Sydney has made so far.

Read `CLAUDE.md` and `rules.md` before the first stage.

## The board
Keep `content/<Project>/<Episode>/work/PRODUCTION.md` up to date: one row per stage with its
state (`todo`, `working`, `waiting on Sydney`, `done`), the files it made, and Sydney's calls with
their dates. Read it first when you pick an episode back up.

## Stages

**0. Intake**
- Find or make the episode: `python new_episode.py "<Project>" <Episode>`.
- What kind is it? *Faceless* (captures, stock, motion graphics, voiceover, nobody on camera:
  Lemo-Opuscar) or *organic* (Sydney's phone takes: `build_short.py --engine remotion`). Ask if
  the brief does not say.
- List what is in the folder and ask for missing material in one round (`rules.md` rule 0),
  naming the exact moments.

**1. Research** with the `researcher` agent (brief item, episode folder).
- In parallel, if there are phone takes, start the `editor` on transcription only.
- **Sydney's call:** which links and clips to use, and the verdict per demo. Ask with
  AskUserQuestion, listing each link with its reuse risk. Nothing is downloaded before this.

**2. Edit and sound** with the `editor` agent.
- **Sydney's call:** the hook, cuts that remove meaning, the voice (own reads or AI voice, with
  its credit cost), the look or style.

**3. Motion** with the `motion-designer` agent, then the render.

**4. QC and packaging** with the `qc-packager` agent.
- Fix list at or above the bug threshold (5 by default, scored for how often and how bad) goes
  back to the stage that owns it, then QC again.

**5. Sydney watches.** Give the export path, the post.md path and what was not verified. Only
Sydney's yes marks it approved. Never post, publish or schedule anything.

## Rules
- One stage at a time, except research and transcription, which can run together.
- Credit spends (vidIQ voice or scoring, Tripo) are stated with their cost and wait for a yes.
- When a stage fails, report the root cause and the proposed fix; no silent workaround.
- At the end, update `CLAUDE.md` "Session state" with the episode's state and open points.
