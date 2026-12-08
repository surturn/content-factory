# Lucklotter Ep1: Rough Cut Edit Plan (for Opus)

You are building the rough cut of a 40 second vertical ad for Lucklotter, an AI customer retention tool for barbershops and salons. This document is the full brief. Follow it as written. Where something is marked VERIFY, look at the actual frames before committing. Do not ask the owner questions unless you are blocked.

Owner rules that apply to everything you produce: no em dashes anywhere (on screen text, captions, file text, your report), no emojis, direct and short writing.

---

## 1. Concept in one paragraph

Problem, Agitation, Solution. A Nairobi barber (Brian) has a loyal regular (Otis) who has sat in the same chair every two weeks for a year. Otis quietly stops coming. Brian is too busy to notice. The viewer watches the empty chair, the time passing and the revenue silently leaking. Then Lucklotter flags the gap and sends one personal message, Otis reads it, grins and walks back in. The last frame mirrors the first. Psychology: lead with loss (people feel losing a regular more than they value winning a new one), make the pain visible and quantified, then give a fast, human way out.

## 2. Decisions already made

- Output is vertical 9:16, 1080x1920, 24 fps.
- The generated clips are landscape 1280x720. They are fitted into the vertical frame as reframed SQUARE crops in the middle of the canvas, with graphic bands above and below for text.
- Voice over is an AI voice. Captions are burned in.
- Macro craft shot (old F2) is dropped. F1 runs long and carries VO lines 1 and 2.
- F5B (row of empty chairs), F6 (phone tap) are MOTION GRAPHICS, not footage.
- F8 (golden hour bookend) reuses the F1 clip with a golden grade for now. It gets replaced by a fresh generation later if credits allow.

## 3. Source files

Raw folder: `C:\Users\semutryr\Desktop\Content\lucklotter\raw\Ep1`

All five are 1280x720, 24 fps, 7.917 s, H.264 with a generated audio track (MUTE and discard the audio on all of them).

| Shot | File | What it shows |
|---|---|---|
| F1 | `Man_draping_cape_on_man_b5bc1444.mp4` | Brian (olive linen shirt, leather apron, shaved head, beard) drapes a black cape over Otis (round glasses, beard) in an oxblood chair. Both laugh. Cream towel on the chair. Window light, sheer curtains. |
| F3 | `Sunlight_shifting_across_empty_room_7dfbb8d2.mp4` | Locked wide of the empty shop. Light goes from bright golden morning, through shafts, to dim, to cold blue dusk. Towel on the window-side chair. |
| F4 | `Hairdresser_trims_client's_hair_c9560a50.mp4` | Brian from behind cutting a seated client. Otis's empty chair with the towel is in the left background. |
| F5A | `Appointment_book_pages_turning_a95410d1.mp4` | Overhead on a walnut counter. Open leather appointment book with handwritten entries, pages flip, it ends on blank pages. Brass cash register at right. |
| F7 | `Man_walking_and_smiling_outside_469f04c8.mp4` | Otis on a sunlit Nairobi street looks at his phone, grins, laughs, then reaches for a glass door. Matatu reflection in the glass. |

Setup notes:
- Work on COPIES. Never modify the raw folder. Create the working folder `C:\Users\semutryr\Desktop\Content\lucklotter\edit\Ep1\` and put everything you make there.
- The F4 filename contains an apostrophe. Copy it to a safe name (for example `F4_trim.mp4`) before using it in any command, or quote the path correctly.
- Check that `ffmpeg` and `ffprobe` exist before starting. If something else is better installed (DaVinci Resolve, Premiere, CapCut scripting), say so in the report, but ffmpeg plus a script is acceptable.

## 3b. Output files

- `Lucklotter_Ep1_RoughCut_v1.mp4`: 1080x1920, 24 fps, H.264 High, yuv420p, about 12 to 16 Mbps, AAC 320 kbps stereo, exactly 40.0 s.
- `Lucklotter_Ep1_RoughCut_v1_nocaptions.mp4`: same without burned captions, for later re-timing.
- Motion graphics as separate clips in `edit\Ep1\graphics\` (F5B, F6, counter, end card), so the owner can reuse them.
- The VO as a standalone `VO_v1.wav`, the music/sfx stem if you made one, and the caption file as `captions_v1.srt`.
- Your project or script files so the edit can be rebuilt.

---

## 4. Canvas and layout

- Canvas 1080x1920. Background: near black walnut `#14100d` with very subtle film grain.
- Footage window: 1080x1080 at y=420 to y=1500 (centered). Each source crop is 720x720 taken from the 1280x720 frame, scaled 1.5x to 1080x1080 (Lanczos, then light sharpen, then grain to mask softness).
- Safe zones for essential text (platform UI covers the top edge and the bottom ~25%; these are approximate, so VERIFY against a safe zone template if you have one):
  - Zone A (top text): y 260 to 400.
  - Zone B (captions and lower text): y 1290 to 1420, sitting inside the lower part of the footage window over a soft gradient scrim.
  - Keep everything essential out of y > 1440 and y < 250. The bottom band (y 1500 to 1920) is for non essential brand texture only.
- Palette (film matched; if the owner provides a Lucklotter brand kit, it overrides these): walnut `#2b1d14`, brass `#b08d57`, cream `#f3e9d7`, oxblood `#6b1f1f`, near black `#14100d`.
- Type: display serif for headlines and numbers (Playfair Display or Cormorant Garamond), clean sans for UI and small labels (Inter). Cream text, subtle shadow. No neon, no SaaS gradients.

## 5. Timeline (40.0 s)

| Time | Shot | Source | Type |
|---|---|---|---|
| 0:00-0:09 | F1 | F1 clip | Footage |
| 0:09-0:16 | F3 | F3 clip | Footage |
| 0:16-0:21 | F4 | F4 clip | Footage |
| 0:21-0:25 | F5A | F5A clip | Footage |
| 0:25-0:27 | F5B | Built | Motion graphic |
| 0:27-0:32 | F6 | Built | Motion graphic (phone UI) |
| 0:32-0:36 | F7 | F7 clip | Footage |
| 0:36-0:40 | F8 | F1 clip, reused | Footage plus end card |

Total: 9 + 7 + 5 + 4 + 2 + 5 + 4 + 4 = 40 s.

---

## 6. Shot by shot

Crop coordinates below are starting estimates in source pixels (x offset of the 720 wide crop within the 1280 wide frame, full height). VERIFY each by looking at frames, and adjust so faces and key props are not cut off.

### F1 (0:00-0:09) The ritual, PROBLEM
- Use the whole clip (0.0 to 7.917 s). Fill 9.0 s by slowing to about 88 percent with frame blending. If it judders, instead play at 100 percent and hold the final frame for about 1.1 s with a very slow push-in.
- Crop: Brian is on the left (about x 190 to 560) and Otis on the right (about x 510 to 1100). They do not fit in one square. Do a slow digital pan: start the crop at about x=330 (Brian draping the cape) and ease to about x=480 (Otis laughing). VERIFY.
- Overlay (Zone A): hook text, 0.2 s to 3.0 s, fade in and out. Default: "Your best regular left 24 days ago. You didn't notice." Alternates to keep in the file for testing: "Nobody cancels. They just stop coming." and "KES 20,800 walked out of your shop. No one said a word."
- VO lines 1 and 2 (see section 8).

### F3 (0:09-0:16) Time passes, AGITATION
- Use the whole clip (7.917 s) sped up about 113 percent to land on 7.0 s, so it ends on the cold blue dusk.
- Crop: locked, about x=340. It should hold the towel chair (left) and the second chair, plus window light. VERIFY.
- Transition in: 6 frame cross dissolve from F1 (time passing).
- Overlay (Zone A): Day counter ticking from "Day 1" to "Day 24" in brass numerals, eased over the 7 s. No wall calendar.
- VO line 3.

### F4 (0:16-0:21) Brian does not see it, AGITATION
- Use about 5.0 s (try 1.0 to 6.0 s of the clip; choose the cleanest stretch). Hard cut in.
- Crop: animate a slow pan from Brian (about x=520) to the empty towel chair (about x=200) over the shot, and hold on the chair for the last 1.5 s. This replaces the weak focus pull. Subtle 3 percent push-in on the chair at the end is allowed.
- Overlay: small "Day 25" label in Zone A for the first 1.5 s.
- VO line 4. Brian must never be shown turning toward the chair.

### F5A (0:21-0:25) The number, AGITATION PEAK
- Use a 4.0 s window that begins on a page with visible entries and ends on blank pages (start near 1.5 s, end near 5.5 s; VERIFY the first frame shows entries and the last is blank). Adjust speed slightly if needed.
- Crop: about x=105 to center the book. VERIFY.
- Overlay: at 0:21.3 a small label "EXAMPLE" and below it "26 visits x KES 800 = KES 20,800 a year" in Zone A. It should land exactly as the VO says it. Use the multiplication sign if the font has it.
- Cut: dissolve on the blank page into F5B.
- VO line 5.

### F5B (0:25-0:27) He is only one, AGITATION (motion graphic)
- Dark walnut background, matching the canvas look. A single row of 8 minimal line icon barber chairs in brass, centered in the footage window.
- Chair 1 is Otis's (add a tiny folded towel notch on the armrest) and is already faded to a ghost at the start. Over 2 s the other chairs fade to ghost one at a time, left to right, with a soft ease.
- No new statistics. Optional tiny label "Example" bottom of the window.
- VO line 6 ("And he's only one.") sits here.

### F6 (0:27-0:32) Lucklotter flags the gap, SOLUTION (motion graphic, phone UI)
- Same canvas. A minimal phone card UI in the film palette (no real brand logos).
- 0.0 to 1.2 s: notification slides in. Label "Lucklotter". Title "Otis is past his usual rhythm". Subtext "24 days since last visit. Usual: every 14." A soft notification ping SFX at 0.3 s.
- 1.2 to 2.4 s: a suggested message preview line appears: "Hi Otis, your chair misses you..." (truncated).
- 2.4 to 3.4 s: a thumb tap ripple on a "Send" button.
- 3.4 to 5.0 s: "Sent to Otis" with a brass check mark. Hold clean.
- Small "Example data" tag in Zone A. All text in safe zones. All data consistent with the story (14 day rhythm, 24 days).
- VO line 7.

### F7 (0:32-0:36) Otis gets it and comes back, SOLUTION
- Use 4.0 s from about 2.4 to 6.4 s of the clip, running from the grin at the phone to his hand on the door. VERIFY.
- Crop: follow Otis, about x=60 to 100. VERIFY his face stays inside the square.
- Overlay: message bubble sliding in near his phone for about 1.5 s, in a generic messaging style: "Hi Otis, your chair misses you. 15% off this week, on us." Keep it in the safe zones. Dissolve it out as he grins.
- Shop bell SFX on the door touch.
- VO line 8.

### F8 (0:36-0:40) Bookend and end card
- Reuse the F1 clip, using its last 4 s (about 3.9 to 7.9 s: the laugh and settle), at the SAME crop framing as F1. If the two men do not both fit, use the F1 mid pan position (about x=420).
- Golden hour grade: push warmth, amber highlights, lift the sun feel, soft warm gradient overlay (screen blend, about 25 percent), mild bloom. It should read as the same room later in the day.
- End card from 0:38.0 to 0:40.0 over a darkened frame: Lucklotter wordmark, then "Your regulars are quietly leaving. Lucklotter brings them back." then "Book a demo, link in bio." All inside safe zones.
- Logo: use the real Lucklotter logo if provided. If not, typeset the wordmark "Lucklotter" in the display serif as a placeholder and flag it in your report.
- VO line 9.

---

## 7. Grade, finish and transitions

- One shared grade across all footage so the street (F7) matches the shop: gentle S curve, warm highlights, neutral shadows, about 10 percent vignette, fine film grain, mild halation on highlights. Do not over grade F3 (the dusk should stay cold and dark).
- Footage is 720p upscaled about 1.5x: Lanczos, light sharpen, then grain. Optional AI upscaling only if it is quick and clean.
- Transitions: mostly hard cuts for a film feel. Allowed exceptions: F1 to F3 cross dissolve (6 frames), F5A to F5B dissolve on the blank page.
- Do not edit faces or identities. Do not add extra people.

## 8. Voice over, captions and sound

VO is an AI voice. Direction: warm male voice, calm, unhurried, East African English if available, about 2.5 words per second. If `edge-tts` is available, a Kenyan English male voice (such as `en-KE-ChilembaNeural`) is a good first try; VERIFY with `edge-tts --list-voices`. Otherwise use the best neutral warm voice available and note it.

Lines and target windows (no em dashes):

| # | Time | Line |
|---|---|---|
| 1 | 0:00.3-0:04.8 | "Otis used to be like clockwork. Same chair, every two weeks." |
| 2 | 0:05.3-0:08.9 | "Good cut, great chat, see you in two weeks." |
| 3 | 0:09.6-0:14.0 | "Twenty-four days passed, and that chair stayed cold." |
| 4 | 0:16.2-0:20.2 | "Brian never sees it. He's too busy doing the work." |
| 5 | 0:21.2-0:23.8 | "Twenty-six visits a year. KES 20,800." |
| 6 | 0:25.0-0:26.6 | "And he's only one." |
| 7 | 0:27.2-0:30.8 | "Lucklotter spots the gap and sends the nudge." |
| 8 | 0:32.4-0:34.4 | "One message. One regular back." |
| 9 | 0:36.2-0:39.8 | "Chairs stay full. That's not luck. That's Lucklotter." |

- Captions: burned in, cream on a soft scrim, 2 lines max, Zone B, timed to the VO. Also export an SRT.
- Music: licensed or generated only (no streamed commercial tracks). Warm acoustic bed with a soft pulse. Drop it out at 0:21 (the number), bring it back at 0:27 (relief). Keep it well under the VO.
- SFX (subtle): room tone, page flip foley on F5A, notification ping on F6, shop bell on F7 door touch.
- Loudness: VO clear on a phone speaker, target about -14 LUFS integrated overall.
- Mute and discard the generated audio from the Flow clips.

## 9. Known issues and fallbacks

- Clips are landscape 720p. The square crop plan keeps it sharp enough; do not full bleed crop to 9:16 (too soft).
- F1 slowdown may judder. Fallback is the freeze hold described in F1.
- F5A first frames show cursive entries that may read as names. At the final size they are not legible. If any word is readable, soften it lightly.
- F7 has small street signage and background pedestrians. Acceptable. If any sign text is legible at 1080, blur it.
- The Brian forearm tattoo is not readable at this size. Do not reference it.
- F8 reuses F1 footage. Say so in the report so the owner knows to replace it later.

## 10. Replace later, when credits return

1. F8: a fresh 4 s golden hour generation (Flow, Frames mode, start frame is the F1 still edited to golden hour).
2. F6: live action Brian tapping his phone (Frames mode, 6 s) to add a human beat before the UI.
3. Optional macro craft shot (hot towel steam, cape snap) to restore the premium feel.

## 11. Acceptance checklist (do this before reporting)

- [ ] Output is exactly 40.0 s, 1080x1920, 24 fps, with audio.
- [ ] Extract frames at 0:01, 0:05, 0:12, 0:18, 0:23, 0:26, 0:29, 0:34, 0:38, 0:39.5 and LOOK at them.
- [ ] All essential text is inside Zone A or Zone B, and nothing important sits above y 250 or below y 1440.
- [ ] VO lines sync to the picture beats (number on F5A, ping on F6, bell on F7).
- [ ] No em dashes or emojis anywhere on screen, in captions or in the report.
- [ ] No invented statistics. The KES figure is labelled "Example".
- [ ] Faces are not cut off in any square crop.
- [ ] Raw folder is untouched.

## 12. Final report format

Keep it short: what you built, where the files are, anything you changed from this plan and why, anything you could not verify, and the list of things to replace later. Attach or point to the rough cut and the no captions version.
