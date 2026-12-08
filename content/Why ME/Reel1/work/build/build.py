"""Compile the "Why Me" reel: 1080x1920, 30fps, silent track (add music in-app)."""
import os
import subprocess
from pathlib import Path

FF = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin/ffmpeg.exe"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT.parent / "raw"  # footage and screenshots
OUT = ROOT / "build/seg"
OUT.mkdir(parents=True, exist_ok=True)

BG = "0x0B0D12"
BLUE = "0x319CE8"
BOLD = "C\\:/Windows/Fonts/segoeuib.ttf"
REG = "C\\:/Windows/Fonts/segoeui.ttf"
CHROME = "crop=1900:956:0:122"  # strip tabs, address and bookmarks bar, plus scrollbar
ENC = ["-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-an"]


def text(t, y, size=64, color="white", font=BOLD, box=None):
    s = f"drawtext=fontfile='{font}':text='{t}':x=90:y={y}:fontsize={size}:fontcolor={color}"
    if box:
        s += f":box=1:boxcolor={box}:boxborderw=22"
    return s


def pill(t):
    return text(t, 150, 52, BG, BOLD, BLUE)


def run(name, inputs, vf, dur=None):
    args = [str(FF), "-v", "error", "-y", *inputs]
    vf += ",setsar=1,fps=30"  # identical stream params so the final concat can stream-copy
    args += ["-filter_complex", vf] if "[" in vf else ["-vf", vf]
    if dur:
        args += ["-t", str(dur)]
    args += [*ENC, str(OUT / f"{name}.mp4")]
    subprocess.run(args, check=True)
    print("ok", name)


def still(path, dur):
    return ["-loop", "1", "-framerate", "30", "-t", str(dur), "-i", str(path)]


def card(n):
    return ["-i", str(ROOT / f"build/cards/s{n}.mp4")]


def proof(name, clip, cuts, speed, title, sub, url=None):
    """Landscape screen recording on brand background with title above."""
    parts, labels = [], []
    for i, (a, b) in enumerate(cuts):
        parts.append(f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{speed},{CHROME},scale=1080:-2,setsar=1[p{i}]")
        labels.append(f"[p{i}]")
    vf = ";".join(parts)
    vf += f";{''.join(labels)}concat=n={len(cuts)}:v=1:a=0,pad=1080:1920:0:700:color={BG},"
    vf += ",".join([text(title, 470, 96), text(sub, 600, 46, "0x9A9DA4", REG)])
    if url:
        vf += "," + text(url, 1290, 46, BLUE, BOLD)
    run(name, ["-i", str(RAW / clip)], vf)


# 1. Hook
run("01_hook", card(1), "null")
# 2. The "AI site": slow judgmental scroll on desktop, then the phone view
run("02_salon_desktop", still(ROOT / "build/sheets/salon_desktop.png", 4),
    "scale=1700:-1,crop=1080:1920:(iw-1080)/2:'min(t*150,ih-1920)',"
    + text("The free AI website.", 1600, 72, "white", BOLD, "0x0B0D12CC"), 4)
run("03_salon_mobile", still(ROOT / "build/sheets/salon_mobile3x.png", 3.5),
    "scale=1080:-1,crop=1080:1920:0:'min(t*480,ih-1920)',"
    + text("Now open it on a phone.", 1600, 72, "white", BOLD, "0x0B0D12CC"), 3.5)
# 3. Fail stamps, the turn, the process card
run("04_fails", card(2), "null")
run("05_chainsaw", card(3), "null")
run("06_process", card(4), "null")
# 4. Process b-roll
run("07_research", still(RAW / "screencapture-pinterest-pin-1049409150727788117-2026-10-08-17_54_42.png", 2.5),
    "scale=1080:-1,crop=1080:1920:0:'min(t*120,ih-1920)'," + pill("02  Research"), 2.5)
run("08_design", still(RAW / "screencapture-figma-design-8LsV36NHxBl7VMXp9BJPBN-Fenn-Atelier-key-screens-concept-2026-10-08-19_59_17.png", 2.5),
    f"crop=816:880:663:0,scale=1080:-2,pad=1080:1920:0:(oh-ih)/2:color={BG}," + pill("03  Design"), 2.5)
run("09_build", still(RAW / "screencapture-github-surturn-fenn-atelier-2026-10-08-19_59_39.png", 2.5),
    f"crop=1150:2895:400:0,scale=1080:-2,crop=1080:1920:0:'min(t*240,ih-1920)'," + pill("04  Build"), 2.5)
# 5. Proof
proof("10_fenn", "CutFragrance.mp4", [(0, 3), (14, 20.5)], 1.5,
      "Fenn Atelier", "Makeup studio concept. 3-step booking.", "fenn-atelier.vercel.app")
proof("11_halcyne", "CutHalcyne.mp4", [(0, 9)], 2,
      "Halcyne", "Fragrance house concept.")
proof("12_portfolio", "CutmyPortfolio.mp4", [(3.2, 7.7)], 1,
      "Built by me", "Sydney Kamau. Invonics. Nairobi.")
# 6. End card
run("13_end", card(5), "null")

# Join, add a silent stereo track so every platform accepts the upload
segs = sorted(OUT.glob("*.mp4"))
lst = OUT / "list.txt"
lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs))
final = ROOT.parent / "final" / "WhyMe_Reel_v1.mp4"
subprocess.run([str(FF), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart", str(final)], check=True)
print("done", final)
