"""Ep3 Part 3 paper-desk film: the scene spec.

Every element's start time comes from a spoken word (index into src/timeline.json "words"),
so the picture and the sound effects stay on the voice. Writes src/scene.json, which both the
Remotion film (src/Paper.tsx) and the sound effects (tools/sfx.py) read.

Coordinates are panel-local: each beat is a 1080 x 880 panel on a 4 x 4 desk. The camera puts
the active panel at screen y 330..1210, between the chapter header and the typed captions.

Every figure on screen is one Sydney says in the voiceover (Part 3 script, sources named
on screen as said). Nothing is added: no axis values, no invented shares.

Run: python tools/spec.py   (after tools/timeline from cuts/part3_beats.json)
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TL = json.loads((HERE / "src" / "timeline.json").read_text(encoding="utf-8"))
WORDS = TL["words"]


def w(i, d=0.0):
    """start of word i (film seconds), plus an offset"""
    return round(WORDS[i]["t"] + d, 3)


def we(i, d=0.0):
    return round(WORDS[i]["e"] + d, 3)


INK, PEACH, BLUE = "#1d1d1b", "#f2b48c", "#4c6ea8"

# chapters for the screen-space header: (first word, number, name)
CHAPTERS = [(0, "01", "phones"), (38, "02", "laptops"), (72, "03", "gaming"),
            (115, "04", "how long"), (142, "05", "who pays")]

P = {}  # beat -> list of elements

P["L01a"] = [
    {"type": "card", "src": "A1.mp4", "x": 70, "y": 30, "w": 390, "h": 640, "t": w(0, -0.1), "tag": "phones first",
     "rot": -2.0, "from": "left", "clip_in": 4.0},
    {"type": "label", "text": "trendforce · forecast", "x": 520, "y": 50, "t": w(2), "size": 30},
    {"type": "mono", "text": "top-end phones", "x": 520, "y": 200, "t": w(4), "size": 32},
    {"type": "big", "text": "12GB", "x": 515, "y": 245, "t": w(9), "size": 150, "hl": True},
    {"type": "mono", "text": "ram per phone", "x": 520, "y": 440, "t": w(7), "size": 26, "color": "#7a766e"},
]

P["L01b"] = [
    {"type": "mono", "text": "ram by tier · trendforce", "x": 80, "y": 40, "t": 5.45, "size": 28, "color": "#7a766e"},
    # rows: label, value, bar (bar length is the GB figure itself, 55 px per GB)
    {"type": "mono", "text": "top-end", "x": 80, "y": 120, "t": 5.45, "size": 32},
    {"type": "big", "text": "12GB", "x": 76, "y": 160, "t": 5.45, "size": 92, "settled": True},
    {"type": "bar", "x": 80, "y": 290, "w": 660, "h": 24, "t": 5.6, "dur": 0.5, "color": INK, "silent": True},
    {"type": "big", "text": "16GB", "x": 400, "y": 160, "t": w(12), "size": 92, "color": "#a7a39a"},
    {"type": "strike", "x": 392, "y": 222, "w": 290, "t": w(12, 0.35)},
    {"type": "mono", "text": "fewer", "x": 700, "y": 200, "t": w(11), "size": 30, "color": "#7a766e"},
    {"type": "mono", "text": "mid-range", "x": 80, "y": 360, "t": w(14), "size": 32},
    {"type": "big", "text": "8GB", "x": 76, "y": 400, "t": w(17), "size": 92},
    {"type": "bar", "x": 80, "y": 530, "w": 440, "h": 24, "t": w(17), "dur": 0.45, "color": "#6d6a63"},
    {"type": "mono", "text": "entry-level", "x": 80, "y": 600, "t": w(18), "size": 32},
    {"type": "big", "text": "4GB", "x": 76, "y": 640, "t": w(20), "size": 92},
    {"type": "bar", "x": 80, "y": 770, "w": 220, "h": 24, "t": w(20), "dur": 0.4, "color": "#9a968d"},
]

P["L02a"] = [
    {"type": "label", "text": "gartner · phone prices", "x": 70, "y": 50, "t": w(21), "size": 30},
    {"type": "card", "src": "B1.mp4", "x": 610, "y": 150, "w": 390, "h": 600, "t": w(23), "tag": "checkout",
     "rot": 2.5, "from": "right", "clip_in": 2.0},
    {"type": "big", "text": "+13%", "x": 60, "y": 250, "t": w(30, -0.15), "size": 200, "hl": True,
     "count": {"to": 13, "prefix": "+", "suffix": "%", "dur": 0.5}},
    {"type": "mono", "text": "vs last year", "x": 80, "y": 520, "t": w(31), "size": 34},
]

P["L02b"] = [
    {"type": "card", "src": "A1.mp4", "x": 640, "y": 110, "w": 340, "h": 560, "t": 15.3, "tag": "same phone",
     "rot": 1.5, "from": "right", "clip_in": 12.0, "silent": True},
    {"type": "label", "text": "same spec", "x": 80, "y": 180, "t": w(34), "size": 52},
    {"type": "label", "text": "higher price", "x": 80, "y": 420, "t": w(36), "size": 52, "dark": True},
    {"type": "circle", "cx": 290, "cy": 462, "rx": 270, "ry": 95, "t": w(36, 0.25)},
]

P["L03a"] = [
    {"type": "card", "src": "C2.mp4", "x": 70, "y": 30, "w": 400, "h": 620, "t": w(38, -0.1), "tag": "laptops",
     "rot": -2.0, "from": "left", "clip_in": 1.0},
    {"type": "label", "text": "dell", "x": 540, "y": 50, "t": w(39), "size": 38},
    {"type": "label", "text": "lenovo", "x": 540, "y": 130, "t": w(40), "size": 38},
    {"type": "label", "text": "hp", "x": 540, "y": 210, "t": w(42), "size": 38},
    {"type": "big", "text": "15", "x": 530, "y": 330, "t": w(45), "size": 120, "hl": True},
    {"type": "big", "text": "–20%", "x": 668, "y": 330, "t": w(47), "size": 120, "hl": True},
    {"type": "mono", "text": "price hikes warned", "x": 540, "y": 500, "t": w(48), "size": 32},
]

P["L03b"] = [
    {"type": "card", "src": "D1.mp4", "x": 70, "y": 30, "w": 340, "h": 560, "t": w(49, -0.2), "tag": "memory",
     "rot": -1.5, "from": "left", "clip_in": 1.0},
    {"type": "label", "text": "hp's cfo", "x": 470, "y": 50, "t": w(49), "size": 36},
    {"type": "mono", "text": "pc build cost", "x": 470, "y": 200, "t": w(52), "size": 30},
    {"type": "stack", "x": 470, "y": 250, "w": 530, "h": 110, "t": w(52), "label_size": 34,
     "segs": [{"t": w(56), "dur": 0.5, "to": 0.15, "label": "15%", "color": INK}]},
    {"type": "mono", "text": "memory's share", "x": 470, "y": 390, "t": w(56), "size": 30, "color": "#7a766e"},
    {"type": "mono", "text": "of the build cost", "x": 470, "y": 430, "t": w(59), "size": 30, "color": "#7a766e"},
]

P["L03c"] = [
    {"type": "mono", "text": "memory's share of hp's pc build cost", "x": 80, "y": 40, "t": 28.2, "size": 28,
     "color": "#7a766e"},
    {"type": "stack", "x": 80, "y": 90, "w": 920, "h": 130, "t": 28.2, "label_size": 40,
     "segs": [{"t": 28.2, "dur": 0.01, "to": 0.15, "label": "15%", "color": "#9a968d", "silent": True},
              {"t": w(64, -0.1), "dur": 0.55, "to": 0.35, "label": "35%", "color": INK}]},
    {"type": "label", "text": "gartner · pc prices", "x": 80, "y": 330, "t": w(65), "size": 32},
    {"type": "big", "text": "+17%", "x": 60, "y": 420, "t": w(71, -0.2), "size": 200, "hl": True,
     "count": {"to": 17, "prefix": "+", "suffix": "%", "dur": 0.5}},
    {"type": "card", "src": "C2.mp4", "x": 690, "y": 330, "w": 300, "h": 470, "t": w(67), "tag": "pc prices",
     "rot": 2.5, "from": "right", "clip_in": 5.0},
]

P["L04a"] = [
    {"type": "card", "src": "E3.mp4", "x": 70, "y": 30, "w": 400, "h": 640, "t": w(72, -0.1), "tag": "gaming",
     "rot": -2.0, "from": "left", "clip_in": 3.0},
    {"type": "label", "text": "sony · ps5", "x": 530, "y": 60, "t": w(73), "size": 36},
    {"type": "big", "text": "+$100", "x": 515, "y": 200, "t": w(78, -0.1), "size": 150, "hl": True,
     "count": {"to": 100, "prefix": "+$", "suffix": "", "dur": 0.45}},
    {"type": "mono", "text": "in march", "x": 530, "y": 390, "t": w(80), "size": 34},
]

P["L04b"] = [
    {"type": "mono", "text": "console prices", "x": 80, "y": 40, "t": 37.5, "size": 30, "color": "#7a766e"},
    {"type": "label", "text": "sony      ↑", "x": 80, "y": 110, "t": 37.5, "size": 46, "silent": True},
    {"type": "label", "text": "nintendo  ↑", "x": 80, "y": 230, "t": w(82), "size": 46},
    {"type": "label", "text": "microsoft ↑", "x": 80, "y": 350, "t": w(84), "size": 46},
    {"type": "card", "src": "E3.mp4", "x": 650, "y": 90, "w": 340, "h": 540, "t": 37.45, "tag": "consoles",
     "rot": 2.0, "from": "right", "clip_in": 8.0, "silent": True},
    {"type": "mono", "text": "raised too", "x": 80, "y": 480, "t": w(86), "size": 34},
]

P["L04c"] = [
    {"type": "card", "src": "F1.mp4", "x": 70, "y": 30, "w": 620, "h": 380, "t": w(89, -0.15), "tag": "gaming gpu",
     "rot": -1.5, "from": "left", "clip_in": 0.5, "pos": "70% 20%"},
    {"type": "label", "text": "nvidia · reportedly", "x": 80, "y": 460, "t": w(89), "size": 32},
    {"type": "label", "text": "no new gaming gpu", "x": 80, "y": 560, "t": w(92), "size": 44, "dark": True},
    {"type": "mono", "text": "this year", "x": 80, "y": 670, "t": w(96), "size": 32},
    {"type": "big", "text": "~30", "x": 740, "y": 80, "t": w(102, -0.15), "size": 150, "hl": True,
     "count": {"to": 30, "prefix": "~", "suffix": "", "dur": 0.35}},
    {"type": "mono", "text": "a first in", "x": 760, "y": 30, "t": w(99), "size": 34},
    {"type": "mono", "text": "years", "x": 760, "y": 270, "t": w(103), "size": 34},
    {"type": "circle", "cx": 845, "cy": 210, "rx": 165, "ry": 150, "t": w(103, 0.1)},
]

P["L05"] = [
    {"type": "card", "src": "G4.mp4", "x": 70, "y": 30, "w": 360, "h": 580, "t": w(104, -0.1), "tag": "ps6",
     "rot": -2.0, "from": "left", "clip_in": 0.0},
    {"type": "label", "text": "sony · reportedly", "x": 480, "y": 50, "t": w(104), "size": 32},
    {"type": "timeline", "x": 480, "y": 330, "w": 520, "t": w(108),
     "ticks": ["now", "2027", "2028", "2029"],
     "marker": "ps6", "marker_t": w(109), "move_t": w(112), "span_t": w(114)},
    {"type": "mono", "text": "weighing a delay", "x": 480, "y": 560, "t": w(110), "size": 32},
]

P["L06a"] = [
    {"type": "label", "text": "how long?", "x": 80, "y": 60, "t": w(115), "size": 70},
    {"type": "qbox", "x": 160, "y": 260, "size": 230, "t": w(116, 0.1)},
    {"type": "card", "src": "M1.mp4", "x": 620, "y": 230, "w": 360, "h": 560, "t": w(115, 0.15), "tag": "calendar",
     "rot": 2.5, "from": "right", "clip_in": 0.0},
    {"type": "mono", "text": "forecasts disagree", "x": 80, "y": 620, "t": w(117), "size": 36},
]

P["L06b"] = [
    {"type": "card", "src": "I3.mp4", "x": 70, "y": 30, "w": 400, "h": 600, "t": w(119, -0.15), "tag": "micron",
     "rot": -2.0, "from": "left", "clip_in": 2.0},
    {"type": "label", "text": "micron's ceo", "x": 530, "y": 50, "t": w(119), "size": 36},
    {"type": "big", "text": "2027", "x": 520, "y": 160, "t": w(122), "size": 120},
    {"type": "big", "text": "2028", "x": 520, "y": 300, "t": w(124), "size": 120},
    {"type": "label", "text": "tighter ↑", "x": 530, "y": 470, "t": w(127), "size": 46, "dark": True},
    {"type": "mono", "text": "than this year", "x": 530, "y": 570, "t": w(128), "size": 32},
]

P["L06c"] = [
    {"type": "label", "text": "gartner", "x": 80, "y": 50, "t": w(131), "size": 36},
    {"type": "chart", "x": 80, "y": 170, "w": 520, "h": 420, "t": w(132),
     "ticks": ["now", "2027", "2028"],
     # line points (fraction of width, fraction of height from top); drawn in two stages
     "stage1": {"t": w(133), "dur": 1.0, "pts": [[0, 0.18], [0.5, 0.2], [0.72, 0.42]]},
     "stage2": {"t": w(138), "dur": 0.85, "pts": [[0.72, 0.42], [1.0, 0.86]]},
     "notes": [{"text": "relief", "x": 0.9, "y": 0.3, "t": w(133)},
               {"text": "bigger drops", "x": 0.6, "y": 0.95, "t": w(138)}]},
    {"type": "circle", "cx": 80 + 0.72 * 520, "cy": 170 + 0.42 * 420, "rx": 70, "ry": 60, "t": w(136, 0.05)},
    {"type": "mono", "text": "late 2027", "x": 200, "y": 380, "t": w(135),
     "size": 32},
    {"type": "card", "src": "H1.mp4", "x": 690, "y": 120, "w": 310, "h": 520, "t": w(131, -0.1), "tag": "forecasts",
     "rot": 2.0, "from": "right", "clip_in": 2.0},
]

P["L08a"] = [
    {"type": "label", "text": "a glitch?", "x": 80, "y": 50, "t": w(142), "size": 52},
    {"type": "strike", "x": 70, "y": 100, "w": 330, "t": w(145, 0.15)},
    {"type": "card", "src": "L4.mp4", "x": 70, "y": 200, "w": 560, "h": 340, "t": w(146), "tag": "long-term contracts",
     "rot": -1.5, "from": "left", "clip_in": 0.5},
    {"type": "card", "src": "J1.mp4", "x": 520, "y": 470, "w": 470, "h": 300, "t": w(150, -0.1), "tag": "biggest buyers",
     "rot": 2.0, "from": "right", "clip_in": 1.0},
]

P["L08b"] = [
    {"type": "mono", "text": "supply", "x": 80, "y": 40, "t": 67.05, "size": 30, "color": "#7a766e"},
    {"type": "stack", "x": 80, "y": 90, "w": 920, "h": 140, "t": 67.05, "label_size": 34, "rest_label": "what's left",
     "rest_t": w(159),
     "segs": [{"t": w(152), "dur": 1.1, "to": 0.82, "label": "locked up · years ahead", "color": INK, "hatch": True}]},
    {"type": "card", "src": "K1.mp4", "x": 70, "y": 330, "w": 600, "h": 360, "t": w(158, -0.1), "tag": "everyone else",
     "rot": -1.5, "from": "left", "clip_in": 1.0},
    {"type": "label", "text": "pays", "x": 720, "y": 420, "t": w(160), "size": 52, "dark": True},
]

ORDER = [b["beat"] for b in TL["beats"]]
assert set(ORDER) == set(P), set(ORDER) ^ set(P)

CLIPS = {f.name: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                    capture_output=True, text=True).stdout) for f in (HERE / "public").glob("*.mp4")}

scene = {
    "clips": CLIPS,
    "fps": 30, "total": TL["total"], "t0": TL["t0"],
    # pitch leaves room between panels so a resting camera never shows a neighbour
    "panel": {"w": 1080, "h": 880, "cols": 4, "screen_y": 330, "pitch_x": 1280, "pitch_y": 1600},
    "beats": TL["beats"],
    "chapters": [{"t": w(i, -0.3) if i else 0.0, "num": n, "name": s} for i, n, s in CHAPTERS],
    "panels": {b: P[b] for b in ORDER},
    # pull back to the whole desk over the last moments, after "what's left" is on screen
    "pullback": {"t": w(160, 0.1), "end": TL["total"]},
    "words": WORDS,
    "bold": ["12gb", "16gb", "8gb", "4gb", "13%", "higher", "price.", "15", "20%", "15%", "35%.", "17%.", "$100",
             "no", "new", "gaming", "gpu", "30", "years.", "ps6", "delay", "2028", "2029.", "2027", "tighter",
             "relief", "bigger", "drops", "2027,", "2028.", "glitch.", "biggest", "buyers", "lock", "up", "supply",
             "what's", "left."],
}
(HERE / "src" / "scene.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
print("scene.json:", sum(len(v) for v in P.values()), "elements in", len(P), "panels")
