"""Lucklotter Ep1 audio: places the VO, synthesises the music bed and SFX (numpy only, no
third-party audio), mixes and normalises to -14 LUFS.

Outputs (edit/Ep1 root): VO_v6.wav, music_sfx_v6.wav, audio/mix_v6.wav
v6: config times are v5 film time; UNWARP moves them onto the voice-led v6 timeline.
Run: python tools/audio.py   (needs audio/vo/lines.json from tools/vo.py)
"""
import json, os, re, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import *  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SR = 48000
N = int(round(SR * DUR))
rng = np.random.default_rng(11)


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def save(p, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                    "-c:a", "pcm_s24le", p], input=x.astype(np.float32).tobytes(), check=True)


def db(x):
    return 10 ** (x / 20)


def place(buf, sig, t, gain=1.0):
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    i = int(round(t * SR))
    j = min(N, i + len(sig))
    if j > i:
        buf[i:j] += sig[: j - i] * gain


def shape(x, lo=None, hi=None, tilt=0.0):
    """Gentle FFT filter: 2nd-order-like high/low pass magnitude plus 1/f^tilt."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    f[0] = 1.0
    H = np.ones_like(f)
    if lo:
        H *= 1 / (1 + (lo / f) ** 4) ** 0.5
    if hi:
        H *= 1 / (1 + (f / hi) ** 4) ** 0.5
    if tilt:
        H *= f ** (-tilt)
    y = np.fft.irfft(X * H, len(x))
    return y / (np.abs(y).max() + 1e-12)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ---------------------------------------------------------------- music bed
def pluck(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for h in range(1, 14):
        f = freq * h * (1 + 0.0004 * h * h)
        if f > SR / 2.4:
            break
        a = (1 / h ** 1.15) * abs(np.sin(np.pi * h * 0.18))
        dec = 1.5 + 0.8 * h ** 1.2
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-dec * t)
    return y * np.minimum(1, t / 0.004)


def music():
    bpm = 80
    beat = 60 / bpm
    bar = 4 * beat
    chords = [(50, 57, 61, 66), (47, 54, 57, 62), (43, 50, 54, 59), (45, 52, 57, 61)]  # Dmaj7 Bm7 Gmaj7 A
    pattern = [0, 1, 2, 3, 2, 1, 3, 2]
    L = np.zeros(N)
    R = np.zeros(N)
    nbars = int(DUR / bar) + 1
    for b in range(nbars):
        ch = chords[b % 4]
        t0 = b * bar
        for k, idx in enumerate(pattern):
            t = t0 + k * beat / 2 + rng.normal(0, 0.006)
            if t >= DUR or t < 0:
                continue
            amp = (0.9 if idx == 0 else 0.5) * rng.uniform(0.85, 1.05)
            s = pluck(midi(ch[idx]), 1.8) * amp
            pan = (-0.25, 0.1, 0.3, -0.1)[idx]
            i = int(t * SR)
            j = min(N, i + len(s))
            L[i:j] += s[: j - i] * (1 - max(pan, 0))
            R[i:j] += s[: j - i] * (1 + min(pan, 0))
        # pad: soft sustained chord an octave up, slow attack
        n = int((bar + 0.6) * SR)
        tt = np.arange(n) / SR
        env = np.minimum(1, tt / 0.9) * np.minimum(1, np.maximum(0, (bar + 0.6 - tt) / 0.6))
        pad = np.zeros(n)
        for m in ch[1:]:
            for det in (-0.0016, 0.0016):
                pad += np.sin(2 * np.pi * midi(m + 12) * (1 + det) * tt + rng.uniform(0, 6.28))
        pad *= env * 0.035
        i = int(t0 * SR)
        j = min(N, i + n)
        if j > i:
            L[i:j] += pad[: j - i]
            R[i:j] += pad[: j - i]
        # soft pulse: low thump on beats 1 and 3, brushed shaker on the off-beats
        for k in range(4):
            tb = t0 + k * beat
            if tb >= DUR:
                break
            if k in (0, 2):
                n2 = int(0.35 * SR)
                t2 = np.arange(n2) / SR
                ph = 2 * np.pi * np.cumsum(52 + 40 * np.exp(-t2 / 0.03)) / SR
                th = np.sin(ph) * np.exp(-t2 / 0.11) * 0.55
                place_lr(L, R, th, tb)
            sh = shape(rng.normal(0, 1, int(0.05 * SR)), lo=4000, hi=11000)
            sh *= np.exp(-np.arange(len(sh)) / SR / 0.012) * 0.07
            place_lr(L, R, sh, tb + beat / 2, pan=0.2)
    return np.stack([L, R], 1)


def place_lr(L, R, s, t, pan=0.0):
    i = int(round(t * SR))
    j = min(N, i + len(s))
    if j > i:
        L[i:j] += s[: j - i] * (1 - max(pan, 0))
        R[i:j] += s[: j - i] * (1 + min(pan, 0))


def ramp(t, a, b):
    return np.clip((t - a) / (b - a), 0, 1)


# ---------------------------------------------------------------- SFX
def page_flip():
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    s = shape(rng.normal(0, 1, n), lo=900, hi=7000)
    env = np.minimum(1, t / 0.018) * np.exp(-t / 0.07) * (1 + 0.5 * np.sin(2 * np.pi * rng.uniform(25, 40) * t))
    return s * env


def ping():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, d in ((1318.5, 0.0), (1975.5, 0.09)):
        tt = np.clip(t - d, 0, None)
        g = (t >= d) * np.minimum(1, tt / 0.003) * np.exp(-tt / 0.22)
        out += (np.sin(2 * np.pi * f * tt) + 0.22 * np.sin(4 * np.pi * f * tt)) * g
    return out / np.abs(out).max()


def tap():
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    s = shape(rng.normal(0, 1, n), lo=2000, hi=9000) * np.exp(-t / 0.005)
    s += 0.6 * np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.009)
    return s / np.abs(s).max()


def swoosh():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    s = shape(rng.normal(0, 1, n), lo=500, hi=4500) * np.sin(np.pi * t / t[-1]) ** 2
    return s / np.abs(s).max()


def bell():
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d, a, k in ((0.0, 1.0, 1.0), (0.12, 0.5, 1.012), (0.27, 0.28, 0.994)):
        tt = np.clip(t - d, 0, None)
        on = (t >= d) * np.minimum(1, tt / 0.002)
        for r, pa, dec in ((1.0, 1.0, 1.3), (2.0, 0.3, 0.9), (2.76, 0.5, 0.7), (5.4, 0.22, 0.4)):
            out += a * pa * np.sin(2 * np.pi * 1480 * k * r * tt) * np.exp(-tt / dec) * on
    return out / np.abs(out).max()


def measure(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])
    return I, TP


def main():
    narr = json.load(open("audio/vo/lines.json"))
    tt = np.arange(N) / SR

    vo = np.zeros((N, 2))
    place(vo, load(narr["wav"]), 0.0)                 # continuous narration, already on the timeline
    vo_peak = np.abs(vo).max()
    active = np.abs(vo).max(1) > 0.02 * vo_peak
    vo_rms = np.sqrt(np.mean(vo[active] ** 2))

    # music, level, sections, ducking
    m = music()
    seg = (tt > UNWARP(COLD)) & (tt < UNWARP(COLD + 20.0))
    m *= vo_rms * db(-15) / np.sqrt(np.mean(m[seg] ** 2))
    U = lambda ab: (UNWARP(ab[0]), UNWARP(ab[1]))
    env = ramp(tt, *U(MUSIC_START))
    env *= 1 - ramp(tt, *U(MUSIC_OUT)) + ramp(tt, *U(MUSIC_IN))
    env *= 1 - ramp(tt, *U(MUSIC_END))
    win = np.hanning(int(0.35 * SR))
    win /= win.sum()
    duck = np.convolve(active.astype(float), win, "same")
    env *= 1 - 0.45 * np.clip(duck, 0, 1)
    m *= env[:, None]

    sfx = np.zeros((N, 2))
    # room tone in the shop, street air on F7
    pink = shape(rng.normal(0, 1, N), lo=60, hi=1500, tilt=0.5)
    street = shape(rng.normal(0, 1, N), lo=80, hi=2500, tilt=0.8)
    shop_mask = 1 - ramp(tt, UNWARP(S(31.85)), UNWARP(S(32.0))) + ramp(tt, UNWARP(S(35.95)), UNWARP(S(36.1)))
    sfx += (pink * vo_rms * db(-36) * shop_mask)[:, None]
    sfx += (street * vo_rms * db(-27) * (1 - shop_mask))[:, None]
    for i, ft in enumerate(FLIP_TS):
        place(sfx, page_flip(), UNWARP(ft), vo_peak * db(-15 - 2 * (i % 2)))
    place(sfx, ping(), UNWARP(PING_T), vo_peak * db(-11))
    place(sfx, swoosh(), UNWARP(SENT_T) - 0.1, vo_peak * db(-22))
    b = bell()
    place(sfx, np.stack([b * 0.85, b], 1), UNWARP(BELL_T), vo_peak * db(-9))
    mus_sfx = m + sfx

    mix = vo + mus_sfx
    os.makedirs("audio", exist_ok=True)
    save("audio/_premix.wav", mix)
    I0, _ = measure("audio/_premix.wav")
    gain = db(TARGET_LUFS - I0)
    for attempt in range(3):
        save("audio/_gain.wav", mix * gain)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "audio/_gain.wav", "-af",
                        f"alimiter=limit={db(LIMIT_DB - 0.4):.4f}:attack=3:release=60:level=0",
                        "-c:a", "pcm_s24le", "audio/mix_v6.wav"], check=True)
        I, TP = measure("audio/mix_v6.wav")
        if abs(I - TARGET_LUFS) <= 0.15:
            break
        gain *= db(TARGET_LUFS - I)
    save("VO_v6.wav", vo * gain)
    save("music_sfx_v6.wav", mus_sfx * gain)
    for p in ("audio/_premix.wav", "audio/_gain.wav"):
        os.remove(p)
    print(f"mix: {I:.2f} LUFS integrated, true peak {TP:.2f} dBTP (gain {20*np.log10(gain):+.2f} dB)")


if __name__ == "__main__":
    main()
