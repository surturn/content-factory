"""Whiteboard foley for the Ep3 reels: every stroke, magnet and eraser on the board makes a sound.

Usage: python tools/foley.py <events.json> <beats.json> <reel_seconds> <out.wav>

events.json comes from `node core/render/events.mjs ep3-wb --q "part=1&beat=L01"` (times are reel
time). Only the insert windows of beats.json get sound. numpy + the standard library only.

Sound recipe (Whiteboard Explainer, STYLE.md section 7):
- stroke / write / dash: felt-on-gloss hiss (2 to 7.5 kHz) plus body (0.5 to 1.5 kHz), enveloped
  by the stroke's own speed curve, stick-slip grains, a nib tick at the start, the dry-erase squeak
  on some long strokes; each pen sounds slightly different; pan follows the pen on screen.
- magnet: click + metal modes + a low board thump. eraser: felt rub following its zig-zag.
- a very low room tone inside the inserts, so the gaps between strokes are not digital silence.
"""
import json
import math
import sys
import wave

import numpy as np

SR = 48000
RNG = np.random.default_rng(3)


def band(n, lo, hi, rng=RNG):
    """band-limited noise, soft edges, unit RMS"""
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.clip((f - lo * 0.8) / (lo * 0.4), 0, 1) * np.clip((hi * 1.2 - f) / (hi * 0.4), 0, 1)
    y = np.fft.irfft(X * m, n)
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-9)


def lp_noise(n, fc, rng=RNG):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    y = np.fft.irfft(X * (f < fc), n)
    return y / (np.abs(y).max() + 1e-9)


# long pre-made beds per pen, sliced at random offsets (fast, never the same twice)
BED = 12 * SR
PENS = {"k": 1.0, "k2": 1.07, "y": 0.9, "r": 1.13}
HISS = {p: band(BED, 2000 * k, 7500 * k) for p, k in PENS.items()}
BODY = {p: band(BED, 500 * k, 1500 * k) for p, k in PENS.items()}
GRAIN = lp_noise(BED, 35)
RUB = band(BED, 250, 2200)
RUBHI = band(BED, 2000, 5000)
ROOM = band(BED, 80, 600)


def take(buf, n, seed):
    o = int((math.sin(seed * 12.9898) * 43758.5453) % 1 * (len(buf) - n - 1))
    return buf[o:o + n]


def env_ad(n, a=0.004, r=0.012):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, min(na, n))[:min(na, n)]
    e[-nr:] *= np.linspace(1, 0, min(nr, n))[-min(nr, n):] if n >= nr else 1
    return e


def stroke(ev, i):
    d = max(0.03, ev.get("dur", 0.05))
    n = int(d * SR)
    pen = ev.get("pen", "k")
    pen = pen if pen in PENS else "k"
    u = np.linspace(0, 1, n)
    speed = (1 - 0.8 * np.cos(2 * np.pi * u)) / 1.8              # the engine's slow-fast-slow hand
    amp = speed ** 0.7 * env_ad(n)
    grain = 1 + 0.55 * take(GRAIN, n, i * 1.7)
    kind = ev["type"]
    lvl = {"stroke": 1.0, "write": 0.78, "dash": 0.8, "tap": 0.55}.get(kind, 0.8)
    lvl *= min(1.25, 0.75 + ev.get("len", 100) / 900)
    y = (0.8 * take(HISS[pen], n, i) + 0.45 * take(BODY[pen], n, i + 0.5)) * amp * grain * lvl * 0.22
    # nib tick where the felt lands
    nt = int(0.004 * SR)
    tick = take(HISS[pen], nt, i + 0.9) * np.exp(-np.linspace(0, 6, nt)) * 0.35
    y[:nt] += tick[:min(nt, n)]
    # dry-erase squeak on some long strokes
    h = (math.sin(i * 78.233) * 43758.5453) % 1
    if kind == "stroke" and ev.get("len", 0) > 350 and h < 0.3:
        f0 = 1500 + 1100 * ((h * 7.1) % 1)
        vib = 1 + 0.02 * np.sin(2 * np.pi * (7 + 6 * h) * u * d)
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        se = np.clip(np.sin(np.pi * u) * 1.6 - 0.4, 0, 1)
        y += 0.06 * np.sin(ph) * se
    return y


def magnet(ev, i):
    big = ev.get("size") == "card"
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    nc = int(0.0015 * SR)
    y[:nc] += band(nc + 64, 3000, 9000)[:nc] * 0.9
    for f, a, dk in [(1850, .5, .06), (3120, .35, .04), (4740, .25, .03)]:
        y += a * np.sin(2 * np.pi * f * t) * np.exp(-t / dk) * 0.5
    y += (0.9 if big else 0.6) * np.sin(2 * np.pi * 85 * t) * np.exp(-t / 0.08)
    return y * (1.0 if big else 0.8) * 0.5


def eraser(ev, i):
    d = ev.get("dur", 0.5)
    n = int(d * SR)
    u = np.linspace(0, 1, n)
    am = np.abs(np.sin(np.pi * 4 * u)) ** 0.5 * env_ad(n, 0.02, 0.05)
    return (0.9 * take(RUB, n, i) + 0.3 * take(RUBHI, n, i + 0.3)) * am * 0.16


def pan_gain(sx):
    p = np.clip((sx / 1080 - 0.5) * 1.6, -0.8, 0.8)
    a = (p + 1) * np.pi / 4
    return math.cos(a), math.sin(a)


def main():
    evp, beatsp, total, outp = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    ev = json.load(open(evp, encoding="utf-8"))["ev"]
    beats = json.load(open(beatsp, encoding="utf-8"))
    wins = [(b["tl_start"], b["tl_start"] + b["dur"]) for b in beats if b["type"] == "mg"]
    inside = lambda t: any(a - 1e-3 <= t < b for a, b in wins)
    N = int(total * SR) + SR
    L, R = np.zeros(N), np.zeros(N)
    counts = {}
    for i, e in enumerate(ev):
        t = e["t"]
        if not inside(t):
            continue
        k = e["type"]
        if k in ("stroke", "write", "dash", "tap"):
            y = stroke(e, i)
        elif k == "magnet":
            y = magnet(e, i)
        elif k == "erase":
            y = eraser(e, i)
        else:
            continue
        counts[k] = counts.get(k, 0) + 1
        gl, gr = pan_gain(e.get("sx", 540))
        s = int(t * SR)
        m = min(len(y), N - s)
        L[s:s + m] += y[:m] * gl
        R[s:s + m] += y[:m] * gr
    # room tone inside the inserts (about -58 dBFS), with short fades at the window edges
    for a, b in wins:
        s, e2 = int(a * SR), int(b * SR)
        n = e2 - s
        bed = np.tile(ROOM, n // len(ROOM) + 1)[:n] * 10 ** (-58 / 20) * env_ad(n, 0.01, 0.01)
        L[s:e2] += bed
        R[s:e2] += bed
    peak = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    g = 10 ** (-6 / 20) / peak                                   # peak at -6 dBFS; the mix sets the level
    st = np.stack([L * g, R * g], 1)[:int(total * SR)]
    with wave.open(outp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())
    print("foley", counts, "->", outp)


if __name__ == "__main__":
    main()
