# Episode 3: verified clip map

Verified 2026-11-29 against word-level transcripts (faster-whisper large-v3-turbo, with the
small model as a cross-check; both in `transcripts/`) and file metadata.

How the original names were matched: on these Samsung files `creation_time` is the moment the
recording stopped, in UTC. Start time = creation_time minus duration, plus 3 h (Nairobi). That
start time is the `20261129_HHMMSS` name used in the original map.

## Crosswalk

| Original name (start) | Current file | Map guess | Verified role | Evidence (what is said) | Match |
|---|---|---|---|---|---|
| 170334 (7.9 s) | `Part 1/Hook_plain.mp4` | Part 1 hook take | Part 1 hook, take A (empty hands) | "The future is AI-powered, but unfortunately your wallet is not." | Yes |
| 170347 (8.0 s) | `Part 1/hook_snap.mp4` | Part 1 hook take (snap) | Part 1 hook, snap take | Same line. Snap transient at 1.715 s, on "AI-powered". | Yes |
| 170435 (7.1 s) | `Part 1/hook_phonehand.mp4` | Part 1 hook take B (S10) | Part 1 hook, take B (S10 in hand) | Same line. | Yes |
| 170549 (10.2 s) | `Part 1/series-intro.mp4` | Part 1 series intro | Part 1 intro | "I'm Sydney and this is Making AI Personal, Not Boring. Today, how AI is making your next device cost more." | Yes (adds "and this is") |
| 171644 (82.5 s) | `Part 1/voice_over.mp4` | Part 1 voiceover, 12 lines | Part 1 voiceover, all 12 lines, one take each | See the report. Starts mid-word: "This S10" is cut off. | Yes |
| 173331 (8.5 s) | `part 2/hook.mp4` | Part 2 hook | Part 2 hook | "Everyone asks, why don't they just build more RAM factories? The answer isn't what you want to hear." | Yes |
| 173414 (5.9 s) | `part 2/series_intro.mp4` | Part 2 bumper or hook retake | Part 2 bumper | "I'm Sydney and this is Making AI Personal, Not Boring, Part 2." | Yes (adds "I'm Sydney and this is") |
| 173910 (69.2 s) | `part 2/voice_over.mp4` | Part 2 voiceover, 5 or 6 lines | Part 2 voiceover lines 1 to 5 | Lines 1 to 5, then two mumbled words and an aside at the end. | Yes |
| 174025 (13.0 s) | `part 2/voice_over(optional).mp4` | **Part 2 outro** | **Part 2 voiceover line 6 (optional)** | "The next generation is booked too. SK Hynix says it has finalized its 2027 HBM volumes and prices with major customers." | **Map was wrong** |
| 174459 (8.0 s) | `part 3/series_intro.mp4` | **Part 3 hook** | **Part 3 bumper** | "I'm Sydney and this is Making AI Personal, Not Boring. Part 3, The Memory Saga." | **Map was wrong** |
| 180019 (91.7 s) | `part 3/voice_over.mp4` | Part 3 voiceover, 6 to 8 lines | Part 3 voiceover, lines 1 to 8 | Line 2 is missing its last sentence. | Mostly |
| 180601 (14.3 s) | `part 3/outro.mp4` | Part 3 outro | Part 3 outro | Starts mid-sentence: "If your" is cut off. Missing "in your budget". | Partly, see below |
| 181331 (16.4 s) | `part 2/outro.mp4` | **Part 1 outro pickup** | **Part 2 outro** | "Money can buy a factory. It can't buy the years that it takes to finish one. Part 3 is what this means for your next upgrade. Comment down below the device you're keeping in your pocket." | **Map was wrong** |
| new, 185204 (8.0 s) | `Part 1/outro.mp4` | not in map | Part 1 outro (new recording) | "Comment how close your guess was. They are spending record money, so why can't money fix this? That's Part 2." | Yes, see below |
| new, 190217 (7.0 s) | `part 3/hook.mp4` | not in map | Part 3 hook (new recording) | "Same story, same phone, higher prices. This is the final Part 3." | Off-script, see below |
| Screen recording 131230 | `Part 1/Screen_Recording_..._Settings.mp4` | S10 settings path | Not used | Privacy: the About phone page is in the first 12 s. The Device care recording covers line 1 on its own. | n/a |
| Screen recording 131248 | `Part 1/Screen_Recording_..._Device care.mp4` | S10 RAM screen | Part 1 line 1 | Memory 64% used, 5.2 GB / 8 GB, as the map says. | Yes |

## The two new recordings

**`Part 1/outro.mp4` says the scripted outro.** Every word matches except "They're" spoken as
"They are". "That's Part 2" is there. The spoken follow prompt is not: the script says "Then a
follow prompt", and it needs an on-screen end card. Shot in the grey tee, so the Part 1 shirt
mismatch (known issue 1) is gone. It is framed tighter than the hook and intro (see the report).
It is tagged 120 fps but plays at a real average of 29.9 fps; the proxy and the draft are 30 fps.

**`part 3/hook.mp4` is none of the variants as written.** It says "Same story, same phone, higher
prices. This is the final Part 3." It is closest to **variant C** ("Same phone, higher price.
Here's what that looks like inside a spec sheet."). It keeps the "same phone, higher price" idea
but drops the spec sheet payoff and adds "This is the final Part 3". It is not A or B.

## Other mismatches against the script

- **Part 2 outro CTA is off-script.** Script: "Comment the year of the phone in your pocket."
  Recorded: "Comment down below the device you're keeping in your pocket." That is close to the
  Part 3 CTA ("the device you're keeping alive"), so the two parts end almost the same way.
- **Part 3 outro.** Starts mid-sentence: the opening "If your" is cut off, so the first audible
  words are "Laptop or phone still works". The script has "phone or laptop". It also says "put
  higher memory costs now" with no "in your budget", so the sentence does not make sense.
- **Part 2 and Part 3 bumpers** add "I'm Sydney and this is". Kept: it reads naturally and
  introduces you to viewers who land on Part 2 or 3 first. Part 3 adds the subtitle "The Memory
  Saga", which is not in the script.
- **Part 1 hook**: "your wallet is not" for "your wallet isn't". Fine.
- Voiceover differences, line by line, are in `ep3-edit-report.md`.
