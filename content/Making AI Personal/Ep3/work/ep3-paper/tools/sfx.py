"""Sound effects for the Ep3 Part 3 paper-desk reel, matched to what happens on screen.

Sydney's brief (2026-12-12): no scribbling sounds; effects that fit each moment. Every sound is
synthesised here (numpy only), so there is nothing to license. Events come from src/scene.json,
the same spec the film is rendered from, so picture and sound cannot drift apart.

  photo card lands      paper slide, then a soft tap as it settles
  label / mono text     quiet typewriter keys, one per character (a short run, not the captions)
  dark label            a heavier key run and a low thunk
  big number            a pop; counters tick up and land on a small bell
  bar / supply segment  a short rising air sweep, a click when it stops
  strike-through        a quick zip
  hand-drawn circle     a soft swoosh (no pen sound)
  timeline / chart      sweep for the line, ticks for the marks, a pop and a slide for the marker
  "?" box               a low pop
  camera pan            low air whoosh; the final pull-back a longer rising whoosh
  on-camera pieces      a paper rip where the tear transitions start each piece

  hook text landing     a low hit with a short tail (rip:<t> and hit:<t> are given in reel seconds)

Usage: python tools/sfx.py <reel_seconds> <vo_start_in_reel> <out.wav> [rip:<t> ...] [hit:<t> ...]
"""
import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
RNG = np.random.default_rng(11)
HERE = Path(__file__).resolve().parent.parent
SCENE = json.loads((HERE / "src" / "scene.json").read_text(encoding="utf-8"))


def noise(n):
    return RNG.standard_normal(n)


def bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo * 0.7) / (lo * 0.6 + 1), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.6), 0, 1)
    return np.fft.irfft(X * m, len(x))


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def env(n, a, r, shape=2.0):
    """attack a seconds, exponential-ish release over the rest"""
    t = np.arange(n) / SR
    up = np.clip(t / max(a, 1e-4), 0, 1)
    down = np.clip(1 - (t - a) / max(n / SR - a, 1e-4), 0, 1) ** shape
    return up * np.where(t < a, 1, down)


def sweep_noise(dur, f0, f1, lo_mul=0.5):
    """noise whose band slides from f0 to f1 (done in short frames)"""
    n = int(dur * SR)
    out = np.zeros(n)
    fr = 1024
    src = noise(n + fr)
    for i in range(0, n, fr // 2):
        k = i / max(n, 1)
        fc = f0 * (f1 / f0) ** k
        seg = bandpass(src[i:i + fr], fc * lo_mul, fc * 1.6) * np.hanning(fr)
        out[i:i + fr] += seg[: max(0, min(fr, n - i))] if i + fr > n else seg
    return norm(out)


def click(freq=3200, dur=0.012):
    n = int(dur * SR)
    return norm(bandpass(noise(n), freq * 0.6, freq * 1.6)) * env(n, 0.0008, dur, 3)


def tap(dur=0.09):
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * math.pi * (140 + 60 * np.exp(-t * 60)) * t) * np.exp(-t * 45)
    return norm(body) * 0.9 + pad(click(1800, 0.01), n) * 0.35


def pad(x, n):
    y = np.zeros(n)
    y[: min(n, len(x))] = x[:n]
    return y


def pop(f0=900, f1=260, dur=0.08):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.002, dur, 2.5)


def bell(f=1320, dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sum(a * np.sin(2 * math.pi * f * m * t) * np.exp(-t * d) for a, m, d in
            [(1, 1, 6), (0.5, 2.01, 9), (0.25, 3.03, 14), (0.12, 4.2, 20)])
    return norm(y) * env(n, 0.003, dur, 1.0)


def slide(dur=0.38):
    """paper sliding over paper: mid-high noise, swell then fade"""
    n = int(dur * SR)
    y = bandpass(noise(n), 900, 6500)
    return norm(y) * (np.sin(np.linspace(0, math.pi, n)) ** 1.4)


def whoosh(dur=0.55, f0=250, f1=1400):
    n = int(dur * SR)
    return sweep_noise(dur, f0, f1, 0.4) * (np.sin(np.linspace(0, math.pi, n)) ** 1.8)


def zip_(dur=0.2):
    return sweep_noise(dur, 5200, 1400, 0.5) * env(int(dur * SR), 0.01, dur, 1.5)


def rip(dur=0.62):
    """paper tear: band noise chopped by fibre crackle"""
    n = int(dur * SR)
    base = norm(bandpass(noise(n), 700, 7000))
    crackle = np.zeros(n)
    for _ in range(int(dur * 260)):
        i = RNG.integers(0, n - 200)
        crackle[i:i + 200] += RNG.uniform(0.4, 1) * np.exp(-np.arange(200) / 30)
    am = np.clip(np.convolve(crackle, np.ones(120) / 120, "same"), 0, None)
    am = am / (am.max() + 1e-9)
    shape = np.clip(np.linspace(0, 1, n) * 6, 0, 1) * np.clip((1 - np.linspace(0, 1, n)) * 3, 0, 1)
    return norm(base * (0.35 + am) * shape)


def keys(nchar, cps=30, level=1.0):
    """typewriter-ish keys, one per character, small random timing and pitch"""
    n = int((nchar / cps + 0.05) * SR)
    y = np.zeros(n)
    for i in range(nchar):
        at = int((i / cps + RNG.uniform(-0.004, 0.004)) * SR)
        c = click(RNG.uniform(2400, 4200), 0.009) * RNG.uniform(0.5, 1.0)
        at = max(0, min(at, n - len(c)))
        y[at:at + len(c)] += c
    return y * level


class Mix:
    def __init__(self, dur):
        self.y = np.zeros(int(dur * SR) + SR)

    def add(self, t, sig, gain_db):
        i = int(round(t * SR))
        if i < 0:
            sig, i = sig[-i:], 0
        j = min(len(self.y), i + len(sig))
        self.y[i:j] += sig[: j - i] * 10 ** (gain_db / 20)


def main():
    reel, vo0, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    marks = [a.split(":") for a in sys.argv[4:]]
    rips = [float(v) for k, v in marks if k == "rip"]
    hits = [float(v) for k, v in marks if k == "hit"]
    m = Mix(reel)
    T = lambda t: vo0 + t  # film time -> reel time
    n_events = 0
    for beat, els in SCENE["panels"].items():
        for e in els:
            if e.get("silent"):
                continue
            t = T(e["t"])
            ty = e["type"]
            if ty == "card":
                m.add(t, slide(0.4), -14)
                m.add(t + 0.42, tap(), -15)
            elif ty == "label":
                txt = e["text"].replace(" ", "")
                m.add(t + 0.05, keys(min(len(txt), 14), 30), -20 if not e.get("dark") else -17)
                if e.get("dark"):
                    m.add(t, pop(220, 90, 0.12), -13)
            elif ty == "mono":
                m.add(t, keys(min(len(e["text"].replace(" ", "")), 8), 32), -26)
            elif ty == "big":
                m.add(t, pop(), -13)
                c = e.get("count")
                if c:
                    steps = min(12, c["to"])
                    for k in range(1, steps + 1):
                        x = 1 - (1 - k / steps) ** (1 / 3)  # same ease-out as the counter
                        m.add(t + c["dur"] * x, click(2600 + 90 * k, 0.01), -21)
                    m.add(t + c["dur"] + 0.02, bell(1320), -19)
                elif e.get("hl"):
                    m.add(t + 0.15, bell(1760, 0.45), -25)
            elif ty == "bar":
                d = e.get("dur", 0.5)
                m.add(t, whoosh(d + 0.1, 400, 2200), -24)
                m.add(t + d, click(2000, 0.012), -22)
            elif ty == "stack":
                for s in e["segs"]:
                    if s.get("silent"):
                        continue
                    m.add(T(s["t"]), whoosh(s["dur"] + 0.15, 300, 1800), -20)
                    m.add(T(s["t"]) + s["dur"], pop(500, 200, 0.07), -17)
                if e.get("rest_label"):
                    m.add(T(e["rest_t"]), pop(700, 350, 0.07), -18)
            elif ty == "strike":
                m.add(t, zip_(), -17)
            elif ty == "circle":
                m.add(t, whoosh(0.5, 300, 900), -19)
            elif ty == "timeline":
                m.add(t, whoosh(0.5, 400, 1600), -24)
                for i in range(len(e["ticks"])):
                    m.add(t + 0.08 * i + 0.05, click(3000, 0.01), -24)
                m.add(T(e["marker_t"]), pop(800, 300, 0.08), -15)
                m.add(T(e["move_t"]), slide(0.55), -19)
                m.add(T(e["span_t"]), click(2400, 0.012), -19)
            elif ty == "qbox":
                m.add(t, pop(320, 110, 0.14), -11)
            elif ty == "chart":
                for st in ("stage1", "stage2"):
                    s = e[st]
                    m.add(T(s["t"]), whoosh(s["dur"], 260, 700 if st == "stage2" else 1200), -20)
            else:
                continue
            n_events += 1
    # camera pans between beats, then the pull-back
    beats = SCENE["beats"]
    for i in range(1, len(beats)):
        vertical = i % SCENE["panel"]["cols"] == 0
        m.add(T(beats[i]["start"] - 0.3), whoosh(0.62, 180, 900 if vertical else 1300), -22 if not vertical else -19)
    pb = SCENE["pullback"]
    m.add(T(pb["t"]), whoosh(pb["end"] - pb["t"] + 0.2, 150, 2400), -15)
    for r in rips:
        m.add(r, rip(), -13)
    for h in hits:
        m.add(h, pop(110, 42, 0.55), -9)
        m.add(h, whoosh(0.35, 120, 500), -20)
    y = m.y[: int(reel * SR)]
    y = y / (np.abs(y).max() + 1e-9) * 0.7
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print(f"{out}: {n_events} picture events, {len(beats) - 1} pans, pull-back, {len(rips)} rips, {len(hits)} hits")


if __name__ == "__main__":
    main()
