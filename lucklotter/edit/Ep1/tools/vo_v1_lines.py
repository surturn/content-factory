"""Generate VO lines with edge-tts (en-KE-ChilembaNeural), fit each to its window, save word timings.
Output: audio/vo/L<n>.wav, audio/vo/lines.json. Run from edit/Ep1."""
import asyncio, json, subprocess, os, re, edge_tts
VOICE = "en-KE-ChilembaNeural"
# (n, start, window_end, caption text, spoken text)
LINES = [
 (1, 0.3, 4.8, "Otis used to be like clockwork. Same chair, every two weeks.", None),
 (2, 5.3, 8.9, "Good cut, great chat, see you in two weeks.", None),
 (3, 9.6, 14.0, "Twenty-four days passed, and that chair stayed cold.", None),
 (4, 16.2, 20.2, "Brian never sees it. He's too busy doing the work.", None),
 (5, 21.2, 24.8, "Twenty-six visits a year. KES 20,800.", "Twenty-six visits a year. Twenty thousand, eight hundred shillings."),
 (6, 25.0, 26.6, "And he's only one.", None),
 (7, 27.2, 30.8, "Lucklotter spots the gap and sends the nudge.", "Luck Lotter spots the gap, and sends the nudge."),
 (8, 32.4, 35.3, "One message. One regular back.", None),
 (9, 36.2, 39.85, "Chairs stay full. That's not luck. That's Lucklotter.", "Chairs stay full. That's not luck. That's Luck Lotter."),
]
os.makedirs("audio/vo", exist_ok=True)

async def synth(text, rate, path):
    c = edge_tts.Communicate(text, VOICE, rate=rate, pitch="-4Hz", boundary="WordBoundary")
    words = []
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"w": ch["text"], "s": ch["offset"]/1e7, "e": (ch["offset"]+ch["duration"])/1e7})
    return words

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode())

GAP = 0.22  # seconds between sentences inside one line

def trim(src, dst):
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af",
        "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
        "-ar","48000","-ac","2",dst], check=True)

async def build_line(n, text, rate):
    sents = [x.strip() for x in re.split(r"(?<=[.])\s+", text) if x.strip()]
    parts, words, t = [], [], 0.0
    for i, st in enumerate(sents):
        w = await synth(st, rate, f"audio/vo/L{n}_{i}.mp3")
        trim(f"audio/vo/L{n}_{i}.mp3", f"audio/vo/L{n}_{i}.wav")
        d = dur(f"audio/vo/L{n}_{i}.wav")
        lead = w[0]["s"] if w else 0
        for x in w: x["s"] += t - lead; x["e"] += t - lead
        words += w; parts.append(f"audio/vo/L{n}_{i}.wav"); t += d + GAP
    # concat with gaps
    inputs, fl = [], ""
    for i, pth in enumerate(parts):
        inputs += ["-i", pth]
        fl += f"[{i}]apad=pad_dur={GAP if i < len(parts)-1 else 0}[a{i}];"
    fl += "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[o]"
    subprocess.run(["ffmpeg","-v","error","-y",*inputs,"-filter_complex",fl,"-map","[o]","-ar","48000","-ac","2",f"audio/vo/L{n}.wav"], check=True)
    for f in os.listdir("audio/vo"):
        if re.match(rf"L{n}_\d+\.(mp3|wav)$", f): os.remove(f"audio/vo/{f}")
    return words, dur(f"audio/vo/L{n}.wav")

async def main():
    out = []
    for n, s, e, cap, spoken in LINES:
        win = e - s
        for pct in (-6, -3, 0, 3, 6, 9, 12):
            rate = f"{pct:+d}%"
            words, d = await build_line(n, spoken or cap, rate)
            if d <= win: break
        out.append({"n": n, "start": s, "end": round(s+d, 3), "window_end": e, "rate": rate, "dur": round(d,3), "caption": cap, "words": words})
        print(f"L{n} rate {rate} dur {d:.2f}s window {win:.2f}s  {s:.2f}-{s+d:.2f}")
    json.dump(out, open("audio/vo/lines.json","w"), indent=1)
asyncio.run(main())
