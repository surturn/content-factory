"""Ep3 steps 3 to 7: build one draft reel from cuts/partN_edit.json.

Usage: python tools/assemble.py 1        (or 2, 3)

Edit file (written by hand after reading the transcripts):
{
  "part": 1,
  "segments": [
    {"id": "hook", "kind": "oncam", "clip": "part_1__hook_snap", "in": 0.1, "out": 4.9,
     "zoom": [[1.70, 1.12]],                 # source time from which a punch-in applies (max 1.15)
     "remove": [[2.1, 2.4]],                 # optional inner ranges to drop (breaths, false starts)
     "text": "The future is AI-powered, ..."},
    {"id": "L01", "kind": "vo", "clip": "part_1__voice_over", "in": 0.0, "out": 5.6,
     "visual": [{"type": "screen", "until_word": 3}, {"type": "card", "note": "..."}],
     "text": "..."}
  ]
}
Originals are never touched: video comes from proxies/, audio from audio/ (WAV
copies), outputs go to cuts/ and the episode's exports/.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from cards import make_card  # noqa: E402

EP3 = Path(__file__).resolve().parent.parent
import os
TRANS = EP3 / os.environ.get("EP3_TRANSCRIPTS", "ep3-transcripts")
FPS = 30
FADE = 6 / FPS                     # 6-frame audio fades on on-camera pieces
VO_GAP = 0.25                      # dead air between voiceover lines
MAX_ZOOM = 1.15                    # Sydney's punch-in limit
CAP_FONT = r"C:\Windows\Fonts\ariblk.ttf"
CAP_SIZE = 74
CAP_MAX_W = 860                    # 80% of 1080
LOW_Y = 1180                       # caption centre below the chin (plate ends about 1245, above the bottom third at 1280)
VOICE_CHAIN = ("highpass=f=80,afftdn=nf=-25,equalizer=f=250:t=q:w=1:g=-2,"
               "equalizer=f=3500:t=q:w=1.2:g=2.5,acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=2,"
               "deesser=i=0.4")
DEVICE_CARE = EP3.parent / "Part 1" / "Screen_Recording_20261129_131248_Device care.mp4"
DC_WINDOW = (2.2, 6.0)             # Device care: settled screen, before the toggle and scroll
DC_CROP = (0, 1010, 720, 180)      # x, y, w, h: the Memory block (heading, 64% used, 5.2 GB / 8 GB, bar)


PLAN_ONLY = False          # --plan: compute timings, write cuts/partN_beats.json, render nothing
MG_DIR = EP3 / os.environ.get("EP3_MG", "ep3-wb") / "out"   # Lemo-Opuscar inserts, one mp4 per beat: ep3-wb (whiteboard, default) or ep3-mg (keynote)


def ff(*args):
    if PLAN_ONLY:
        return
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-y", *map(str, args)], check=True)


def snap(t):
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- audio helpers
class Wav:
    def __init__(self, path):
        with wave.open(str(path)) as w:
            self.sr = w.getframerate()
            self.a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        hop = int(0.01 * self.sr)
        n = len(self.a) // hop
        fr = self.a[: n * hop].reshape(n, hop)
        self.db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
        self.floor = float(np.percentile(self.db, 10))
        self.dur = len(self.a) / self.sr

    def speech(self, t):
        i = int(t * 100)
        return 0 <= i < len(self.db) and self.db[i] > self.floor + 9

    def refine_start(self, t, limit=0.15):
        """Walk back from a Whisper word start while the audio is still speech."""
        s = t
        while s > max(0, t - limit) and self.speech(s - 0.01):
            s -= 0.01
        return max(0.0, s)

    def refine_end(self, t, limit=0.35):
        """Whisper often ends a word before its last consonant: walk forward while still speech."""
        e = t
        while e < min(self.dur, t + limit) and self.speech(e):
            e += 0.01
        return min(self.dur, e)


# ---------------------------------------------------------------- word alignment
def norm(w):
    w = w.lower().replace("%", " percent").replace("$", "")
    w = re.sub(r"[^a-z0-9 ]", "", w)
    return w.strip()


def align(text, words):
    """Caption tokens come from the corrected script text; timings come from
    Whisper. Matched tokens copy timings, replaced runs share the Whisper span,
    inserted tokens squeeze into the gap."""
    toks = text.split()
    a = [norm(t) for t in toks]
    b = [norm(w["word"]) for w in words]
    out = [None] * len(toks)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                out[i1 + k] = (words[j1 + k]["start"], words[j1 + k]["end"])
        elif tag == "replace":
            s, e = words[j1]["start"], words[j2 - 1]["end"]
            lens = [max(1, len(t)) for t in toks[i1:i2]]
            tot, acc = sum(lens), s
            for k, L in enumerate(lens):
                d = (e - s) * L / tot
                out[i1 + k] = (acc, acc + d)
                acc += d
    # inserts: fill between neighbours
    i = 0
    while i < len(out):
        if out[i] is None:
            j = i
            while j < len(out) and out[j] is None:
                j += 1
            s = out[i - 1][1] if i > 0 else (out[j][0] - 0.3 if j < len(out) else 0)
            e = out[j][0] if j < len(out) else s + 0.3 * (j - i)
            if e - s < 0.08 * (j - i):
                e = s + 0.08 * (j - i)
            step = (e - s) / (j - i)
            for k in range(i, j):
                out[k] = (s + step * (k - i), s + step * (k - i + 1))
            i = j
        i += 1
    return [{"tok": t, "start": s, "end": e} for t, (s, e) in zip(toks, out)]


# ---------------------------------------------------------------- captions (ASS)
_font = ImageFont.truetype(CAP_FONT, CAP_SIZE)


def width(s):
    return _font.getlength(s)


def cues_from(tokens):
    """1 to 3 words per cue, break after punctuation, never wider than 80%."""
    cues, cur = [], []
    for t in tokens:
        trial = cur + [t]
        txt = " ".join(x["tok"] for x in trial).upper()
        if cur and (len(trial) > 3 or width(txt) > CAP_MAX_W):
            cues.append(cur)
            cur = [t]
        else:
            cur = trial
        if re.search(r"[.,?!:;]$", t["tok"]):
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    return cues


def ass_time(t):
    t = max(0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def clean_tok(tok):
    # display form: uppercase, keep %, $, commas inside numbers, drop trailing commas/periods
    t = tok.upper()
    t = re.sub(r"[.,;:]+$", "", t)
    return t


def write_ass(cues, path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,{CAP_SIZE},&H00FFFFFF,&H00FFFFFF,&H00161414,&H00161414,0,0,0,0,100,100,0,0,3,16,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for c in cues:
        toks, y = c["toks"], c["y"]
        for k, t in enumerate(toks):
            s = t["start"] if k else c["start"]
            e = toks[k + 1]["start"] if k + 1 < len(toks) else c["end"]
            if e - s < 0.02:
                continue
            parts = []
            for m, u in enumerate(toks):
                w = clean_tok(u["tok"])
                parts.append("{\\c&H0000D4FF&}" + w + "{\\c&H00FFFFFF&}" if m == k else w)
            lines.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{{\\pos(540,{y})}}" + " ".join(parts))
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- segments
def caption_y(clip, faces):
    f = faces.get(clip)
    if f is None or f["bottom"] <= LOW_Y - 95:
        return LOW_Y
    return int(max(330, f["top"] - 0.3 * f["h"] - 80))   # above the head, clear of the top edge


def build(part):
    edit = json.loads((EP3 / "cuts" / f"part{part}_edit.json").read_text(encoding="utf-8"))
    faces = json.loads((EP3 / "cuts" / "faces.json").read_text())
    work = EP3 / "cuts" / f"part{part}"
    work.mkdir(parents=True, exist_ok=True)
    segs = edit["segments"]
    timeline, cues, lines_meta, files, beats = 0.0, [], [], [], []
    for n, sg in enumerate(segs):
        clip = sg["clip"]
        wav = Wav(EP3 / "audio" / f"{clip}.wav")
        words = json.loads(((EP3 / sg["tr"]) if "tr" in sg else TRANS).joinpath(f"{clip}.json").read_text(encoding="utf-8"))
        if "fx" in sg:
            # a remotion piece (build_short.py --engine remotion --piece): its own cut decides the
            # keep ranges, so audio and captions follow the picture it rendered
            fx_edit = json.loads((EP3 / sg["fx"] / "edit.json").read_text(encoding="utf-8"))
            fx_keep = [(snap(x["src_in"]), snap(x["src_out"])) for x in fx_edit["segments"]]
            s_in, s_out = fx_keep[0][0], fx_keep[-1][1]
        elif "speech" in sg:
            # first word start and last word end of the take; edges refined on the waveform,
            # then padded (never into a neighbouring word outside the take)
            s0, s1 = sg["speech"]
            before = [w["end"] for w in words if w["end"] <= s0 + 0.01]
            after = [w["start"] for w in words if w["start"] >= s1 - 0.01]
            pre, post = (FADE, 0.30) if sg["kind"] == "oncam" else (VO_GAP / 2, VO_GAP / 2)
            st, en = wav.refine_start(s0), wav.refine_end(s1)
            s_in = max(0.0, st - pre, min(st, (before[-1] + st) / 2) if before else 0.0)
            s_out = min(wav.dur, en + post, max(en, (after[0] + en) / 2) if after else wav.dur)
            s_in, s_out = sg.get("in", s_in), sg.get("out", s_out)
        else:
            s_in, s_out = sg["in"], sg["out"]
        inner = [w for w in words if w["end"] > s_in + 0.02 and w["start"] < s_out - 0.02]
        if sg["kind"] == "vo" and sg.get("tighten", True):
            # inner pauses over 0.5 s in a voiceover line shrink to about 0.3 s
            rem = list(sg.get("remove", []))
            for w1, w2 in zip(inner, inner[1:]):
                e1, s2 = wav.refine_end(w1["end"]), wav.refine_start(w2["start"])
                if s2 - e1 > 0.5:
                    rem.append([e1 + 0.15, s2 - 0.15])
            sg["remove"] = rem
        toks = align(sg["text"], inner)
        # keep ranges (source time) after removing inner cuts, all on the frame grid
        keep, t0 = [], s_in
        for a, b in sorted(sg.get("remove", [])):
            keep.append((t0, a))
            t0 = b
        keep.append((t0, s_out))
        keep = [(snap(a), snap(b)) for a, b in keep if b - a > 0.05]
        if "fx" in sg:
            keep = fx_keep

        def to_tl(t):
            acc = 0.0
            for a, b in keep:
                if t < a:
                    return acc
                if t <= b:
                    return acc + t - a
                acc += b - a
            return acc

        dur = sum(b - a for a, b in keep)
        seg_mp4 = work / f"{n:02d}_{sg['id']}.mp4"
        seg_wav = work / f"{n:02d}_{sg['id']}.wav"
        # ---- audio: trimmed pieces, short crossfade-free joins, fades at the ends
        fade = FADE if sg["kind"] == "oncam" else 0.02
        pieces = ";".join(f"[0:a]atrim={a}:{b},asetpts=N/SR/TB[p{i}]" for i, (a, b) in enumerate(keep))
        cat = "".join(f"[p{i}]" for i in range(len(keep)))
        af = (f"{pieces};{cat}concat=n={len(keep)}:v=0:a=1,afade=t=in:d={fade},"
              f"afade=t=out:st={max(0, dur - fade):.3f}:d={fade},apad,atrim=0:{dur:.3f}[a]")
        ff("-i", EP3 / "audio" / f"{clip}.wav", "-filter_complex", af, "-map", "[a]", "-ac", "1", "-ar", 48000, seg_wav)
        # ---- video
        if "fx" in sg:
            ff("-i", EP3 / sg["fx"] / ".fx" / "silent.mp4", "-i", seg_wav, "-map", "0:v", "-map", "1:a",
               "-vf", f"fps={FPS},scale=1080:1920,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1",
               "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-c:a", "pcm_s16le", seg_mp4)
            y = sg.get("cap_y", LOW_Y)
        elif sg["kind"] == "oncam":
            proxy = EP3 / "proxies" / f"{clip}.mp4"
            f = faces.get(clip, {"cx": 540, "cy": 700})
            zooms = sorted(sg.get("zoom", []))
            # split every keep range at zoom change points, give each piece its zoom
            pieces_v = []
            for a, b in keep:
                pts = [a] + [z for z, _ in zooms if a < z < b] + [b]
                for x, y in zip(pts, pts[1:]):
                    z = 1.0
                    for zt, zv in zooms:
                        if zt <= x + 1e-6:
                            z = zv
                    pieces_v.append((snap(x), snap(y), min(z, MAX_ZOOM)))
            vf = []
            for i, (a, b, z) in enumerate(pieces_v):
                chain = f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS"
                if z > 1.0:
                    cw, ch = round(1080 / z / 2) * 2, round(1920 / z / 2) * 2
                    x0 = int(min(max(f["cx"] - f["cx"] / z, 0), 1080 - cw))
                    y0 = int(min(max(f["cy"] - f["cy"] / z, 0), 1920 - ch))
                    chain += f",crop={cw}:{ch}:{x0}:{y0},scale=1080:1920:flags=lanczos"
                vf.append(chain + f",setsar=1[v{i}]")
            cat = "".join(f"[v{i}]" for i in range(len(pieces_v)))
            vgraph = ";".join(vf) + f";{cat}concat=n={len(pieces_v)}:v=1:a=0,fps={FPS},format=yuv420p[v]"
            ff("-i", proxy, "-i", seg_wav, "-filter_complex", vgraph, "-map", "[v]", "-map", "1:a",
               "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-c:a", "pcm_s16le", seg_mp4)
            y = caption_y(clip, faces)
        else:
            vis = sg["visual"]
            parts, t_cursor = [], 0.0
            for k, v in enumerate(vis):
                if k + 1 < len(vis):
                    end_tok = toks[v["until_word"]]
                    t_end = snap(to_tl(end_tok["end"]) + 0.15)
                else:
                    t_end = dur
                parts.append((v, t_cursor, t_end))
                t_cursor = t_end
            inputs, vf = [], []
            for i, (v, a, b) in enumerate(parts):
                d = b - a
                beats.append({"beat": v.get("beat", f"{sg['id']}_{i}"), "line": sg["id"], "type": v["type"],
                              "dur": round(d, 4), "tl_start": round(timeline + a, 3),
                              "words": [{"w": t["tok"], "t": round(to_tl(t["start"]) - a, 3), "e": round(to_tl(t["end"]) - a, 3)}
                                        for t in toks if a - 0.05 <= to_tl(t["start"]) < b]})
                if v["type"] == "mg":
                    mp4 = MG_DIR / f"part{part}" / f"{v['beat']}.mp4"
                    if not mp4.exists() and not PLAN_ONLY:
                        sys.exit(f"missing insert {mp4} (render the Lemo-Opuscar beat first)")
                    inputs += ["-i", mp4]
                    vf.append(f"[{i}:v]fps={FPS},scale=1080:1920,setsar=1,format=yuv420p,"
                              f"tpad=stop_mode=clone:stop_duration=1,trim=0:{d:.4f},setpts=PTS-STARTPTS[v{i}]")
                elif v["type"] == "card":
                    png = work / f"card_{sg['id']}_{i}.png"
                    make_card(png, f"Part {part} · VO line {sg['id'][1:].lstrip('0')}", v["note"],
                              v.get("footer", "Placeholder: needs OpenFilm or Blender graphic"))
                    inputs += ["-loop", 1, "-framerate", FPS, "-t", f"{d:.3f}", "-i", png]
                    vf.append(f"[{i}:v]scale=1080:1920,setsar=1,fps={FPS},format=yuv420p[v{i}]")
                else:  # Device care recording, Memory block only, on a dark frame
                    x, y0, w, h = DC_CROP
                    ss = DC_WINDOW[0]
                    inputs += ["-ss", ss, "-t", f"{d:.3f}", "-i", DEVICE_CARE]
                    sc = 1000 / w
                    vf.append(f"color=c=black:s=1080x1920:r={FPS}:d={d:.3f}[bg{i}];"
                              f"[{i}:v]fps={FPS},crop={w}:{h}:{x}:{y0},scale={int(w*sc)}:{int(h*sc)//2*2}:flags=lanczos,"
                              f"tpad=stop_mode=clone:stop_duration=10[s{i}];"
                              f"[bg{i}][s{i}]overlay=(W-w)/2:560:shortest=1,setsar=1,format=yuv420p[v{i}]")
            cat = "".join(f"[v{i}]" for i in range(len(parts)))
            vgraph = ";".join(vf) + f";{cat}concat=n={len(parts)}:v=1:a=0[v]"
            ai = len(parts)
            ff(*inputs, "-i", seg_wav, "-filter_complex", vgraph, "-map", "[v]", "-map", f"{ai}:a",
               "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-c:a", "pcm_s16le", seg_mp4)
            y = LOW_Y
            # per-line audio + timestamps for step 3
            lines_meta.append({"line": sg["id"], "source": clip, "src_in": s_in, "src_out": s_out,
                               "timeline_in": round(timeline, 3), "dur": round(dur, 3),
                               "audio": str(seg_wav.relative_to(EP3)).replace("\\", "/"),
                               "text": sg["text"], "take_note": sg.get("take_note", ""),
                               "removed_pauses": sg.get("remove", [])})
        files.append(seg_mp4)
        # captions on the timeline; "vo_captions": "typed" leaves the voiceover lines to the
        # inserts, which type their own captions (Part 3 paper desk)
        typed = sg["kind"] == "vo" and edit.get("vo_captions") == "typed"
        for c in ([] if typed else cues_from(toks)):
            cs = timeline + to_tl(c[0]["start"])
            ce = timeline + to_tl(c[-1]["end"]) + 0.12
            cues.append({"toks": [{"tok": t["tok"], "start": timeline + to_tl(t["start"])} for t in c],
                         "start": cs, "end": min(ce, timeline + dur), "y": y})
        timeline += dur
    # close small gaps so captions do not flicker between cues
    for a, b in zip(cues, cues[1:]):
        if 0 < b["start"] - a["end"] < 0.35:
            a["end"] = b["start"]
        a["end"] = min(a["end"], b["start"])
    (EP3 / "cuts" / f"part{part}_beats.json").write_text(json.dumps(beats, indent=1), encoding="utf-8")
    if PLAN_ONLY:
        return None, None, timeline
    ass = EP3 / "cuts" / f"part{part}_captions.ass"
    write_ass(cues, ass)
    (EP3 / "cuts" / f"part{part}_lines.json").write_text(json.dumps(lines_meta, indent=1), encoding="utf-8")
    # concat
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in files), encoding="utf-8")
    rough = EP3 / "cuts" / f"part{part}_rough.mp4"
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", rough)
    return rough, ass, timeline


def _measure(src, af):
    res = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(src), "-af",
                          af + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stderr[res.stderr.rindex("{"): res.stderr.rindex("}") + 1])


FOLEY_REL_DB = -7.0   # board foley (markers, magnets, eraser) vs the voice; Sydney asked for it clearly audible


def export(part, rough, ass):
    out = EP3.parent / "exports" / f"ep3-part{part}-draft.mp4"
    cuts = EP3 / "cuts"
    # Board foley (ep3-wb/tools/foley.py) is mixed after the voice chain, so the denoiser never eats
    # the marker hiss: voice -> chain, foley at FOLEY_REL_DB under the voice's loudness, then the
    # shared gain + limiter + two-pass loudnorm below. EP3_FOLEY=0 leaves it out.
    # the edit plan may name another effects track (Part 3: ep3-paper/tools/sfx.py, part3_sfx.wav)
    edit = json.loads((cuts / f"part{part}_edit.json").read_text(encoding="utf-8"))
    foley = cuts / edit.get("foley", f"part{part}_foley.wav")
    src, chain, fg = rough, VOICE_CHAIN, None
    if foley.exists() and os.environ.get("EP3_FOLEY", "1") != "0":
        voice, mixw = cuts / f"part{part}_voice.wav", cuts / f"part{part}_mix.wav"
        ff("-i", rough, "-vn", "-af", VOICE_CHAIN + ",aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", voice)
        iv, i_f = float(_measure(voice, "anull")["input_i"]), float(_measure(foley, "anull")["input_i"])
        fg = iv + edit.get("foley_db", FOLEY_REL_DB) - i_f
        ff("-i", voice, "-i", foley, "-filter_complex",
           f"[1:a]volume={fg:.2f}dB[f];[0:a][f]amix=inputs=2:normalize=0:duration=first[a]", "-map", "[a]", "-c:a", "pcm_s16le", mixw)
        src, chain = mixw, "anull"
    # The phone audio is quiet (about -27 LUFS) with sharp peaks (snap, plosives), so linear
    # loudnorm alone cannot reach -14 under -1.5 dBTP. Gain to target, peak limiter, then
    # the usual two-pass loudnorm (measure, then apply with the measured values).
    m0 = _measure(src, chain)
    gain = -14.0 - float(m0["input_i"])
    for _ in range(5):   # push gain into the limiter until the limited mix sits at -14
        pre = f"{chain},volume={gain:.2f}dB,alimiter=limit=0.7:attack=3:release=60:level=disabled"
        m = _measure(src, pre)
        if abs(float(m["input_i"]) + 14.0) < 0.2:
            break
        gain += -14.0 - float(m["input_i"])
    loud = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    sub = str(ass.relative_to(EP3)).replace("\\", "/")
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-y", "-i", str(rough), "-i", str(src),
                    "-map", "0:v", "-map", "1:a",
                    "-vf", f"subtitles={sub}", "-af", f"{pre},{loud},aresample=48000", "-ac", "2",
                    "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True, cwd=EP3)
    (cuts / f"part{part}_loudness.json").write_text(json.dumps({"pass0": m0, "pass1": m, "gain_db": gain, "foley_gain_db": fg}, indent=1))
    return out


if __name__ == "__main__":
    p = sys.argv[1]
    if "--plan" in sys.argv:
        PLAN_ONLY = True
        print(f"part {p}: plan {build(p)[2]:.2f}s -> cuts/part{p}_beats.json")
        sys.exit(0)
    if "--export-only" in sys.argv:
        rough, ass, total = EP3 / "cuts" / f"part{p}_rough.mp4", EP3 / "cuts" / f"part{p}_captions.ass", 0.0
    else:
        rough, ass, total = build(p)
    out = export(p, rough, ass)
    print(f"part {p}: {total:.2f}s -> {out}")
