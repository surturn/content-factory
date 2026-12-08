"""Story narration for Lucklotter Ep1 (v6, v7): voice first, picture follows.

v7 (2026-12-07): Sydney found the parts after the hook too slow, so every tone after the hook
is about 20 wpm faster, pauses are 30% shorter and shots may tighten further. v6 is in tools/v6/.

v5 squeezed each paragraph into its shot by changing the speaking rate. v6 turns that round:
every line is spoken in the tone it needs (TONES below) with designed pauses, and the picture
is stretched or tightened around the voice. The timing change is written to audio/vo/warp.json;
tools/config.py reads it, so build.py and audio.py move the footage, overlays and SFX with it.
The v5 script is kept in tools/v5/.

Delivery map, from public-speaking and prosody research (2026-12-07 notes, see TONES):
  * Charisma tracks a higher peak pitch, a wider pitch range, a brisker rate and short phrases
    with short pauses (Niebuhr and colleagues). So the hook is the brightest, fastest line.
  * Louder and varied volume reads as confidence, and confidence is what persuades
    (Van Zant and Berger, Wharton, 2019). So volume moves with the story, it is not flat.
  * Speech rate helps only up to a point (Springer 2024, curvilinear): fast for the hook, slower
    and lower for the problem and the numbers, so the figures land.
  * Pauses of up to 2 s add emphasis; long or frequent ones sound unsure. Pauses here are
    0.15 to 0.65 s, longest after a tension line and before the payoff word ("gone").
  * Ad hooks: first words are the hook, a short beat after the tension phrase, a controlled
    rise in tone before the promise (the turn to Lucklotter).

Output: audio/vo/narration.wav, audio/vo/lines.json (caption cues, film time),
        audio/vo/warp.json (v5 time <-> v6 film time knots).
Run from anywhere: python tools/vo.py
"""
import asyncio, json, os, subprocess
import numpy as np
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
VOICE = "en-US-AndrewMultilingualNeural"   # warm, confident storyteller; says the brand cleanly
SR = 48000
DUR_V5 = 48.0        # v5 film length; the slot anchors below are v5 film times
TAIL = 0.22          # breath after a paragraph before the next one may start
END_HOLD = 1.20      # end card holds this long after the last word
MIN_FIT = 0.78       # a shot may tighten to 78% of its v5 length (footage plays at most 1.28x)
PAUSE_SCALE = 0.70   # v7: Sydney found v6 slow after the hook; every designed pause is cut by 30%

# Tone presets. wpm: target speaking rate (the edge-tts rate is calibrated per tone on its longest line); pitch: Hz on a ~110 Hz male voice (+11 Hz is about +10%); vol: edge-tts volume (%).
# Reference points: conversation runs 125-150 wpm; about 210 wpm (3.5 words a second) tested "just right"
# for attention (Benki et al.); the neural voice reads at about 190 wpm by default.
TONES = {
    "hook":    dict(wpm=205, pitch=+12, vol=+10),   # bright, quick, high peak pitch: grab attention
    "tag":     dict(wpm=None, pitch=+22, vol=+10),  # "Right?": question lift, the highest note in the ad
    "story":   dict(wpm=188, pitch=+2,  vol=+0),    # warm, conversational
    "tension": dict(wpm=168, pitch=-6,  vol=-8),    # slower, lower, quieter: something is wrong
    "numbers": dict(wpm=162, pitch=-3,  vol=+0),    # deliberate, every figure lands
    "punch":   dict(wpm=None, pitch=-9, vol=+0, rate=-6),   # one heavy word after a beat ("gone.")
    "turn":    dict(wpm=None, pitch=+7, vol=+6, rate=0),  # the lift; rate fixed at +0%: faster, Whisper hears "Lucklotters spotted"
    "relief":  dict(wpm=182, pitch=+4,  vol=+2),    # warm, easy
    "close":   dict(wpm=158, pitch=+1,  vol=+4),    # settled, confident, falling ending
}

# (v5 slot start, [(spoken, caption or None, tone, pause after in s)])
STORY = [
    (0.25, [   # cold open on the empty chair
        ("You'd notice if your best regular stopped coming.", None, "hook", 0.35),
        ("Right?", None, "tag", 0)]),
    (3.80, [   # F1 the ritual
        ("Every other Saturday, Otis sat in the same chair at Brian's shop.", None, "story", 0.30),
        ("Same cut. Same jokes.", None, "story", 0.35),
        ("For a whole year, he was clockwork.", None, "story", 0)]),
    (12.80, [  # F3 time passes
        ("Then one Saturday, he didn't come.", None, "tension", 0.55),
        ("Nobody noticed.", None, "tension", 0.65),
        ("Two weeks became three.", None, "tension", 0.45),
        ("His chair went cold.", None, "tension", 0)]),
    (19.70, [  # F4 Brian does not see it
        ("Brian never saw it.", None, "tension", 0.35),
        ("He was too busy doing the work, chair after chair.", None, "story", 0)]),
    (24.40, [  # F4 empty chair into the book: the visits are counted
        ("Otis visited twenty-six times a year,", "Otis visited 26 times a year,", "numbers", 0.15),
        ("spending eight hundred shillings each time.", "spending KES 800 each time.", "numbers", 0)]),
    (29.50, [  # F5A blank pages: the total, then the payoff word
        ("That's twenty thousand, eight hundred shillings a year,", "That's KES 20,800 a year,", "numbers", 0.45),
        ("gone.", "gone.", "punch", 0)]),
    (33.20, [  # F5B the empty chairs
        ("And Otis is only one.", None, "tension", 0)]),
    (35.20, [  # F6 Lucklotter flags the gap: one sentence so the brand keeps its clean read
        ("Lucklotter spotted the gap, and sent Otis a note in Brian's voice.",
         "Lucklotter spotted the gap, | and sent Otis a note in Brian's voice.", "turn", 0)]),
    (40.20, [  # F7 Otis comes back
        ("Brian didn't lift a finger.", None, "relief", 0.35),
        ("Otis just walked back in.", None, "relief", 0)]),
    (43.95, [  # F8 bookend, rule of three in short phrases
        ("Regulars... stay.", "Regulars stay.", "close", 0.22),   # the beat keeps the plural "s" (Whisper heard "regular stay")
        ("Revenue builds.", None, "close", 0.28),
        ("And it still feels personal.", None, "close", 0)]),
]
os.makedirs("audio/vo", exist_ok=True)


async def synth(text, tone, path, rate):
    p = TONES[tone]
    for attempt in range(5):                      # the free service drops connections now and then
        try:
            c = edge_tts.Communicate(text, VOICE, rate=f"{rate:+d}%", pitch=f"{p['pitch']:+d}Hz",
                                     volume=f"{p['vol']:+d}%")
            with open(path, "wb") as f:
                async for ch in c.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
            return
        except edge_tts.exceptions.EdgeTTSException:
            if attempt == 4:
                raise
            await asyncio.sleep(2 * (attempt + 1))


async def calibrate():
    """One rate per tone, measured on that tone's longest line, so short lines are not distorted
    by phrase-final lengthening. One measuring pass, then up to two corrections."""
    rates = {}
    for tone, p in TONES.items():
        lines = [x[0] for _, ss in STORY for x in ss if x[2] == tone]
        rate = p.get("rate", 0)
        if p["wpm"] and lines:
            text = max(lines, key=lambda x: len(x.split()))
            n = len(text.split())
            for _ in range(3):
                await synth(text, tone, "audio/vo/_cal.mp3", rate)
                wpm = 60 * n / (len(load_trim("audio/vo/_cal.mp3")) / SR)
                if abs(wpm - p["wpm"]) / p["wpm"] < 0.03:
                    break
                rate = int(round(max(-25, min(25, (100 + rate) * p["wpm"] / wpm - 100))))
            os.remove("audio/vo/_cal.mp3")
        rates[tone] = rate
    return rates


def load_trim(src):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af",
                          "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                          "silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def merge(cues):
    """Join short sentences of one paragraph into one caption cue (fits two lines, under 3.6 s)."""
    out = []
    for c in cues:
        if out and out[-1]["para"] == c["para"] and not c.get("split") and not out[-1].get("split") \
                and len(out[-1]["caption"]) + len(c["caption"]) <= 52 \
                and c["end"] - out[-1]["start"] <= 3.6:
            out[-1]["caption"] += " " + c["caption"]
            out[-1]["end"] = c["end"]
        else:
            out.append(dict(c))
    for k, c in enumerate(out, 1):
        c["n"] = k
    return out


async def main():
    rates = await calibrate()
    print("tone rates:", ", ".join(f"{k} {v:+d}%" for k, v in rates.items()))
    paras = []
    for p, (a, sents) in enumerate(STORY):
        clips = []
        for i, (spoken, _, tone, _) in enumerate(sents):
            await synth(spoken, tone, f"audio/vo/_p{p}_{i}.mp3", rates[tone])
            c = load_trim(f"audio/vo/_p{p}_{i}.mp3")
            clips.append(c)
            rate = rates[tone]
            print(f"   {tone:8s} rate {rate:+4d}%  {60 * len(spoken.split()) / (len(c) / SR):4.0f} wpm  {spoken}")
        paras.append(clips)

    # Picture follows the voice: each v5 slot (anchor to next anchor) becomes as long as its paragraph needs.
    anchors = [a for a, _ in STORY] + [DUR_V5]
    knots = [(0.0, 0.0), (anchors[0], anchors[0])]
    new_t = anchors[0]
    starts = []
    for p, ((a, sents), clips) in enumerate(zip(STORY, paras)):
        speech = sum(len(c) for c in clips) / SR
        pauses = PAUSE_SCALE * sum(s[3] for s in sents[:-1])
        need = speech + pauses + (END_HOLD if p == len(STORY) - 1 else TAIL)
        old = anchors[p + 1] - a
        new = max(need, MIN_FIT * old)
        starts.append(new_t)
        words = sum(len(s[0].split()) for s in sents)
        print(f"P{p + 1:<2} {sents[0][2]:8s} speech {speech:5.2f}s  {60 * words / speech:5.0f} wpm  "
              f"slot v5 {old:5.2f}s -> v6 {new:5.2f}s  (x{new / old:.2f})")
        new_t += new
        knots.append((anchors[p + 1], round(new_t, 4)))
    dur = round(new_t, 3)

    out = np.zeros(int(SR * dur) + SR, np.float32)
    cues = []
    for p, ((a, sents), clips) in enumerate(zip(STORY, paras)):
        t = starts[p]
        for (spoken, cap, tone, pause), c in zip(sents, clips):
            i = int(round(t * SR))
            out[i:i + len(c)] += c
            d = len(c) / SR
            parts = [x.strip() for x in (cap or spoken).split("|")]       # "|" splits a long caption
            tot, u = sum(len(x) for x in parts), t
            for x in parts:
                du = d * len(x) / tot
                cues.append({"start": round(u, 3), "end": round(u + du, 3), "caption": x, "para": p,
                             "tone": tone, "split": len(parts) > 1})
                u += du
            t += d + PAUSE_SCALE * pause
    out = out[: int(SR * dur)]
    for f in os.listdir("audio/vo"):
        if f.startswith("_p"):
            os.remove(f"audio/vo/{f}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                    "-ac", "2", "-c:a", "pcm_s24le", "audio/vo/narration.wav"], input=out.tobytes(), check=True)
    json.dump({"wav": "audio/vo/narration.wav", "cues": merge(cues)}, open("audio/vo/lines.json", "w"), indent=1)
    json.dump({"dur": dur, "dur_v5": DUR_V5, "knots": knots}, open("audio/vo/warp.json", "w"), indent=1)
    print(f"v6 length {dur:.2f} s (v5 {DUR_V5:.1f} s)")


asyncio.run(main())
