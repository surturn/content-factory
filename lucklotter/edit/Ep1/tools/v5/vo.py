"""Story narration for Lucklotter Ep1 (v2): one continuous narrator, edge-tts en-US-AndrewMultilingualNeural.

Each paragraph is anchored to its shot and fills it: sentences are synthesised one by one and the
gaps between them are spread to fill the slot, so the voice flows without dead air. Spoken text
can differ from the caption text (numbers, brand spelling for the TTS).
The v1 fixed-line script is kept as tools/vo_v1_lines.py.

Output: audio/vo/narration.wav (40 s timeline), audio/vo/lines.json (caption cues).
Run from anywhere: python tools/vo.py
"""
import asyncio, json, os, re, subprocess
import numpy as np
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
VOICE = "en-US-AndrewMultilingualNeural"   # warm, confident storyteller; says the brand cleanly
SR = 48000
DUR = 48.0          # keep in step with tools/config.py DUR (40 + COLD + INS)
MIN_GAP, MAX_GAP, TAIL = 0.20, 0.60, 0.25

# (slot start, slot end, [(spoken, caption or None)])
STORY = [
    (0.25, 3.40, [   # cold open on the empty chair (v5)
        ("You'd notice if your best regular stopped coming.", None),
        ("Right?", None)]),
    (3.80, 12.40, [   # F1 the ritual
        ("Every other Saturday, Otis sat in the same chair at Brian's shop.", None),
        ("Same cut. Same jokes.", None),
        ("For a whole year, he was clockwork.", None)]),
    (12.80, 19.40, [  # F3 time passes
        ("Then one Saturday, he didn't come.", None),
        ("Nobody noticed.", None),
        ("Two weeks became three.", None),
        ("His chair went cold.", None)]),
    (19.70, 24.40, [  # F4 Brian does not see it
        ("Brian never saw it.", None),
        ("He was too busy doing the work, chair after chair.", None)]),
    (24.40, 29.50, [  # F4 empty chair into the book: the visits are counted
        ("Otis visited twenty-six times a year, spending eight hundred shillings each time.",
         "Otis visited 26 times a year, | spending KES 800 each time.")]),
    (29.50, 33.10, [  # F5A blank pages: the total
        ("That's twenty thousand, eight hundred shillings a year, gone.", "That's KES 20,800 a year, gone.")]),
    (33.20, 35.05, [  # F5B the empty chairs
        ("And Otis is only one.", None)]),
    (35.20, 39.90, [  # F6 Lucklotter flags the gap
        ("Lucklotter spotted the gap, and sent Otis a note in Brian's voice.",
         "Lucklotter spotted the gap, | and sent Otis a note in Brian's voice.")]),
    (40.20, 43.90, [  # F7 Otis comes back
        ("Brian didn't lift a finger.", None),
        ("Otis just walked back in.", None)]),
    (43.95, 47.90, [  # F8 bookend
        ("Regulars stay, revenue builds, and it still feels personal.", None)]),
]
os.makedirs("audio/vo", exist_ok=True)


async def synth(text, rate, path):
    for attempt in range(5):                      # the free service drops connections now and then
        try:
            c = edge_tts.Communicate(text, VOICE, rate=rate, pitch="+0Hz")
            with open(path, "wb") as f:
                async for ch in c.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
            return
        except edge_tts.exceptions.EdgeTTSException:
            if attempt == 4:
                raise
            await asyncio.sleep(2 * (attempt + 1))


def load_trim(src):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af",
                          "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                          "silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def clamp(x, a, b):
    return max(a, min(b, x))


def merge(cues):
    """Join short sentences of one paragraph into one caption cue (fits two lines, under 3.6 s)."""
    out = []
    for c in cues:
        if out and out[-1]["para"] == c["para"] and not c.get("split") \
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
    out = np.zeros(int(SR * DUR), np.float32)
    cues = []
    for p, (s0, s1, sents) in enumerate(STORY):
        slot = s1 - s0
        for pct in (-6, -3, 0, 3, 6):
            rate = f"{pct:+d}%"
            clips = []
            for i, (spoken, _) in enumerate(sents):
                await synth(spoken, rate, f"audio/vo/_p{p}_{i}.mp3")
                clips.append(load_trim(f"audio/vo/_p{p}_{i}.mp3"))
            speech = sum(len(c) for c in clips) / SR
            if speech + MIN_GAP * (len(sents) - 1) <= slot:
                break
        else:
            raise SystemExit(f"P{p + 1} does not fit its {slot:.2f} s slot even at {rate}: shorten the text")
        gap = MAX_GAP if len(sents) == 1 else clamp((slot - TAIL - speech) / (len(sents) - 1), MIN_GAP, MAX_GAP)
        t = s0
        for (spoken, cap), c in zip(sents, clips):
            i = int(round(t * SR))
            out[i:i + len(c)] += c[: len(out) - i]
            d = len(c) / SR
            parts = [x.strip() for x in (cap or spoken).split("|")]       # "|" splits a long caption
            tot, u = sum(len(x) for x in parts), t
            for x in parts:
                du = d * len(x) / tot
                cues.append({"start": round(u, 3), "end": round(u + du, 3), "caption": x, "para": p,
                             "split": len(parts) > 1})
                u += du
            t += d + gap
        print(f"P{p + 1} rate {rate} speech {speech:.2f}s slot {slot:.2f}s gap {gap:.2f}s ends {t - gap:.2f} (next slot {s1:.2f})")
    for f in os.listdir("audio/vo"):
        if f.startswith("_p"):
            os.remove(f"audio/vo/{f}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                    "-ac", "2", "-c:a", "pcm_s24le", "audio/vo/narration.wav"], input=out.tobytes(), check=True)
    json.dump({"wav": "audio/vo/narration.wav", "cues": merge(cues)}, open("audio/vo/lines.json", "w"), indent=1)


asyncio.run(main())
