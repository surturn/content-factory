"""Lucklotter Ep1 rough cut: video builder.

Composites the 1080x1920 frame in Python (numpy, OpenCV, Pillow): square reframes of the five
landscape clips, shared grade, motion graphics (F5B chairs, F6 phone UI), overlays, captions and
grain, then pipes raw frames to NVENC and muxes the audio from tools/audio.py.

  python tools/build.py                 full render (both versions, graphics clips, SRT)
  python tools/build.py --frames 1,5,12 QC stills only, to check/
  HOOK=B python tools/build.py          alternate hook line (A default, B, C; obsolete, not drawn)

v6: the voice sets the timeline. Frame t (v6 film time) is rendered from v5 time WARP(t), so
footage, overlays and graphics stretch or tighten with the narration (tools/config.py, audio/vo/warp.json).
Captions run in v6 time straight from audio/vo/lines.json.
"""
import argparse, json, math, os, subprocess, sys, time
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import *  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
W, H = 1080, 1920
NF = int(round(DUR * FPS))
WY0, WY1 = 420, 1500                      # footage window
WALNUT, BRASS, CREAM = (43, 29, 20), (176, 141, 87), (243, 233, 215)
OXBLOOD, NEARBLACK = (107, 31, 31), (20, 16, 13)

HOOKS = {
    "A": ["Your best regular left 24 days ago.", "You didn't notice."],
    "B": ["Nobody cancels.", "They just stop coming."],
    "C": ["KES 20,800 walked out of your shop.", "No one said a word."],
}
HOOK = HOOKS[os.environ.get("HOOK", "A")]

# ------------------------------------------------------------------ helpers
_fc = {}


def F(name, size, wght=400):
    k = (name, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(f"fonts/{'PlayfairLnum' if name == 'Playfair' else name}.ttf", size)
        if name == "Inter":
            f.set_variation_by_axes([max(14, min(32, size)), wght])
        else:
            f.set_variation_by_axes([wght])
        _fc[k] = f
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def ease_io(u):
    u = clamp(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def fade(t, t0, t1, fi=0.25, fo=0.25):
    if t < t0 or t >= t1:
        return 0.0
    a = 1.0 if fi <= 0 else clamp((t - t0) / fi)
    b = 1.0 if fo <= 0 else clamp((t1 - t) / fo)
    return min(a, b)


def kf(t, pts):
    """Keyframe interpolation, smoothstep between keys."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def down(im, S=2):
    w, h = im.size
    return np.asarray(im.resize((w // S, h // S), Image.LANCZOS)).astype(np.float32)


def comp(dst, img, x, y, op=1.0, clip=None):
    """Alpha-composite straight-alpha RGBA float img onto float RGB dst at (x, y)."""
    if op <= 0:
        return
    h, w = img.shape[:2]
    x, y = int(round(x)), int(round(y))
    X0, Y0, X1, Y1 = clip or (0, 0, dst.shape[1], dst.shape[0])
    x0, y0, x1, y1 = max(x, X0), max(y, Y0), min(x + w, X1), min(y + h, Y1)
    if x0 >= x1 or y0 >= y1:
        return
    s = img[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4] * (op / 255.0)
    r = dst[y0:y1, x0:x1]
    r *= (1 - a)
    r += s[..., :3] * a


def comp_c(dst, img, cx, cy, op=1.0, clip=None):
    comp(dst, img, cx - img.shape[1] / 2, cy - img.shape[0] / 2, op, clip)


def text_img(lines, font, fill, spacing=1.22, tracking=0, shadow=0.55, blur=5, pad=18):
    if isinstance(lines, str):
        lines = [lines]
    asc, desc = font.getmetrics()
    lh = int(font.size * spacing)

    def lw(s):
        if not tracking:
            return font.getlength(s)
        return sum(font.getlength(c) for c in s) + tracking * (len(s) - 1)

    ws = [lw(s) for s in lines]
    bw = int(math.ceil(max(ws))) + 2 * pad
    bh = lh * (len(lines) - 1) + asc + desc + 2 * pad
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(lines):
        x = pad + (bw - 2 * pad - ws[i]) / 2
        y = pad + i * lh
        if tracking:
            for c in s:
                d.text((x, y), c, font=font, fill=fill)
                x += font.getlength(c) + tracking
        else:
            d.text((x, y), s, font=font, fill=fill)
    if shadow:
        a = im.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * shadow))
        sh = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        sh.putalpha(a)
        out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        out.alpha_composite(sh, (0, 3))
        out.alpha_composite(im)
        im = out
    return np.asarray(im).astype(np.float32)


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        cand = (cur + " " + w_).strip()
        if font.getlength(cand) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w_
    lines.append(cur)
    return lines


def wrap2(text, font, maxw):
    """Two balanced lines at most, prefer breaks after punctuation."""
    if font.getlength(text) <= maxw:
        return [text]
    words, best = text.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(font.getlength(a), font.getlength(b))
        if m <= maxw and words[i - 1][-1] in ".,":
            m -= 1000 if words[i - 1][-1] == "." else 300      # break after a full stop when it fits
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


# ------------------------------------------------------------------ static canvas pieces
def build_static():
    g = {}
    bg = np.empty((H, W, 3), np.float32)
    bg[:] = NEARBLACK
    yy = np.linspace(0, 1, H)[:, None, None]
    bg += (np.float32([12, 8, 5]) * np.exp(-((yy - 0.5) / 0.35) ** 2)).astype(np.float32)  # faint warm centre
    for y in (WY0 - 2, WY1 + 1):
        bg[y] = bg[y] * 0.7 + np.float32(BRASS) * 0.3
    tag = text_img("LUCKLOTTER", F("Inter", 20, 600), BRASS + (255,), tracking=10, shadow=0)
    comp_c(bg, tag, 540, 1640, op=0.32)
    bg[1640, 300:420] = bg[1640, 300:420] * 0.75 + np.float32(BRASS) * 0.25
    bg[1640, 660:780] = bg[1640, 660:780] * 0.75 + np.float32(BRASS) * 0.25
    g["BG"] = bg

    yy, xx = np.mgrid[0:1080, 0:1080].astype(np.float32)
    r = np.sqrt(((xx - 540) / 540) ** 2 + ((yy - 540) / 540) ** 2) / math.sqrt(2)
    g["VIG"] = (1 - 0.16 * r ** 2.2)[..., None].astype(np.float32)
    rr = np.sqrt(((xx - 540) / 760) ** 2 + ((yy - 520) / 760) ** 2)
    win_bg = np.float32(NEARBLACK) + (np.float32([36, 26, 19]) - np.float32(NEARBLACK)) * np.clip(1 - rr, 0, 1)[..., None] ** 1.4
    g["WIN_BG"] = win_bg.astype(np.float32)
    diag = np.clip(1 - (xx + yy * 0.8) / (1.6 * 1080), 0, 1)
    g["GOLD"] = (np.float32([255, 172, 92]) * (0.25 * (0.35 + 0.65 * diag))[..., None]).astype(np.float32)
    ys = np.arange(WY1 - WY0, dtype=np.float32)
    a = np.array([smooth((y - 760) / 320) * 0.62 for y in ys], np.float32)   # scrim, window y 760..1080
    g["SCRIM"] = a[:, None, None]
    rng = np.random.default_rng(3)
    grains = []
    for _ in range(8):
        n = rng.normal(0, 1, (H, W)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), 0.6)
        grains.append((n / n.std() * 3.4)[..., None])
    g["GRAIN"] = grains
    return g


# ------------------------------------------------------------------ footage
CLIPS = {}


def clip(name):
    if name not in CLIPS:
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", f"src/{name}.mp4", "-an", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
        CLIPS[name] = np.frombuffer(p.stdout, np.uint8).reshape(-1, 720, 1280, 3)
    return CLIPS[name]


def src_frame(name, t, blend):
    c = clip(name)
    n = len(c)
    f = t * FPS
    if not blend:
        return c[max(0, min(n - 1, int(round(f))))]
    i = max(0, min(n - 1, int(math.floor(f))))
    j = min(n - 1, i + 1)
    fr = f - math.floor(f)
    if fr < 1e-3 or i == j:
        return c[i]
    return cv2.addWeighted(c[i], 1 - fr, c[j], fr, 0)


def reframe(img, x, zoom=1.0, focus=None, y=0.0):
    side = 720 / zoom
    fx, fy = focus if focus else (x + 360, y + 360)
    ox = x + (fx - x) * (1 - 1 / zoom)
    oy = y + (fy - y) * (1 - 1 / zoom)
    s = 1080 / side
    M = np.float32([[s, 0, -ox * s], [0, s, -oy * s]])
    out = cv2.warpAffine(img, M, (1080, 1080), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    blur = cv2.GaussianBlur(out, (0, 0), 1.2)
    return cv2.addWeighted(out, 1.35, blur, -0.35, 0)          # light sharpen


def lut3(curve=0.28, warm=0.04, lift=0.025, golden=0.0):
    x = np.linspace(0, 1, 256)
    ss = x * x * (3 - 2 * x)
    y = x + (ss - x) * curve
    y = lift + (0.985 - lift) * y
    hw = np.clip((x - 0.45) / 0.55, 0, 1) ** 1.5
    r = y + warm * hw + golden * (0.30 * x + 0.45 * hw)
    g = y + 0.25 * warm * hw + golden * (0.10 * x + 0.12 * hw)
    b = y - warm * hw - golden * (0.28 * x + 0.30 * hw)
    return (np.clip(np.stack([r, g, b], -1), 0, 1) * 255 + 0.5).astype(np.uint8).reshape(1, 256, 3)


LUT_MAIN = lut3()
LUT_F3 = lut3(curve=0.16, warm=0.0, lift=0.015)
LUT_GOLD = lut3(curve=0.22, warm=0.05, golden=0.13)


def finish(img_u8, lut, hal=0.10, golden=False):
    img = cv2.LUT(img_u8, lut).astype(np.float32)
    small = cv2.resize(img, (270, 270), interpolation=cv2.INTER_AREA)
    lum = small.mean(2)
    thr = 165.0 if golden else 205.0
    m = np.clip((lum - thr) / (255 - thr), 0, 1)
    gl = cv2.GaussianBlur(m, (0, 0), 8 if golden else 5)
    gl = cv2.resize(gl, (1080, 1080), interpolation=cv2.INTER_LINEAR)[..., None]
    tint = np.float32([1.0, 0.72, 0.42]) if golden else np.float32([1.0, 0.42, 0.22])
    img += (hal * 255) * gl * tint                                   # halation / bloom
    if golden:
        img = 255 - (255 - img) * (255 - G["GOLD"]) / 255            # warm screen overlay ~25%
    img *= G["VIG"]
    return img


F1_KF = [(0.0, 340), (2.0, 330), (4.4, 235), (7.9, 270)]            # both men stay in frame
F7_KF = [(3.2, 60), (4.6, 80), (5.6, 140), (6.6, 200), (7.6, 210)]  # follow Otis to the door


def r_F1(lt):
    src = clamp(lt * 0.875, 0, 7.875)                                # 87.5% speed, frame blended
    return finish(reframe(src_frame("F1", src, True), kf(src, F1_KF)), LUT_MAIN)


def r_F3(lt):
    src = clamp(lt * 1.125, 0, 7.875)                                # 112.5%, ends on cold dusk
    return finish(reframe(src_frame("F3", src, True), 300), LUT_F3, hal=0.05)


def r_HOOK(lt):
    src = 4.3 + clamp(lt, 0, COLD) * 0.95                            # empty towel chair, Brian busy at the edge
    z = 1.10 + 0.05 * lt / COLD                                      # tighter than F4 so the repeat reads as a flash forward
    return finish(reframe(src_frame("F4", src, True), 50, z, focus=(330, 520)), LUT_MAIN)


def r_F4(lt):
    src = 1.0 + clamp(lt, 0, F4_END - S(16))                         # 6.5 s at full speed; source ends 7.93
    x = kf(lt, [(0, 480), (1.0, 480), (3.5, 50)])                    # Brian -> empty towel chair
    z = kf(lt, [(0, 1.0), (3.5, 1.0), (F4_END - S(16), 1.04)])     # slow push on the empty chair as Otis is named
    return finish(reframe(src_frame("F4", src, True), x, z, focus=(400, 470)), LUT_MAIN)


_PAGE_MASK = None


def r_F5A(lt):
    global _PAGE_MASK
    src = 1.2 + clamp(lt, 0, S(25) - F4_END) * F5A_SPEED            # entries flip while the visits are counted, ends on blank pages
    img = reframe(src_frame("F5A", src, True), 110)
    if _PAGE_MASK is None:                                           # left page, feathered
        m = np.zeros((1080, 1080), np.float32)
        m[280:880, 150:580] = 1
        _PAGE_MASK = cv2.GaussianBlur(m, (0, 0), 25)[..., None]
    soft = cv2.GaussianBlur(img, (0, 0), 2.4)                        # handwritten names unreadable
    img = (img * (1 - _PAGE_MASK) + soft * _PAGE_MASK).astype(np.uint8)
    return finish(img, LUT_MAIN)


def r_F7(lt):
    src = 3.2 + clamp(lt, 0, 4) * 1.1                                # grin -> hand on the door
    return finish(reframe(src_frame("F7", src, True), kf(src, F7_KF)), LUT_MAIN)


def r_F8(lt):
    # fresh golden-hour generation (raw Barber_and_client_sharing_laugh_726fcd2a.mp4); the source cuts to
    # another angle at 5.167 s, so only 1.0 to 5.0 s is used: the laugh and the hand on the shoulder
    src = 1.0 + clamp(lt, 0, 4)
    x = kf(lt, [(0, 175), (4.0, 150)])                               # both men in the square, slow drift left
    img = finish(reframe(src_frame("F8", src, True), x, 1 + 0.03 * lt / 4, focus=(540, 300)), LUT_GOLD,
                 hal=0.16, golden=True)
    return img


# ------------------------------------------------------------------ motion graphics
def chair_icon(towel=False, k=1.0):
    S0, w, h = 4, 104, 124
    S = S0 * k                                                       # draw scale; output is k times the base icon
    im = Image.new("RGBA", (int(w * S), int(h * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col, lw = BRASS + (255,), int(3.2 * S * (0.8 if k > 1 else 1))

    def R(x0, y0, x1, y1, r):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, outline=col, width=lw)

    def L(pts):
        d.line([(x * S, y * S) for x, y in pts], fill=col, width=lw, joint="curve")

    R(20, 4, 40, 16, 5)
    L([(30, 16), (30, 21)])
    R(16, 21, 40, 74, 8)
    R(14, 70, 78, 84, 6)
    L([(40, 50), (80, 50), (76, 70)])
    L([(76, 84), (90, 104), (101, 104)])
    R(42, 84, 52, 107, 2)
    R(22, 107, 72, 117, 5)
    if towel:
        d.rounded_rectangle([50 * S, 43 * S, 66 * S, 62 * S], radius=2 * S, fill=CREAM + (255,))
        d.line([(50 * S, 50 * S), (66 * S, 50 * S)], fill=(200, 185, 160, 255), width=int(S))
    return down(im, S0)


def r_F5B(lt):
    img = G["WIN_BG"].copy()
    cw, ch = CHAIRS[0].shape[1], CHAIRS[0].shape[0]
    px, py = 216, 300                                                # 4 x 2 grid, about 80% of the window width
    x0, y0 = 540 - 2 * px + (px - cw) / 2, 150
    for i in range(8):
        if i == 0:
            a = 0.16
        else:
            t0 = 0.3 + (i - 1) * 0.2
            a = 1 - 0.84 * ease_io((lt - t0) / 0.45)
        comp(img, CHAIRS[1 if i == 0 else 0], x0 + (i % 4) * px, y0 + (i // 4) * py, op=a)
    comp_c(img, ASSETS["example_small"], 540, 790, op=0.6 * fade(lt, -1, 9, 0.4, 0))
    return img


def build_phone_assets():
    A = {}
    S = 2
    # phone body
    w, h = 540, 1110
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=78 * S, fill=(10, 8, 6, 255),
                        outline=BRASS + (120,), width=2 * S)
    sw, sh = (w - 24) * S, (h - 24) * S
    gg = np.linspace(0, 1, sh)[:, None, None]
    arr = np.float32([48, 34, 25]) * (1 - gg) + np.float32([17, 13, 10]) * gg
    arr = np.broadcast_to(arr, (sh, sw, 3))
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=66 * S, fill=255)
    scr = np.dstack([arr, np.asarray(mask, np.float32)]).astype(np.uint8)
    im.alpha_composite(Image.fromarray(scr, "RGBA"), (12 * S, 12 * S))
    d.rounded_rectangle([(w / 2 - 58) * S, 30 * S, (w / 2 + 58) * S, 62 * S], radius=16 * S, fill=(0, 0, 0, 255))
    d.text((56 * S, 46 * S), "10:24", font=F("Inter", 24 * S, 500), fill=CREAM + (215,), anchor="lm")
    A["phone"] = down(im)

    # notification card
    cw = 480
    tf, sf = F("Playfair", 31 * S, 600), F("Inter", 23 * S, 400)
    title = wrap("Otis is past his usual rhythm", tf, (cw - 40) * S)
    sub = wrap("24 days since last visit. Usual: every 14.", sf, (cw - 40) * S)
    ch = 86 + len(title) * 40 + 8 + len(sub) * 31 + 20
    im = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, cw * S - 1, ch * S - 1], radius=26 * S, fill=CREAM + (250,))
    d.rounded_rectangle([20 * S, 20 * S, 68 * S, 68 * S], radius=12 * S, fill=BRASS + (255,))
    d.text((44 * S, 45 * S), "L", font=F("Playfair", 32 * S, 700), fill=WALNUT, anchor="mm")
    d.text((82 * S, 44 * S), "Lucklotter", font=F("Inter", 21 * S, 600), fill=(107, 88, 70), anchor="lm")
    d.text(((cw - 20) * S, 44 * S), "now", font=F("Inter", 20 * S, 400), fill=(130, 112, 95), anchor="rm")
    y = 84
    for s in title:
        d.text((20 * S, y * S), s, font=tf, fill=WALNUT)
        y += 40
    y += 8
    for s in sub:
        d.text((20 * S, y * S), s, font=sf, fill=(92, 76, 62))
        y += 31
    A["notif"] = down(im)

    # suggested message card
    mh = 128
    im = Image.new("RGBA", (cw * S, mh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, cw * S - 1, mh * S - 1], radius=22 * S, fill=(44, 31, 23, 252),
                        outline=BRASS + (160,), width=2 * S)
    x = 22 * S
    lf = F("Inter", 17 * S, 600)
    for c in "SENT AUTOMATICALLY":
        d.text((x, 22 * S), c, font=lf, fill=BRASS)
        x += lf.getlength(c) + 3 * S
    msg = "Hi Otis, your chair misses you. 15% off..."
    size = 26
    while F("Inter", size * S, 400).getlength(msg) > (cw - 44) * S:
        size -= 1
    d.text((22 * S, 62 * S), msg, font=F("Inter", size * S, 400), fill=CREAM)
    A["msg"] = down(im)

    # send button, idle and pressed
    for key, fill in (("btn", OXBLOOD), ("btn_p", (78, 20, 20))):
        bw, bh = 220, 74
        im = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, bw * S - 1, bh * S - 1], radius=37 * S, fill=fill + (255,))
        d.text((bw * S / 2, bh * S / 2), "Send", font=F("Inter", 29 * S, 600), fill=CREAM, anchor="mm")
        A[key] = down(im)
    A["sent_txt"] = text_img("Delivered to Otis", F("Inter", 32, 600), CREAM + (255,), shadow=0)
    A["no_action"] = text_img("No action needed from you", F("Inter", 24, 400), CREAM + (255,), shadow=0)
    A["example_data"] = pill("Example data")
    return A


def pill(label):
    S = 2
    f = F("Inter", 23 * S, 500)
    tw = f.getlength(label) / S
    w, h = int(tw + 48), 50
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w * S - 2, h * S - 2], radius=25 * S, fill=(20, 16, 13, 160), outline=BRASS + (230,), width=2 * S)
    d.text((w * S / 2, h * S / 2), label, font=f, fill=CREAM + (235,), anchor="mm")
    return down(im)


def disc(img, cx, cy, r, color, alpha, ring=0.0):
    R = int(r + 4)
    x0, y0 = int(cx - R), int(cy - R)
    yy, xx = np.mgrid[y0:y0 + 2 * R, x0:x0 + 2 * R].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    if ring:
        a = np.clip(ring / 2 + 0.5 - np.abs(d - r), 0, 1)
    else:
        a = np.clip(r - d + 0.5, 0, 1)
    patch = np.dstack([np.broadcast_to(np.float32(color), a.shape + (3,)), a * 255])
    comp(img, patch, x0, y0, op=alpha)


def check(img, cx, cy, p, color, alpha):
    pts = np.float32([[-11, 1], [-3, 9], [12, -8]])
    seg = [np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[1])]
    L = p * sum(seg)
    poly = [pts[0]]
    if L <= seg[0]:
        poly.append(pts[0] + (pts[1] - pts[0]) * (L / seg[0]))
    else:
        poly += [pts[1], pts[1] + (pts[2] - pts[1]) * ((L - seg[0]) / seg[1])]
    S = 4
    m = np.zeros((64 * S, 64 * S), np.uint8)
    pp = ((np.float32(poly) + 32) * S).astype(np.int32)
    cv2.polylines(m, [pp], False, 255, thickness=int(4 * S), lineType=cv2.LINE_AA)
    m = cv2.resize(m, (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
    patch = np.dstack([np.broadcast_to(np.float32(color), (64, 64, 3)), m])
    comp(img, patch, cx - 32, cy - 32, op=alpha)


F6_UI = dict(notif=0.0, msg=0.45, sent=1.0, no_action=1.5)          # 2.6 s UI after the live shot


def r_F6L(lt):
    src = 0.75 + clamp(lt, 0, 3.2)                                   # phone on the counter lights up at lt 0.33
    return finish(reframe(src_frame("F6L", src, True), 240), LUT_MAIN)


def r_F6(lt):
    T = F6_UI
    img = G["WIN_BG"].copy()
    comp(img, ASSETS["phone"], 270, 40)
    sc = (282, 52, 798, 1080)
    p = ease_out((lt - T["notif"]) / 0.3)
    comp(img, ASSETS["notif"], 300, 190 - 120 * (1 - p), op=clamp((lt - T["notif"]) / 0.2), clip=sc)
    if lt >= T["msg"]:                                               # message goes out on its own
        p = ease_out((lt - T["msg"]) / 0.35)
        comp(img, ASSETS["msg"], 300, 470 + 30 * (1 - p), op=p, clip=sc)
    if lt >= T["sent"]:                                              # no Send button, no tap
        p = clamp((lt - T["sent"]) / 0.25)
        tw = ASSETS["sent_txt"].shape[1]
        x0 = 540 - (52 + 10 + tw) / 2
        disc(img, x0 + 26, 700, 25, BRASS, p, ring=3)
        check(img, x0 + 26, 700, clamp((lt - T["sent"] - 0.08) / 0.3), BRASS, p)
        comp(img, ASSETS["sent_txt"], x0 + 62, 700 - ASSETS["sent_txt"].shape[0] / 2, op=p)
    if lt >= T["no_action"]:
        comp_c(img, ASSETS["no_action"], 540, 768, op=0.7 * clamp((lt - T["no_action"]) / 0.3))
    return img


# ------------------------------------------------------------------ overlays (canvas coords)
def build_overlays():
    A = {}
    A["hook"] = text_img(HOOK, F("Playfair", 50, 600), CREAM + (255,), spacing=1.2)
    f1 = F("Playfair", 78, 600)
    A["hook1"] = text_img(wrap2("You'd notice if your best regular stopped coming.", f1, 900), f1, CREAM + (255,),
                          spacing=1.18, shadow=0.8, blur=8)
    A["hook2"] = text_img("Right?", F("Playfair", 132, 600), BRASS + (255,), shadow=0.85, blur=10)
    A["count"] = {n: text_img(f"Day {n}", F("Playfair", 92, 600), BRASS + (255,)) for n in range(1, 26)}
    A["day25"] = text_img("Day 25", F("Playfair", 92, 600), BRASS + (255,))
    A["ex_label"] = text_img("EXAMPLE", F("Inter", 22, 600), BRASS + (255,), tracking=6, shadow=0.4)
    A["ex_math"] = text_img("26 visits × KES 800", F("Inter", 30, 500), CREAM + (255,))
    A["ex_big"] = text_img("KES 20,800 a year", F("Playfair", 66, 600), CREAM + (255,), blur=7)
    A["example_small"] = text_img("Example", F("Inter", 24, 500), CREAM + (255,), shadow=0)
    A["wordmark"] = text_img("Lucklotter", F("Playfair", 124, 600), CREAM + (255,), blur=8)
    A["tagline"] = text_img(["Regulars stay. Revenue builds.", "It still feels personal."],
                            F("Playfair", 44, 400), CREAM + (255,))
    A["rule"] = np.dstack([np.broadcast_to(np.float32(BRASS), (2, 140, 3)), np.full((2, 140), 255, np.float32)])
    A["cta"] = text_img("Book a demo, link in bio.", F("Inter", 40, 600), CREAM + (255,))   # cream: brass failed contrast once the end dim went
    # F7 message bubble, generic messaging style
    S = 2
    f = F("Inter", 30 * S, 500)
    lines = ["Hi Otis, your chair misses you.", "15% off this week, on us."]
    tw = max(f.getlength(s) for s in lines) / S
    bw, bh = int(tw + 48), 2 * 40 + 34
    im = Image.new("RGBA", ((bw + 22) * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw * S, bh * S - 1], radius=28 * S, fill=CREAM + (250,))
    d.polygon([((bw - 14) * S, 14 * S), ((bw + 20) * S, 2 * S), ((bw - 4) * S, 40 * S)], fill=CREAM + (250,))
    for i, s in enumerate(lines):
        d.text((24 * S, (17 + i * 40) * S), s, font=f, fill=WALNUT)
    bub = down(im)
    sh = cv2.GaussianBlur(bub[..., 3], (0, 0), 8) * 0.45
    out = np.zeros((bub.shape[0] + 24, bub.shape[1] + 24, 4), np.float32)
    out[16:16 + bub.shape[0], 12:12 + bub.shape[1], 3] = sh
    comp_rgba(out, bub, 12, 10)
    A["bubble"] = out
    return A


def comp_rgba(dst, src, x, y):
    h, w = src.shape[:2]
    r = dst[y:y + h, x:x + w]
    sa = src[..., 3:4] / 255
    da = r[..., 3:4] / 255
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + r[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    r[..., :3] = rgb
    r[..., 3:4] = oa * 255


def draw_overlays(t, cv, A):
    if 9.15 <= t < 16.0:
        n = 1 + int(round(23 * ease_io((t - 9.25) / 6.25)))
        comp_c(cv, A["count"][n], 540, 330, fade(t, 9.15, 16.0, 0.35, 0))
    comp_c(cv, A["day25"], 540, 330, fade(t, 16.0, 17.5, 0, 0.35))
    comp_c(cv, ASSETS["example_data"], 540, 330, fade(t, 29.4, 32.0, 0.25, 0))
    if 32.1 <= t < 33.75:
        p = ease_out((t - 32.1) / 0.3)
        comp(cv, A["bubble"], 58 - 40 * (1 - p), 1104, fade(t, 32.1, 33.75, 0.25, 0.4))
    if t >= 37.65:
        cv *= 1 - 0.5 * fade(t, 37.6, 99, 0.6, 0) * END_PLATE     # soft plate behind the card, no full-frame fade
        comp_c(cv, A["wordmark"], 540, 760, fade(t, 37.7, 99, 0.35, 0))
        r = smooth((t - 37.85) / 0.4)
        if r > 0:
            hw = max(1, int(70 * r))
            comp(cv, A["rule"][:, 70 - hw:70 + hw], 540 - hw, 858, 0.85)
        comp_c(cv, A["tagline"], 540, 965, fade(t, 38.0, 99, 0.35, 0))
        comp_c(cv, A["cta"], 540, 1112, fade(t, 38.25, 99, 0.2, 0))


HOOK_Y1, HOOK_Y2 = 905, 1075                                         # v6: centred on the frame (960), not the top band


def hook_plate():
    m = np.zeros((H, W), np.float32)
    m[HOOK_Y1 - 130:HOOK_Y2 + 95, 80:1000] = 1
    return cv2.GaussianBlur(m, (0, 0), 45)[..., None]


def draw_hook(t, cv, A):
    """Cold open text (t in v5 time), centred over the empty chair on a soft dark plate. The claim
    is there from frame 0 for muted viewers and the thumbnail; "Right?" punches in with the voice."""
    if t >= COLD + 0.3:
        return
    op = fade(t, 0.0, COLD + 0.3, 0, 0.3)
    cv *= 1 - 0.62 * op * HOOK_PLATE
    comp_c(cv, A["hook1"], 540, HOOK_Y1, op)
    if t >= HOOK_RIGHT_T:
        u = (t - HOOK_RIGHT_T) / 0.22
        p = ease_out(u)
        sc = 1.35 - 0.35 * p                                         # punch-in from 135% to 100%
        img = A["hook2"]
        if sc != 1.0:
            img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
        comp_c(cv, img, 540, HOOK_Y2, op * clamp(u * 2))


def number_times():
    """Zone A numbers follow the narration: the math with "twenty-six", the total with "That's"."""
    cues = json.load(open("audio/vo/lines.json"))["cues"]
    math = next(c for c in cues if c["caption"].startswith("Otis visited"))
    total = next(c for c in cues if c["caption"].startswith("That's KES"))
    return WARP(math["start"] + 0.6), WARP(total["start"])


def right_time():
    cues = json.load(open("audio/vo/lines.json"))["cues"]
    return WARP(next(c["start"] for c in cues if c["caption"].startswith("Right?")))


def end_plate():
    m = np.zeros((H, W), np.float32)
    m[650:1200, 150:930] = 1
    return cv2.GaussianBlur(m, (0, 0), 60)[..., None] / 1.0


def draw_numbers(t, cv, A):
    t_math, t_total = NUM_T
    op = fade(t, t_math, S(25.1), 0.25, 0.35)
    if op <= 0:
        return
    comp_c(cv, A["ex_label"], 540, 274, op)
    comp_c(cv, A["ex_math"], 540, 310, 0.85 * op)
    if t >= t_total:
        p = ease_out((t - t_total) / 0.35)
        comp_c(cv, A["ex_big"], 540, 366 + 12 * (1 - p), op * p)


# ------------------------------------------------------------------ captions
def build_captions():
    lines = json.load(open("audio/vo/lines.json"))["cues"]
    f = F("Inter", 46, 600)
    cues = []
    for i, L in enumerate(lines):
        nxt = lines[i + 1]["start"] if i + 1 < len(lines) else DUR
        end = min(L["end"] + 0.35, nxt - 0.05, DUR - 0.05)
        if i + 1 == len(lines):
            end = min(end, UNWARP(S(37.95)))        # the end card tagline carries the closing line from 38.3 s
        cues.append((L["start"], end, L["caption"], text_img(wrap2(L["caption"], f, 920), f, CREAM + (255,),
                                                             spacing=1.28, shadow=0.75, blur=6)))
    srt_cues = cues
    cues = [c for c in cues if c[0] >= UNWARP(COLD)]                       # Zone A carries the cold open
    with open("captions_v7.srt", "w", encoding="utf-8") as fh:
        for k, (s, e, txt, _) in enumerate(srt_cues, 1):
            def ts(x):
                ms = int(round(x * 1000))
                return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
            fh.write(f"{k}\n{ts(s)} --> {ts(e)}\n{chr(10).join(wrap2(txt, f, 920))}\n\n")
    return cues


CAP_Y = 1355
CAP_LT = 0.81                                                        # relative luminance of the cream caption text


def _lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) @ np.float32([0.2126, 0.7152, 0.0722])


def caption_plates(cues):
    """One soft dark plate per cue, strong enough that cream text reaches 5:1 on its brightest sampled frame."""
    plates = []
    for s, e, _, img in cues:
        h, w = img.shape[:2]
        y0, y1 = int(CAP_Y - h / 2 - 30), int(CAP_Y + h / 2 + 30)
        x0, x1 = int(540 - w / 2 - 60), int(540 + w / 2 + 60)
        lb = 0.0
        for t in np.linspace(s, e, 7):
            cv = G["BG"].copy()
            cv[WY0:WY1] = window(WARP(t)) * (1 - G["SCRIM"]) + np.float32(NEARBLACK) * G["SCRIM"]
            reg = cv[int(CAP_Y - h / 2):int(CAP_Y + h / 2), int(540 - w / 2):int(540 + w / 2)]
            lb = max(lb, float(np.percentile(_lin(np.clip(reg, 0, 255)), 97)))   # bright spots behind glyphs count
        target = (CAP_LT + 0.05) / 5.0 - 0.05
        f_lin = min(1.0, target / max(lb, 1e-4))
        k = float(np.clip(1 - f_lin ** (1 / 2.2), 0.12, 0.72))      # always a faint plate, for one consistent look
        m = np.zeros((H, W), np.float32)
        m[y0:y1, x0:x1] = 1
        m = cv2.GaussianBlur(m, (0, 0), 24)[..., None]
        plates.append((k, m / max(m.max(), 1e-6)))
    return plates


def draw_captions(t, cv, cues):
    for (s, e, _, img), (k, m) in zip(cues, PLATES):
        op = fade(t, s, e, 0.08, 0.1)
        if op > 0:
            cv *= 1 - k * op * m
            comp_c(cv, img, 540, CAP_Y, op)


# ------------------------------------------------------------------ frame assembly
RENDER = {"HOOK": r_HOOK, "F1": r_F1, "F3": r_F3, "F4": r_F4, "F5A": r_F5A, "F5B": r_F5B, "F6L": r_F6L, "F6": r_F6, "F7": r_F7, "F8": r_F8}
DISSOLVES = {S(9.0): 0.25, S(25.0): 0.5, S(29.4): 0.3}   # F1->F3, blank page F5A->F5B, counter phone F6L->phone UI F6


def seg_at(t):
    for name, a, b in SEGS:
        if a <= t < b:
            return name, a
    return SEGS[-1][0], SEGS[-1][1]


def window(t):
    for b, d in DISSOLVES.items():
        if b - d / 2 <= t < b + d / 2:
            (na, sa), (nb, sb) = seg_at(b - 1e-6), seg_at(b + 1e-6)
            w = smooth((t - (b - d / 2)) / d)
            return RENDER[na](t - sa) * (1 - w) + RENDER[nb](t - sb) * w
    n, s = seg_at(t)
    return RENDER[n](t - s)


def frame(k, cues, with_caps=True):
    t = k / FPS                                                      # v6 film time
    t5 = WARP(t)                                                     # picture and overlays run in v5 time
    cv = G["BG"].copy()
    win = window(t5)
    cv[WY0:WY1] = win * (1 - G["SCRIM"]) + np.float32(NEARBLACK) * G["SCRIM"]
    draw_overlays(OLD(t5), cv, OVL)
    draw_numbers(t5, cv, OVL)
    draw_hook(t5, cv, OVL)
    cv += G["GRAIN"][k % 8]
    nc = np.clip(cv, 0, 255).astype(np.uint8)
    if not with_caps:
        return nc, None
    draw_captions(t, cv, cues)
    return nc, np.clip(cv, 0, 255).astype(np.uint8)


def enc(path, alpha=False):
    if alpha:
        out = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", path]
        pf = "rgba"
    else:
        out = ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "h264_nvenc",
               "-preset", "p6", "-profile:v", "high", "-rc", "vbr", "-b:v", "14M", "-maxrate", "16M",
               "-bufsize", "28M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", path]
        pf = "rgb24"
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pf, "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", *out], stdin=subprocess.PIPE)


def mux(video, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", "audio/mix_v7.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ac", "2", "-ar", "48000", "-t", f"{DUR}",
                    "-movflags", "+faststart", out], check=True)


def graphics_clips(cues):
    os.makedirs("graphics", exist_ok=True)
    for name, a, b, out in (("F5B", 25, 27, "graphics/F5B_empty_chairs.mp4"), ("F6", 29.4, 32, "graphics/F6_phone_ui.mp4")):
        p = enc(out)
        for k in range(int(round((b - a) * FPS))):
            t = a + k / FPS
            cv = G["BG"].copy()
            win = RENDER[name](t - a)
            cv[WY0:WY1] = win * (1 - G["SCRIM"]) + np.float32(NEARBLACK) * G["SCRIM"]
            if name == "F6":
                comp_c(cv, ASSETS["example_data"], 540, 330, fade(t, 29.4, 32.0, 0.25, 0))
            cv += G["GRAIN"][k % 8]
            p.stdin.write(np.clip(cv, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()
    # transparent overlays: day counter (7 s) and end card (2 s)
    for out, a, b in (("graphics/day_counter_alpha.mov", 9.0, 16.0), ("graphics/end_card_alpha.mov", 37.7, 40.0)):
        p = enc(out, alpha=True)
        for k in range(int((b - a) * FPS)):
            t = a + k / FPS
            cv = np.zeros((H, W, 3), np.float32)
            al = np.zeros((H, W, 3), np.float32)
            draw_overlays(t, cv, OVL)
            draw_overlays_alpha(t, al)
            rgba = np.dstack([np.clip(cv / np.maximum(al[..., :1] / 255, 1e-3), 0, 255), al[..., :1]])
            p.stdin.write(rgba.astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()


def draw_overlays_alpha(t, al):
    """Same overlays drawn white-on-black to get their coverage (alpha) for the transparent exports."""
    white = {}
    for k_, v in OVL.items():
        if isinstance(v, dict):
            white[k_] = {n: _white(x) for n, x in v.items()}
        else:
            white[k_] = _white(v)
    draw_overlays(t, al, white)


def _white(img):
    w = img.copy()
    w[..., :3] = 255
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="comma separated seconds, writes QC stills to check/")
    ap.add_argument("--skip-graphics", action="store_true")
    a = ap.parse_args()
    cues = build_captions()
    global PLATES
    PLATES = caption_plates(cues)
    print("caption plates:", [round(k, 2) for k, _ in PLATES], flush=True)
    if a.frames:
        os.makedirs("check", exist_ok=True)
        for s in a.frames.split(","):
            k = min(NF - 1, int(round(float(s) * FPS)))
            _, cap = frame(k, cues)
            Image.fromarray(cap).save(f"check/t{float(s):05.2f}.png")
        print("stills in check/")
        return
    t0 = time.time()
    p_cap, p_nc = enc("audio/_v_cap.mp4"), enc("audio/_v_nc.mp4")
    for k in range(NF):
        nc, cap = frame(k, cues)
        p_nc.stdin.write(nc.tobytes())
        p_cap.stdin.write(cap.tobytes())
        if k % 96 == 0:
            print(f"frame {k}/{NF}  {time.time() - t0:.0f}s", flush=True)
    for p in (p_cap, p_nc):
        p.stdin.close(); p.wait()
    mux("audio/_v_cap.mp4", "Lucklotter_Ep1_RoughCut_v7.mp4")
    mux("audio/_v_nc.mp4", "Lucklotter_Ep1_RoughCut_v7_nocaptions.mp4")
    os.remove("audio/_v_cap.mp4"); os.remove("audio/_v_nc.mp4")
    if not a.skip_graphics:
        graphics_clips(cues)
    print(f"done in {time.time() - t0:.0f}s")


G = build_static()
CHAIRS = [chair_icon(False, 1.7), chair_icon(True, 1.7)]
OVL = build_overlays()
ASSETS = build_phone_assets()
ASSETS["example_small"] = OVL["example_small"]
NUM_T = number_times()
HOOK_RIGHT_T = right_time()
END_PLATE = end_plate()
HOOK_PLATE = hook_plate()

if __name__ == "__main__":
    main()
