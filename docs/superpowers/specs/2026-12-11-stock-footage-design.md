# Stock footage in shorts: design

Date: 2026-12-11. Status: waiting for Sydney's approval.

## Intent

A short should show what is being said. Stock clips from Pexels and Pixabay fill the moments where
Sydney has no screenshot or recording, in layouts like the LuckLotter reference
(`WhatsApp Video 2026-12-11 at 3.49.08 PM.mp4`), while Sydney stays on screen.

## Goals

- The plan says what a line needs, and the factory searches both sites for it.
- Sydney sees the candidates and approves before anything is built.
- Three layouts, with Sydney visible in every one.

## Non-goals

- Shading and lighting (next design).
- The reference's paper cards and charts, the screen-recording layout of the 3.49.21 video, and
  the repo list in the Instagram post.
- Footage in the `ffmpeg` and `openfilm` engines. This is `--engine remotion` only. (`ffmpeg`
  stays the default engine until Sydney approves a first real `remotion` video.)

## Anti-goals

- A clip in a video that Sydney did not approve.
- Footage or captions covering Sydney's face.
- Generic filler: Sydney's own screenshots and recordings come first.

## Approaches

- **A (chosen by Sydney).** The factory searches, Sydney approves from one sheet. Needs two free
  API keys and one check per video.
- B. First search result goes straight in. No check, and wrong clips get through.
- C. Sydney downloads clips, the factory only does layout. No keys, all searching is manual.

## Layouts

```
 split             overlay             background
+-----------+     +-----------+       +-----------+
|  footage  |     | you       |       | you, full |
|           |     |   footage |       |           |
+-----------+     |           |       | +-------+ |
| you (crop)|     |       you |       | |footage| |
+-----------+     +-----------+       +-+-------+-+
```

- **split:** footage in the top half, Sydney in the bottom half, cropped around the face.
- **overlay:** footage fills the screen. Sydney's cut-out is clipped to a corner: bottom right, or
  alternating between top left and bottom right across the overlay moments.
- **background:** Sydney stays full screen and the footage is a card on top.

Claude proposes a layout per moment and Sydney changes any of them.

Calls made by Claude, to check:

- The corner cut-out is inset so the face clears the TikTok and Reels buttons.
- Captions move so they never sit on the cut-out or the face. In `split` they sit near the seam.
  They stay inside the 25% to 72% band.
- The background card sits below the chin.
- If the cut-out fails on a video, `overlay` shows a small cropped box in the same corner, with a
  warning.
- Stock clips are muted, cropped to fill their slot, and looped if shorter than the moment.
- Look: grey with a dot texture (as in the reference) by default, `natural` per video.

The `split` crop is a new exception to the never-crop rule, approved by Sydney on 2026-12-11.
CLAUDE.md records it when this is built.

## Plan format

```json
"footage": [{"first": 12, "last": 19, "query": "busy restaurant", "layout": "split"}]
```

Words are indices, as for effects. `corner` ("bottom-right", "top-left") overrides the rotation.
A footage moment counts as a change for the 10 s rule. The 3 s spacing rule does not apply
between two footage moments. Footage may not overlap a full-screen effect or a floating card.

## Fetch and approve

```
python footage.py "P/E" take1.mp4                search, download, make the sheet
python footage.py "P/E" take1.mp4 --pick 1b 2a   record Sydney's choices
```

- Up to 3 candidates per moment, portrait first. `footage.py` searches Pixabay through its API.
  Downloaded, never hotlinked.
- Pexels has no key yet, so it is searched in Sydney's Chrome during a chat, not by the script.
  Claude shows the candidates there, and only the chosen clip is downloaded, after Sydney's yes
  to that file (name, source, size). A bot check is never bypassed. `footage.py ... --add 2
  path/to/clip.mp4 --source URL` registers the file for moment 2. With a Pexels key later, the
  script searches Pexels too.
- The sheet is one picture, `work/footage/<stem>.jpg`, with a few frames of each candidate.
- Chosen clips are kept in `raw/footage/`. Source URL and creator of each are recorded in
  `work/footage/<stem>.json`.
- Keys: `PIXABAY_API_KEY` (and later `PEXELS_API_KEY`) in `.env` (not versioned). Sydney
  creates them. Never printed or logged. Without a key, the script says which site it skipped.
  Clips added by hand or through the browser work with no key.
- Search approach follows `app/services/material.py` of harry0703/MoneyPrinterTurbo (MIT).
- Both sites' licence and API terms are read before the code is written.

## States

One status type per footage moment, moved by one function, a test per move.

| State | Meaning |
|---|---|
| wanted | in the plan, nothing fetched |
| fetched | candidates downloaded, waiting for Sydney |
| approved | Sydney picked one |

Moves: wanted to fetched (search), fetched to approved (`--pick`, only on Sydney's choice),
wanted to approved (`--add`, a file Sydney chose),
fetched or approved to wanted (query changed, or none of the candidates will do).
A build with any moment not approved does not render: the video goes to `waiting_assets`.

## Done means

- Tests for the moves, the search (against recorded responses), the plan checks and each layout's
  geometry pass.
- A real clip built with all three layouts, a searched clip and an added clip, checked on frames and
  watched in motion.
- The export meets the CLAUDE.md specs.
