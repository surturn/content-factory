"""Turn one raw talking-head video + its transcript into a finished 9:16 short.

    python build_short.py "Why ME/Reel1" clip.mp4 [--music bed.mp3] [--beats auto|file.json]
                          [--insert lemo.mp4@12.5 ...] [--engine ffmpeg|openfilm|remotion|none] [--look studio]
    python build_short.py "Why ME/Reel1" --all  every raw video with a transcript and no final video yet
    python build_short.py --link-template       refresh template-short/assets/broll

The first argument is an episode, content/<Project>/<Episode>/ (layout: factory.py).
The video is looked up in its raw/ unless a path is given.

What it does, in order:
 1. Reads work/transcripts/<stem>.json (run batch_transcribe.py first) and
    the reviewed edit plan work/plans/<stem>.json (plan_edit.py, rules.md rule 1):
    dropped retakes / tangents, the cold-open hook, emphasis words.
 2. Cuts silences > silence_gap and filler words, padding every cut by `pad`
    around word timestamps (never into a dropped word); plays the hook first;
    snaps cuts to the frame grid; caps at max_seconds.
    The voice is polished once into assets/voice.wav (rules.md rule 2).
 3. Places artifact loops from broll-library/ every 6-10 s (2-4 s long),
    snapped to a cut (cut hook) or, with --beats, to the nearest beat (beat hook).
 4. Writes work/projects/<stem>/ as an OpenFilm project cloned from template-short/:
    film.html (tracks), captions.vtt (film-time, safe zone), captions.ass,
    edit.json (the whole decision list), assets/ (hardlinks, never re-encoded).
 5. Renders final/<stem>.mp4 with NVENC:
      ffmpeg   (default) one ffmpeg pass: cuts, overlays, burned captions,
               music sidechain-ducked under the voice, two-pass loudnorm -14 LUFS.
      openfilm `openfilm render --loudness=-14` of the project, then a final
               ffmpeg pass to the mandatory export flags.
      remotion speaker cut out, per-video look, motion graphics (fx/pipeline.py).
      none     project only.

All rules come from template-short/template.json.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from factory import ROOT, ensure_layout, episode_name, raw_videos, refresh_finished, resolve_episode

LIB, TEMPLATE = ROOT / "broll-library", ROOT / "template-short"
CFG = json.loads((TEMPLATE / "template.json").read_text(encoding="utf-8"))
FPS = CFG["spec"]["fps"]
W, H = CFG["spec"]["width"], CFG["spec"]["height"]


# ----------------------------------------------------------------- helpers
def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("  $", " ".join(str(c) for c in cmd[:6]), "..." if len(cmd) > 6 else "")
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate,color_transfer:stream_side_data=rotation:format=duration",
         "-of", "json", str(path)], capture_output=True, text=True, check=True)
    info = json.loads(out.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    width, height = v.get("width"), v.get("height")
    turn = next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if turn % 180:  # phones store upright video sideways; ffmpeg and OpenCV turn it back
        width, height = height, width
    return {"duration": float(info["format"]["duration"]),
            "width": width, "height": height,
            "transfer": v.get("color_transfer", ""),
            "has_audio": any(s["codec_type"] == "audio" for s in info["streams"])}


def link_or_copy(src: Path, dst: Path) -> None:
    """Hardlink (no extra disk, no re-encode); fall back to a copy across volumes."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def snap(t: float) -> float:
    return round(round(t * FPS) / FPS, 3)


def norm_word(w: str) -> str:
    return re.sub(r"[^\w']+", "", w.lower())


# ----------------------------------------------------------------- 1-2 cuts
@dataclass
class Seg:
    src_in: float
    src_out: float
    at: float = 0.0
    words: list[int] = field(default_factory=list)  # transcript word indices it plays
    zoom: float = 1.0        # punch-in level (rules.md rule 3), at most spec.punch_in_max
    punch: float = 1.0       # extra scale at the cut, easing back to `zoom`
    ax: float = W / 2        # zoom anchor in output px: the face centre
    ay: float = H * 0.35
    face: bool = False       # anchor came from a detected face

    @property
    def length(self) -> float:
        return self.src_out - self.src_in


def mark_fillers(words: list[dict]) -> list[bool]:
    fillers = set(CFG["cuts"]["fillers"])
    phrases = [p.lower().split() for p in CFG["cuts"]["filler_phrases"]]
    flags = [norm_word(w["word"]) in fillers for w in words]
    toks = [norm_word(w["word"]) for w in words]
    for ph in phrases:
        n = len(ph)
        for i in range(len(toks) - n + 1):
            if toks[i:i + n] == ph:
                for j in range(i, i + n):
                    flags[j] = True
    return flags


def load_plan(path: Path, n_words: int, draft_ok: bool) -> tuple[dict | None, str | None]:
    """(plan, error). An unreviewed plan is an error unless draft_ok."""
    if not path.exists():
        return None, (f"no edit plan {path.relative_to(ROOT)}: run plan_edit.py, review it "
                      f"(rules.md rule 1), or pass --no-plan for silence/filler cuts only")
    plan = json.loads(path.read_text(encoding="utf-8"))
    if not plan.get("reviewed") and not draft_ok:
        return None, (f"edit plan {path.relative_to(ROOT)} is not reviewed yet: "
                      f'check it, set "reviewed": true (or pass --draft-ok)')
    ids = {s["id"]: s for s in plan["sentences"]}
    hook = plan.get("hook")
    if hook is not None and (hook not in ids or not ids[hook]["keep"]):
        return None, f"plan hook #{hook} is not a kept sentence"
    if any(not 0 <= s["first"] <= s["last"] < n_words for s in plan["sentences"]):
        return None, "plan sentences do not match the transcript (redraft it)"
    return plan, None


def order_blocks(n_words: int, plan: dict | None) -> list[list[int]]:
    """Word indices in playback order: the hook first, then every kept sentence."""
    if not plan:
        return [list(range(n_words))]
    hook = plan.get("hook")
    sents = {s["id"]: s for s in plan["sentences"]}
    blocks: list[list[int]] = []
    if hook is not None:
        h = sents[hook]
        blocks.append(list(range(h["first"], h["last"] + 1)))
    body: list[int] = []
    for s in plan["sentences"]:
        if not s["keep"] or (s["id"] == hook and not plan.get("hook_repeat")):
            continue
        body.extend(range(s["first"], s["last"] + 1))
    if body:
        blocks.append(body)
    dropped = {i for a, b in plan.get("drop_words", []) for i in range(a, b + 1)}
    return [[i for i in b if i not in dropped] for b in blocks if any(i not in dropped for i in b)]


class Envelope:
    """10 ms RMS envelope of the recording, to find where speech really ends.
    Whisper often marks a word's end before its last consonant ("seconds" ->
    "second"), so cut edges are pushed out while the sound is still speech."""
    STEP = 0.01

    def __init__(self, media: Path, has_audio: bool):
        import numpy as np
        self.db = None
        if not has_audio:
            return
        pcm = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(media), "-map", "0:a:0", "-ac", "1",
             "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(pcm, dtype=np.float32)
        n = len(x) // 160
        if n == 0:
            return
        rms = np.sqrt(np.mean(x[: n * 160].reshape(n, 160) ** 2, axis=1) + 1e-12)
        self.db = 20 * np.log10(rms)
        self.floor = float(np.percentile(self.db, 10))
        self.thresh = self.floor + CFG["cuts"]["tail_margin_db"]

    def extend(self, t: float, direction: int, limit: float, max_s: float) -> float:
        """Move t outward (direction +1 = later, -1 = earlier) while above the
        speech threshold, by at most max_s and never past limit."""
        if self.db is None:
            return t
        steps = int(max_s / self.STEP)
        i = int(t / self.STEP)
        for _ in range(steps):
            j = i + direction
            if not 0 <= j < len(self.db) or self.db[j] < self.thresh:
                break
            if (direction > 0 and (j + 1) * self.STEP > limit) or (direction < 0 and j * self.STEP < limit):
                break
            i = j
        return (i + (1 if direction > 0 else 0)) * self.STEP if i != int(t / self.STEP) else t


def plan_cuts(words: list[dict], duration: float, blocks: list[list[int]],
              env: "Envelope | None" = None) -> list[Seg]:
    gap, pad = CFG["cuts"]["silence_gap"], CFG["cuts"]["pad"]
    is_filler = mark_fillers(words)

    # Runs of words that play back to back from the source. A run breaks on a
    # long silence, a filler, a dropped sentence or a jump in playback order.
    runs: list[list[int]] = []
    for block in blocks:
        cur: list[int] = []
        for i in block:
            if is_filler[i]:
                continue
            if cur and (i != cur[-1] + 1 or words[i]["start"] - words[cur[-1]]["end"] > gap):
                runs.append(cur)
                cur = []
            cur.append(i)
        if cur:
            runs.append(cur)

    segs: list[Seg] = []
    for run in runs:
        a, b = run[0], run[-1]
        # Pad by `pad`, but never into the neighbouring word: it was either cut
        # (filler, retake) or belongs to another run.
        lo = words[a]["start"] - pad
        hi = words[b]["end"] + pad
        lo_limit = words[a - 1]["end"] if a > 0 else 0.0
        hi_limit = words[b + 1]["start"] if b + 1 < len(words) else duration
        lo, hi = max(lo, lo_limit), min(hi, hi_limit)
        if env is not None:
            hi = env.extend(hi, +1, hi_limit, CFG["cuts"]["tail_extend_max"])
            lo = env.extend(lo, -1, lo_limit, CFG["cuts"]["head_extend_max"])
        lo, hi = snap(max(0.0, lo)), snap(min(duration, hi))
        if hi - lo >= CFG["cuts"]["min_segment"]:
            segs.append(Seg(lo, hi, words=run))

    # Let the ending breathe: hold the last segment a little past the last word.
    if segs:
        last = segs[-1]
        nxt = last.words[-1] + 1
        limit = words[nxt]["start"] if nxt < len(words) else duration
        last.src_out = snap(min(max(last.src_out, words[last.words[-1]]["end"] + CFG["cuts"]["end_hold"]), limit))

    # Lay segments end to end, capped at max_seconds.
    t, out = 0.0, []
    cap = CFG["spec"]["max_seconds"]
    for s in segs:
        if t >= cap - 1 / FPS:
            break
        s.at = round(t, 3)
        if t + s.length > cap:
            s.src_out = snap(s.src_in + (cap - t))
            s.words = [i for i in s.words if words[i]["start"] < s.src_out]
        out.append(s)
        t += s.length
    return out


def film_length(segs: list[Seg]) -> float:
    return round(segs[-1].at + segs[-1].length, 3) if segs else 0.0


# ----------------------------------------------------------------- 3 punch-ins
class FaceFinder:
    """YuNet face detector (OpenCV, tools/models/). Returns the largest face
    centre in source pixels, or None."""

    def __init__(self, raw: Path):
        import cv2
        self.cv2 = cv2
        model = ROOT / "tools" / "models" / CFG["punch_in"]["model"]
        if not model.exists():
            sys.exit(f"face model missing: {model.relative_to(ROOT)} (see CLAUDE.md, Tools and paths)")
        self.det = cv2.FaceDetectorYN.create(str(model), "", (320, 320), 0.7, 0.3, 50)
        self.cap = cv2.VideoCapture(str(raw))

    def at(self, t: float):
        cv2 = self.cv2
        self.cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = self.cap.read()
        if not ok:
            return None
        h, w = frame.shape[:2]
        k = 480 / w
        small = cv2.resize(frame, (480, round(h * k)))
        self.det.setInputSize((small.shape[1], small.shape[0]))
        _, faces = self.det.detect(small)
        if faces is None or len(faces) == 0:
            return None
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])[:4]
        return ((x + fw / 2) / k, (y + fh / 2) / k, fh / k)

    def close(self):
        self.cap.release()


def plan_framing(segs: list[Seg], raw: Path, info: dict) -> None:
    """Alternate 100% / zoom per segment, anchored on the face so it stays in
    place and only grows. No change within min_hold s of the last one; the
    cut punch is capped so the peak never passes spec.punch_in_max."""
    pc, zmax = CFG["punch_in"], CFG["spec"]["punch_in_max"]
    z_in = min(pc["zoom"], zmax)
    sw, sh = info["width"], info["height"]
    f = min(W / sw, H / sh)
    ox, oy = (W - sw * f) / 2, (H - sh * f) / 2
    fb_x, fb_y = pc["fallback"][0] * W, pc["fallback"][1] * H
    finder = FaceFinder(raw)
    try:
        last_change, prev = -1e9, 1.0
        for i, s in enumerate(segs):
            n = pc["samples"]
            times = [s.src_in + s.length * (k + 0.5) / n for k in range(n)]
            hits = [h for h in (finder.at(t) for t in times) if h]
            if hits:
                hits.sort(key=lambda h: h[1])
                cx, cy, _ = hits[len(hits) // 2]
                s.ax, s.ay, s.face = ox + cx * f, oy + cy * f, True
            else:
                s.ax, s.ay = fb_x, fb_y
            if i == 0:
                z = 1.0
            elif s.at - last_change < pc["min_hold"]:
                z = prev
            else:
                z = z_in if prev == 1.0 else 1.0
            if z != prev:
                last_change = s.at
            s.zoom = z
            s.punch = 1.0 if i == 0 else round(min(pc["cut_punch"], zmax / z), 4)
            s.ax, s.ay = round(s.ax), round(s.ay)
            prev = z
    finally:
        finder.close()


# ----------------------------------------------------------------- beats
def detect_beats(audio: Path) -> list[float]:
    """Onset-based beat grid: spectral flux, tempo by autocorrelation, phase fit."""
    import numpy as np
    sr, hop, win = 11025, 256, 1024
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(sr),
         "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    if len(x) < win * 4:
        return []
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
    mag = np.abs(np.fft.rfft(frames, axis=1))
    flux = np.maximum(np.diff(np.log1p(mag), axis=0), 0).sum(axis=1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fr = sr / hop
    lags = np.arange(int(fr * 60 / 180), int(fr * 60 / 70))  # 70-180 BPM
    ac = np.array([np.dot(flux[:-l], flux[l:]) for l in lags])
    period = lags[int(np.argmax(ac))]
    phase = max(range(period), key=lambda p: flux[p::period].sum())
    return [round((phase + k * period) / fr, 3) for k in range((len(flux) - phase) // period + 1)]


# ----------------------------------------------------------------- 3 b-roll
@dataclass
class Overlay:
    name: str
    src: str
    at: float
    length: float
    mode: str
    opacity: float
    kind: str = "broll"  # or "insert"


def plan_broll(segs: list[Seg], beats: list[float] | None) -> list[Overlay]:
    bc = CFG["broll"]
    lib = {k: v for k, v in bc["library"].items() if (LIB / f"{k}.mp4").exists()}
    if not lib:
        return []
    total = film_length(segs)
    rnd = random.Random(bc["seed"])
    cuts = [s.at for s in segs[1:]]
    anchors = beats if (beats and CFG["hooks"]["beat_snap"]) else cuts
    names, last, out = list(lib), None, []
    t = rnd.uniform(*bc["every"])
    while t < total - bc["avoid_tail"]:
        near = [a for a in anchors if abs(a - t) <= bc["snap_window"]]
        at = min(near, key=lambda a: abs(a - t)) if near else t
        at = snap(max(at, bc["avoid_head"]))
        length = snap(min(rnd.uniform(*bc["length"]), total - at - 0.2, 4.0))
        if length >= bc["length"][0] - 0.01:
            name = rnd.choice([n for n in names if n != last] or names)
            last = name
            out.append(Overlay(name, f"assets/broll/{name}.mp4", at, length,
                               lib[name]["mode"], lib[name]["opacity"]))
        t = at + rnd.uniform(*bc["every"])  # start-to-start spacing
    return out


def plan_inserts(specs: list[str], proj: Path) -> list[Overlay]:
    out = []
    cap = CFG["inserts"]["max_seconds"]
    for spec in specs:
        path_s, _, at_s = spec.rpartition("@")
        src = Path(path_s).resolve()
        dur = probe(src)["duration"]
        if dur >= cap:
            sys.exit(f"insert {src.name} is {dur:.2f}s; code-generated inserts must be under {cap}s")
        link_or_copy(src, proj / "assets" / "inserts" / src.name)
        out.append(Overlay(src.stem, f"assets/inserts/{src.name}", snap(float(at_s)),
                           snap(dur), "cutaway", 1.0, kind="insert"))
    return out


# ----------------------------------------------------------------- captions
@dataclass
class Cue:
    start: float
    end: float
    words: list[tuple[float, str, bool]] = field(default_factory=list)  # (t, text, emphasis)


def plan_captions(words: list[dict], segs: list[Seg], emphasis: set[int]) -> list[Cue]:
    cc = CFG["captions"]
    timed = []  # (t, end, text, em, index)
    for s in segs:
        for i in s.words:
            w = words[i]
            t = s.at + max(0.0, w["start"] - s.src_in)
            e = s.at + min(s.length, w["end"] - s.src_in)
            timed.append((round(t, 3), round(max(e, t + 0.05), 3), w["word"], i in emphasis, i))
    cues: list[Cue] = []
    prev_i = None
    for t, end, text, em, i in timed:
        cur = cues[-1] if cues else None
        chars = sum(len(x) + 1 for _, x, _ in cur.words) if cur else 0
        new = (cur is None or len(cur.words) >= cc["max_words"]
               or chars + len(text) > cc["max_chars"]
               or t - cur.end > cc["break_gap"]
               or cur.words[-1][1].rstrip()[-1:] in ".?!"
               or not (0 < i - prev_i <= 3))  # jump in playback order (hook, dropped lines)
        if new:
            cues.append(Cue(t, end, [(t, text, em)]))
        else:
            cur.words.append((t, text, em))
            cur.end = end
        prev_i = i
    for a, b in zip(cues, cues[1:]):  # hold each cue until the next one
        a.end = min(max(a.end, b.start - 0.4), b.start) if b.start - a.end < 0.6 else a.end + 0.15
    if cues:
        cues[-1].end += 0.3
    return cues


def ts(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def write_vtt(cues: list[Cue], path: Path) -> None:
    tpl = (TEMPLATE / "captions.vtt").read_text(encoding="utf-8")
    header = tpl.split("\n\nc1\n")[0].rstrip()  # WEBVTT + STYLE blocks of the master
    sz = CFG["captions"]["safe_zone"]
    settings = (f"line:{round(sz['bottom'] * 100)}%,end position:50%,center "
                f"size:{round(sz['width'] * 100)}% align:center")
    parts = [header, ""]
    for i, c in enumerate(cues, 1):
        body = " ".join(f"<{ts(t)}>" + (f"<c.em>{w}</c>" if em else w) for t, w, em in c.words)
        parts += [f"c{i}", f"{ts(c.start)} --> {ts(c.end)} {settings}", body, ""]
    path.write_text("\n".join(parts), encoding="utf-8")


def write_ass(cues: list[Cue], path: Path) -> None:
    """Same look as the VTT: words appear dim and turn white as they are spoken
    (karaoke \\k), emphasis words turn the highlight colour, a pop-in per cue."""
    a, sz = CFG["captions"]["ass"], CFG["captions"]["safe_zone"]
    margin_lr = round(W * sz["left"])
    margin_v = round(H * (1 - sz["bottom"]))  # bottom edge of captions at 72%
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{a['font']},{a['size']},{a['color']},{a['future_color']},&H00000000,&H80000000,"
        f"-1,0,0,0,100,100,0,0,1,{a['outline']},{a['shadow']},2,{margin_lr},{margin_lr},{margin_v},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    def at(t: float) -> str:
        cs = round(max(0.0, t) * 100)
        return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

    for c in cues:
        parts = ["{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}"]
        for i, (t, w, em) in enumerate(c.words):
            nxt = c.words[i + 1][0] if i + 1 < len(c.words) else c.end
            k = max(1, round((nxt - t) * 100))
            text = w.upper().replace("{", "(").replace("}", ")")
            sep = " " if i + 1 < len(c.words) else ""
            if em:
                parts.append(f"{{\\k{k}\\1c{a['active_color']}}}{text}{{\\1c{a['color']}}}{sep}")
            else:
                parts.append(f"{{\\k{k}}}{text}{sep}")
        lines.append(f"Dialogue: 0,{at(c.start)},{at(c.end)},Cap,,0,0,0,,{''.join(parts)}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")


# ----------------------------------------------------------------- 4 project
def music_clips(segs: list[Seg], cues: list[Cue], total: float) -> list[tuple[float, float, float]]:
    """(at, length, volume): ducked under speech, full in gaps > 0.5 s."""
    ac = CFG["audio"]
    speech = [(c.start, c.end) for c in cues]
    clips, t = [], 0.0
    for s, e in speech + [(total, total)]:
        if s - t > 0.5:
            clips.append((t, s - t, ac["music_volume"]))
            t = s
        if e > t:
            if clips and clips[-1][2] == ac["duck_volume"] and abs(clips[-1][0] + clips[-1][1] - t) < 1e-3:
                a, l, v = clips.pop()
                clips.append((a, e - a, v))
            else:
                clips.append((t, e - t, ac["duck_volume"]))
            t = e
    return [(round(a, 3), round(min(l, total - a), 3), v)
            for a, l, v in clips if a < total - 0.05 and l > 0.05]


def write_film(proj: Path, footage: str, voice: str, segs: list[Seg], overlays: list[Overlay],
               music: str | None, mclips) -> None:
    tpl = (TEMPLATE / "film.html").read_text(encoding="utf-8")
    head = tpl[: tpl.index("</head>") + len("</head>")] + "\n"
    hooks = CFG["hooks"]
    body = ["<body>", "<section>",
            '  <track kind="captions" src="captions.vtt" srclang="en" label="Captions">',
            "</section>"]
    if overlays:
        body.append("<section>")
        for i, o in enumerate(sorted(overlays, key=lambda o: o.at), 1):
            cls = "insert" if o.kind == "insert" else f"{hooks['on_broll']} fx-{o.mode}"
            body.append(f'  <video id="{o.kind}{i}" src="{o.src}#t=0,{o.length}" at="{o.at}" '
                        f'muted class="{cls}" style="opacity: {o.opacity}"></video>')
        body.append("</section>")
    body.append("<section>")
    for i, s in enumerate(segs, 1):
        # --z: punch-in level, --p: extra scale at the cut, --fx-ax/ay: the face
        # as the anchor (px from the stage centre), so the face stays put.
        style = (f"--z: {s.zoom}; --p: {s.punch}; --fx-ax: {s.ax - W / 2:.0f}px; "
                 f"--fx-ay: {s.ay - H / 2:.0f}px")
        body.append(f'  <video id="s{i}" src="{footage}#t={s.src_in},{s.src_out}" at="{s.at}" muted '
                    f'class="{hooks["on_cut"]}" style="{style}"></video>')
    body.append("</section>")
    # The voice plays from the polished recording (a treated recording is a
    # file), trimmed exactly like the footage clips above it.
    body.append("<section>")
    for i, s in enumerate(segs, 1):
        body.append(f'  <audio id="v{i}" src="{voice}#t={s.src_in},{s.src_out}" at="{s.at}"></audio>')
    body.append("</section>")
    if music and mclips:
        body.append("<section>")
        for i, (a, l, v) in enumerate(mclips, 1):
            body.append(f'  <audio id="m{i}" src="{music}#t={a},{round(a + l, 3)}" at="{a}" volume="{v}"></audio>')
        body.append("</section>")
    body += ["</body>", "</html>", ""]
    (proj / "film.html").write_text(head + "\n".join(body), encoding="utf-8")


def link_template() -> None:
    for f in LIB.glob("*.mp4"):
        link_or_copy(f, TEMPLATE / "assets" / "broll" / f.name)
    print(f"linked {len(list(LIB.glob('*.mp4')))} loops into template-short/assets/broll")


def make_project(projects_dir: Path, name: str) -> Path:
    proj = projects_dir / name
    if proj.exists():
        # keep Studio's own state (.film) but rebuild everything we generate
        for p in proj.iterdir():
            if p.name.startswith("."):
                continue
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    proj.mkdir(parents=True, exist_ok=True)
    for f in LIB.glob("*.mp4"):
        link_or_copy(f, proj / "assets" / "broll" / f.name)
    return proj


# ----------------------------------------------------------------- voice
def polish_voice(raw: Path, dst: Path, has_audio: bool, duration: float) -> None:
    """rules.md rule 2: one pass over the whole recording (denoisers adapt better
    on the full take), written next to the footage as assets/voice.wav."""
    vc = CFG["voice"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not has_audio:
        src = ["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        chain = "anull"
    else:
        src = ["-i", str(raw), "-map", "0:a:0"]
        chain = vc["chain"] if vc.get("polish", True) else "anull"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *src, "-vn",
         "-af", f"{chain},aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", str(dst)])


def audio_graph(segs: list[Seg], v_in: int, m_in: int | None, total: float, loud: str) -> list[str]:
    ac, sc = CFG["audio"], CFG["audio"]["sidechain"]
    n = len(segs)
    g = [f"[{v_in}:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit={n}"
         + "".join(f"[x{i}]" for i in range(n))]
    for i, s in enumerate(segs):
        g.append(f"[x{i}]atrim=start={s.src_in}:end={s.src_out},asetpts=PTS-STARTPTS,"
                 f"afade=t=in:d=0.01,afade=t=out:st={max(0, s.length - 0.012):.3f}:d=0.012[a{i}]")
    g.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[ac]")
    mix = "ac"
    if m_in is not None:
        g.append("[ac]asplit[voice][key]")
        g.append(f"[{m_in}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},"
                 f"volume={ac['music_volume']},afade=t=in:d=0.5,"
                 f"afade=t=out:st={max(0, total - 1.5):.3f}:d=1.5[bed]")
        g.append(f"[bed][key]sidechaincompress=threshold={sc['threshold']}:ratio={sc['ratio']}:"
                 f"attack={sc['attack']}:release={sc['release']}[ducked]")
        g.append("[voice][ducked]amix=inputs=2:duration=first:normalize=0[mix]")
        mix = "mix"
    g.append(f"[{mix}]{loud},aresample=48000[aout]")
    return g


def measure_loudness(proj: Path, voice: Path, segs, music: Path | None, total: float) -> dict:
    """Pass 1 of two-pass loudnorm: measure the finished mix."""
    ex = CFG["export"]
    inputs = ["-i", str(voice)]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
    loud = f"loudnorm=I={ex['loudness_lufs']}:TP={ex['true_peak']}:LRA=11:print_format=json"
    g = audio_graph(segs, 0, 1 if music else None, total, loud)
    (proj / "loudness.graph").write_text(";\n".join(g), encoding="utf-8")
    res = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *inputs,
                          "-/filter_complex", "loudness.graph", "-map", "[aout]", "-f", "null", "-"],
                         cwd=proj, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"loudness pass failed:\n{res.stderr[-1500:]}")
    return json.loads(res.stderr[res.stderr.rindex("{"):res.stderr.rindex("}") + 1])


def report_loudness(path: Path) -> str:
    res = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                          "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True)
    summ = res.stderr[res.stderr.rfind("Summary"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", summ)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ)
    return f"{i.group(1) if i else '?'} LUFS, true peak {tp.group(1) if tp else '?'} dBFS"


# ----------------------------------------------------------------- 5 render
def loud_filter(proj: Path, segs, music: Path | None, total: float) -> str:
    """Measure the mix, then return the second-pass loudnorm filter."""
    ex = CFG["export"]
    m = measure_loudness(proj, proj / "assets" / "voice.wav", segs, music, total)
    return (f"loudnorm=I={ex['loudness_lufs']}:TP={ex['true_peak']}:LRA=11:"
            f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
            f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def mux_audio(proj: Path, video: Path, segs, music: Path | None, out: Path) -> None:
    """Add the mixed voice (and music) to a silent render, with the export flags."""
    ex = CFG["export"]
    total = film_length(segs)
    inputs = ["-i", str(video), "-i", str(proj / "assets" / "voice.wav")]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
    graph = proj / "mux.graph"
    graph.write_text(";\n".join(audio_graph(segs, 1, 2 if music else None, total,
                                            loud_filter(proj, segs, music, total))), encoding="utf-8")
    out.parent.mkdir(exist_ok=True)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-/filter_complex", graph.name, "-map", "0:v:0", "-map", "[aout]",
         "-r", str(FPS), *ex["video"], *ex["audio"], "-movflags", "+faststart",
         "-t", f"{total:.3f}", str(out)], cwd=proj)


def render_ffmpeg(proj: Path, raw: Path, segs, overlays, music: Path | None, out: Path) -> None:
    ex = CFG["export"]
    total = film_length(segs)
    voice = proj / "assets" / "voice.wav"
    loud = loud_filter(proj, segs, music, total)

    inputs: list[str] = []
    g: list[str] = []
    # one input per kept segment: input seeking decodes only that range,
    # so memory stays flat however many cuts there are
    for s in segs:
        inputs += ["-ss", f"{s.src_in}", "-t", f"{s.length:.3f}", "-i", str(raw)]
    n = len(segs)
    fit = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
           f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1")  # never crop
    pt = CFG["punch_in"]["punch_time"]
    for i, s in enumerate(segs):
        chain = f"[{i}:v]{fit},fps={FPS},format=yuv420p,setpts=PTS-STARTPTS"
        if s.zoom > 1 or s.punch > 1:
            # face-anchored zoom: the anchor stays put, the picture grows around it
            z = f"{s.zoom}*(1+{s.punch - 1:.4f}*max(0,1-in_time/{pt}))"
            chain += (f",zoompan=z='{z}':x='{s.ax}-{s.ax}/zoom':y='{s.ay}-{s.ay}/zoom'"
                      f":d=1:s={W}x{H}:fps={FPS},setpts=PTS-STARTPTS")
        g.append(chain + f"[v{i}]")
    g.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vc]")
    v_in = n
    inputs += ["-i", str(voice)]

    last, k = "vc", n + 1
    for j, o in enumerate(sorted(overlays, key=lambda o: o.at)):
        inputs += ["-i", str(proj / o.src)]
        fade = (f"fade=t=in:st={o.at}:d=0.1:alpha=1,"
                f"fade=t=out:st={o.at + o.length - 0.2:.3f}:d=0.2:alpha=1")
        base = (f"[{k}:v]trim=0:{o.length},{fit},fps={FPS},"
                f"setpts=PTS-STARTPTS+{o.at}/TB")
        if o.mode == "screen":
            # luminance becomes alpha: bright artifacts light the footage like a screen blend
            g.append(f"{base},format=rgba,split[o{j}c][o{j}l]")
            g.append(f"[o{j}l]format=gray[o{j}g]")
            g.append(f"[o{j}c][o{j}g]alphamerge,colorchannelmixer=aa={o.opacity},{fade}[o{j}]")
        else:
            g.append(f"{base},format=rgba,colorchannelmixer=aa={o.opacity},{fade}[o{j}]")
        g.append(f"[{last}][o{j}]overlay=eof_action=pass:format=auto[ov{j}]")
        last, k = f"ov{j}", k + 1
    # fontsdir: this ffmpeg build has no fontconfig config, so libass would fall
    # back to a default face instead of the caption font.
    fonts = CFG["captions"]["ass"]["fontsdir"].replace("\\", "/").replace(":", "\\:")
    g.append(f"[{last}]subtitles=captions.ass:fontsdir='{fonts}',format=yuv420p[vout]")

    m_in = None
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        m_in = k
    g += audio_graph(segs, v_in, m_in, total, loud)

    graph = proj / "render.graph"
    graph.write_text(";\n".join(g), encoding="utf-8")
    out.parent.mkdir(exist_ok=True)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", *inputs,
         "-/filter_complex", graph.name, "-map", "[vout]", "-map", "[aout]",
         "-r", str(FPS), *ex["video"], *ex["audio"], "-movflags", "+faststart",
         "-t", f"{total:.3f}", str(out)], cwd=proj)


def render_openfilm(proj: Path, out: Path) -> None:
    ex = CFG["export"]
    npx = shutil.which("npx") or "npx"
    run([npx, "-y", "openfilm@latest", "render", f"--loudness={ex['loudness_lufs']}",
         "--fps", str(FPS), "--out", "openfilm-render.mp4"], cwd=proj)
    out.parent.mkdir(exist_ok=True)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", "openfilm-render.mp4",
         "-r", str(FPS), *ex["video"], *ex["audio"], "-movflags", "+faststart", str(out)], cwd=proj)


# ----------------------------------------------------------------- main
def render_into(out: Path, work: Path, render) -> None:
    """Render beside the old video, then swap it in. ffmpeg -y would overwrite `out`
    in place, which also damages its hardlinked copy in finished/."""
    candidate = work / f"{out.stem}.rendering.mp4"
    render(candidate)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        candidate.replace(out)
    except OSError as e:
        sys.exit(f"could not replace {out.name} ({e}). Close it and build again; "
                 f"the new render is in {candidate}")


def list_finished(engine: str) -> None:
    """Show new renders in finished/ (factory.py)."""
    if engine != "none":
        for warning in refresh_finished():
            print(f"  WARNING  {warning}")


def build_each(todo: list[Path], build) -> list[str]:
    """Build every video; return the names that failed."""
    failed = []
    for raw in todo:
        print(f"> {raw.relative_to(ROOT) if raw.is_relative_to(ROOT) else raw}")
        try:
            build(raw)
        except SystemExit as e:
            print(f"  FAILED  {e}")
            failed.append(raw.name)
        except subprocess.CalledProcessError as e:
            print(f"  FAILED  {e}")
            failed.append(raw.name)
    return failed


def build_one(content: Path, dirs: dict[str, Path], raw: Path, args) -> None:
    name = args.name or raw.stem
    tr = dirs["transcripts"] / f"{raw.stem}.json"
    if not tr.exists():
        sys.exit(f"no transcript {tr.relative_to(ROOT)}: run "
                 f'python batch_transcribe.py "{episode_name(content)}" first')
    words = json.loads(tr.read_text(encoding="utf-8"))
    info = probe(raw)
    fx_engine = args.engine == "remotion"
    if fx_engine and (args.no_plan or args.insert):
        sys.exit("--engine remotion needs a reviewed plan and does not take --insert yet")
    piece = getattr(args, "piece", False)
    if not fx_engine and (info["width"], info["height"]) != (W, H):
        print(f"  note: source is {info['width']}x{info['height']}; it is scaled and padded "
              f"to {W}x{H}, never cropped")

    plan = None
    if not args.no_plan:
        plan, err = load_plan(dirs["plans"] / f"{raw.stem}.json", len(words), args.draft_ok)
        if err:
            print(f"  skip {raw.name}: {err}")
            return
    emphasis = set(plan.get("emphasis", [])) if plan else set()
    env = Envelope(raw, info["has_audio"])
    segs = plan_cuts(words, info["duration"], order_blocks(len(words), plan), env)
    if not segs:
        print(f"  skip {raw.name}: no speech found in the transcript")
        return
    total = film_length(segs)
    if not args.no_punch:
        plan_framing(segs, raw, info)

    look, events, foot, moods = None, [], [], []
    if plan and plan.get("footage") and not fx_engine:
        print("  note: footage ignored (needs --engine remotion)")
    if plan and plan.get("moods") and not fx_engine:
        print("  note: moods ignored (needs --engine remotion)")
    if fx_engine:
        from fx.effects import EffectError, check_effects, missing_assets, resolve_effects
        from fx.footage import FootageError, load_record, resolve_footage, save_record, sync
        from fx.looks import LookError, load_presets, resolve_look
        from fx.moods import MoodError, load_moods, resolve_moods
        from fx.status import move, read_status, update_record
        try:
            look = resolve_look(args.look or plan.get("look"), load_presets())
            events = resolve_effects(plan, words, segs)
            moments = sync(load_record(content, raw.stem), plan)
            if moments:
                save_record(content, raw.stem, moments)
            foot = resolve_footage(plan, words, segs, moments)
            moods = resolve_moods(plan, words, segs, load_moods())
        except (LookError, EffectError, FootageError, MoodError) as e:
            print(f"  skip {raw.name}: {e}")
            return
        if problems := check_effects(events + foot, total):
            sys.exit(f"{raw.name}: fix the effects in the plan:\n  " + "\n  ".join(problems))
        missing = missing_assets(events, content)
        if look["backdrop"] == "image" and not (content / look["image"]).is_file():
            missing.insert(0, look["image"])
        wanted = ", ".join(f"{episode_name(content)}/{m}" for m in missing)
        unapproved = [f"footage {f.number} ({f.query})" for f in foot
                      if not f.file or not (content / f.file).is_file()]
        waiting = ([f"picture(s) missing: {wanted}"] if missing else []) + (
            [f"not approved (run footage.py): {', '.join(unapproved)}"] if unapproved else [])
        if plan.get("reviewed"):
            state = read_status(content, name)
            if state == "transcribed":
                state = move(content, name, "planned")
            if state == "planned":
                state = move(content, name, "reviewed")
            if waiting:
                if state == "reviewed":
                    move(content, name, "waiting_assets")
                print(f"  waiting  {raw.name}: {'; '.join(waiting)}")
                return
        elif waiting:
            sys.exit("; ".join(waiting))

    music = Path(args.music).resolve() if args.music else None
    beats = None
    if args.beats == "auto":
        if not music:
            sys.exit("--beats auto needs --music")
        beats = detect_beats(music)
    elif args.beats:
        beats = json.loads(Path(args.beats).read_text(encoding="utf-8"))

    proj = make_project(dirs["projects"], name)
    footage = f"assets/{raw.name}"
    link_or_copy(raw, proj / footage)
    voice = "assets/voice.wav"
    polish_voice(raw, proj / voice, info["has_audio"], info["duration"])
    music_rel = None
    if music:
        music_rel = f"assets/music/{music.name}"
        link_or_copy(music, proj / music_rel)

    overlays = [] if fx_engine else plan_broll(segs, beats) + plan_inserts(args.insert, proj)
    cues = plan_captions(words, segs, emphasis)
    mclips = music_clips(segs, cues, total) if music else []
    write_vtt(cues, proj / "captions.vtt")
    write_ass(cues, proj / "captions.ass")
    write_film(proj, footage, voice, segs, overlays, music_rel, mclips)

    edit = {
        "source": str(raw.relative_to(ROOT)) if raw.is_relative_to(ROOT) else str(raw),
        "source_seconds": round(info["duration"], 3),
        "film_seconds": total,
        "removed_seconds": round(info["duration"] - total, 3),
        "plan": (f"work/plans/{raw.stem}.json (reviewed: {plan.get('reviewed')})" if plan else None),
        "hook": plan.get("hook") if plan else None,
        "segments": [s.__dict__ for s in segs],
        "overlays": [o.__dict__ for o in overlays],
        "beats": beats[:200] if beats else None,
        "captions": len(cues),
    }
    (proj / "edit.json").write_text(json.dumps(edit, indent=1), encoding="utf-8")
    faces = sum(s.face for s in segs)
    print(f"framing  {sum(s.zoom > 1 for s in segs)}/{len(segs)} segments punched in, "
          f"face found in {faces}/{len(segs)}" + ("" if faces else " (fallback anchor)"))
    print(f"project  {proj.relative_to(ROOT)}  {len(segs)} segments, "
          f"{info['duration']:.1f}s -> {total:.1f}s, {len(overlays)} overlays, {len(cues)} cues")

    # A piece is one part of a hand-made reel: no captions (the reel draws its own), and it
    # stays in the project folder instead of final/ (work/projects/<name>/piece.mp4).
    out = proj / "piece.mp4" if piece else dirs["final"] / f"{name}.mp4"
    if args.engine == "ffmpeg":
        render_into(out, dirs["work"], lambda target: render_ffmpeg(proj, raw, segs, overlays, music, target))
    elif args.engine == "openfilm":
        render_into(out, dirs["work"], lambda target: render_openfilm(proj, target))
    elif fx_engine:
        from fx.pipeline import render_remotion
        from fx.qc import dark_faces, publish
        candidate = proj / ".fx" / "final.mp4"
        cutout = render_remotion(content, proj, raw, segs, [] if piece else cues, events, look, music,
                                 candidate, foot, moods)
        floor = CFG["fx"]["face_luma_floor"]
        dark = dark_faces(candidate, floor, total, skip=[(f.start, f.end) for f in foot],
                          low=[(m.start, m.end) for m in moods], low_floor=CFG["fx"]["mood_face_luma_floor"])
        rejected = publish(candidate, out, dark, dirs["work"] / f"{name}.rejected.mp4")
        if dark:
            if moods:
                floor = f"{floor}, {CFG['fx']['mood_face_luma_floor']} in a mood"
            sys.exit(f"face too dark (floor {floor}) at " + ", ".join(f"{t}s ({v})" for t, v in dark)
                     + f"\nkept as {rejected.relative_to(ROOT)}: use a brighter look or more light")
        if plan.get("reviewed"):
            move(content, name, "built")
            update_record(content, name, look=look["name"], cutout=cutout, effects=[e.name for e in events],
                          hook=plan.get("hook"), seconds=total, footage=[f.file for f in foot],
                          moods=[m.name for m in moods],
                          first_3s=[e.name for e in events if e.start < 3] or ["captions only"])
    if args.engine != "none":
        got = probe(out)
        print(f"output   {out.relative_to(ROOT)}  {got['width']}x{got['height']}  "
              f"{got['duration']:.2f}s  {report_loudness(out)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="raw talking head -> finished 9:16 short")
    ap.add_argument("project", nargs="?", help='"Project/Episode", e.g. "Why ME/Reel1"')
    ap.add_argument("raw", nargs="?", help="video file name in the episode's raw/, or a path")
    ap.add_argument("--all", action="store_true",
                    help="every raw video with a transcript and no final video yet")
    ap.add_argument("--name", help="project / output name (default: raw file stem)")
    ap.add_argument("--no-plan", action="store_true",
                    help="skip the content-aware plan: silence and filler cuts only")
    ap.add_argument("--no-punch", action="store_true", help="no punch-in framing (rules.md rule 3)")
    ap.add_argument("--draft-ok", action="store_true",
                    help="use an edit plan that is not reviewed yet (tests only)")
    ap.add_argument("--music", help="music bed (ducked under the voice)")
    ap.add_argument("--beats", help="'auto' (detect from --music) or a JSON list of seconds")
    ap.add_argument("--insert", action="append", default=[],
                    help="code-generated cutaway FILE@SECONDS (under 6 s), repeatable")
    ap.add_argument("--engine", choices=["ffmpeg", "openfilm", "remotion", "none"], default="ffmpeg")
    ap.add_argument("--look", help="remotion engine: look preset for this build (overrides the plan)")
    ap.add_argument("--piece", action="store_true",
                    help="remotion engine: build a part of a hand-made reel, without captions, "
                         "into work/projects/<name>/piece.mp4 instead of final/")
    ap.add_argument("--link-template", action="store_true", help="refresh template-short/assets/broll")
    args = ap.parse_args()

    if args.link_template:
        link_template()
        return 0
    if args.piece and args.engine != "remotion":
        ap.error("--piece needs --engine remotion")
    if not args.project:
        ap.error('give an episode, e.g. "Why ME/Reel1"')
    content = resolve_episode(args.project)
    dirs = ensure_layout(content)

    if args.all:
        if args.name or args.insert:
            ap.error("--name and --insert apply to one video, not --all")
        todo = [v for v in raw_videos(content)
                if (dirs["transcripts"] / f"{v.stem}.json").exists()
                and not (dirs["final"] / f"{v.stem}.mp4").exists()]
        if not todo:
            print(f"Nothing to build in {episode_name(content)}: no transcribed video without a final video.")
        failed = build_each(todo, lambda raw: build_one(content, dirs, raw, args))
        list_finished(args.engine)
        if failed:
            print(f"\n{len(failed)} of {len(todo)} failed: {', '.join(failed)}")
            return 1
        return 0

    if not args.raw:
        ap.error("give a video in the episode's raw/ or use --all")
    raw = Path(args.raw)
    if not raw.is_file():
        raw = dirs["raw"] / args.raw
    if not raw.is_file():
        sys.exit(f"no video {args.raw} (looked in {dirs['raw'].relative_to(ROOT)})")
    build_one(content, dirs, raw.resolve(), args)
    list_finished(args.engine)
    return 0

if __name__ == "__main__":
    sys.exit(main())
