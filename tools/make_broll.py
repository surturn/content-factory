"""Generate the starter artifact loops in broll-library/ with ffmpeg only.

Every loop is 4 s, 1080x1920, 30 fps, h264_nvenc (p4, cq 20) with a silent
AAC 192k track so it concatenates cleanly with talking-head footage.
No downloads: everything is drawn from lavfi sources.

drawbox has no time variable (its `t` is thickness), so anything animated in
drawbox or rgbashift is driven per frame through a sendcmd script that
targets named filter instances (drawbox@band, rgbashift, ...).

Usage:  python tools/make_broll.py            (all loops)
        python tools/make_broll.py vhs-static-glitch film-grain-burn
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "broll-library"
W, H, FPS, DUR = 1080, 1920, 30, 4
FRAMES = FPS * DUR

ENCODE = [
    "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20", "-pix_fmt", "yuv420p",
    "-g", str(FPS), "-c:a", "aac", "-b:a", "192k", "-shortest",
    "-movflags", "+faststart",
]


def pulse(t: float) -> float:
    """Sharp pulse once per second, periodic over the 4 s loop."""
    return abs(math.sin(math.pi * t)) ** 6


def sendcmd_script(frame_cmds) -> str:
    """frame_cmds(t) -> list of (target, param, value). One line per frame."""
    lines = []
    for f in range(FRAMES):
        t = f / FPS
        cmds = frame_cmds(t)
        if cmds:
            body = ", ".join(f"{tgt} {par} {val}" for tgt, par, val in cmds)
            lines.append(f"{t:.4f} {body};")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- vhs
def cmds_vhs(t):
    return [
        ("drawbox@band", "y", int((t * 540) % (H + 240)) - 120),
        ("drawbox@line", "y", int((t * 480 + 900) % H)),
    ]


def graph_vhs() -> str:
    return f"""
smptehdbars=s={W}x{H}:r={FPS}:d={DUR},format=yuv420p,
eq=brightness=-0.22:saturation=0.55:contrast=0.8,
noise=c0s=95:c0f=t+u:c1s=25:c1f=t+u:c2s=25:c2f=t+u,
sendcmd=f=CMD,
drawbox@band=x=0:y=-200:w=iw:h=90:color=white@0.22:t=fill,
drawbox@line=x=0:y=-200:w=iw:h=10:color=white@0.55:t=fill,
format=gbrp[base];
color=c=black:s=16x{H}:r={FPS}:d={DUR},format=gray,
geq=lum='128+70*sin(Y/9+T*31.4159)*gt(sin(Y/140+T*12.566),0.45)+10*sin(Y/3.1)',
scale={W}:{H}:flags=neighbor,format=gbrp[xmap];
color=c=0x808080:s={W}x{H}:r={FPS}:d={DUR},format=gbrp[ymap];
[base][xmap][ymap]displace=edge=wrap,
rgbashift=rh=6:bh=-6,eq=contrast=1.15,vignette=angle=PI/5,format=yuv420p[v]
"""


# ---------------------------------------------------------------- rgb pulse
def cmds_rgb(t):
    p = pulse(t)
    g1, g2 = round(24 * p), round(12 * p)
    a = round(30 * p)
    return [
        ("drawbox@outer", "x", round(W * 0.10) - g1),
        ("drawbox@outer", "y", round(H * 0.25) - g1),
        ("drawbox@outer", "w", round(W * 0.80) + 2 * g1),
        ("drawbox@outer", "h", round(H * 0.47) + 2 * g1),
        ("drawbox@inner", "x", round(W * 0.16) + g2),
        ("drawbox@inner", "y", round(H * 0.29) + g2),
        ("drawbox@inner", "w", round(W * 0.68) - 2 * g2),
        ("drawbox@inner", "h", round(H * 0.39) - 2 * g2),
        ("rgbashift", "rh", a), ("rgbashift", "rv", round(a / 4)),
        ("rgbashift", "bh", -a), ("rgbashift", "bv", -round(a / 4)),
    ]


def graph_rgb() -> str:
    cy = round(H * 0.485)
    return f"""
color=c=0x050507:s={W}x{H}:r={FPS}:d={DUR},format=rgb24,
drawgrid=w=135:h=135:t=1:color=white@0.06,
sendcmd=f=CMD,
drawbox@outer=x=108:y=480:w=864:h=902:color=white@0.9:t=6,
drawbox@inner=x=173:y=557:w=734:h=749:color=0x00e5ff@0.7:t=3,
drawbox=x={W // 2 - 110}:y={cy - 2}:w=220:h=4:color=white@0.85:t=fill,
drawbox=x={W // 2 - 2}:y={cy - 110}:w=4:h=220:color=white@0.85:t=fill,
split[a][b];[b]gblur=sigma=18[g];[a][g]blend=all_mode=screen,
rgbashift=rh=0:bh=0:edge=smear,format=yuv420p[v]
"""


# ---------------------------------------------------------------- crt
def cmds_crt(t):
    return [("drawbox@roll", "y", int((t * 555) % (H + 300)) - 300)]


def graph_crt() -> str:
    return f"""
color=c=0x07130f:s={W}x{H}:r={FPS}:d={DUR},format=yuv420p,
drawgrid=w=90:h=90:t=2:color=0x1aff8c@0.16,
drawgrid=w=iw:h=4:t=1:color=black@0.6,
sendcmd=f=CMD,
drawbox@roll=x=0:y=-300:w=iw:h=300:color=0x1aff8c@0.09:t=fill,
noise=c0s=8:c0f=t+u,
eq=brightness='0.012*sin(t*47)+0.008*sin(t*113)':eval=frame,
vignette=angle=PI/4.5,format=yuv420p[v]
"""


# ---------------------------------------------------------------- frame drop
_FD = random.Random(1650)
_FD_SHIFTS = [
    (_FD.randint(8, 40), _FD.randint(-6, 6), _FD.randint(-6, 6))
    if _FD.random() < 0.22 else (0, 0, 0)
    for _ in range(FRAMES)
]


def cmds_framedrop(t):
    a, rv, bv = _FD_SHIFTS[min(FRAMES - 1, round(t * FPS))]
    return [("rgbashift", "rh", a), ("rgbashift", "rv", rv),
            ("rgbashift", "bh", -a), ("rgbashift", "bv", bv)]


def graph_framedrop() -> str:
    return f"""
gradients=s={W}x{H}:r={FPS}:d={DUR}:c0=0x00e5ff:c1=0xff2d95:c2=0x1a1aff:c3=0x0a0a0a:nb_colors=4:speed=0.04:seed=7,
drawgrid=w=180:h=180:t=2:color=black@0.35,
fps=10,fps={FPS},split=4[a][b][c][d];
[b]scale=27:48:flags=neighbor,scale={W}:{H}:flags=neighbor[px];
[c]crop={W}:260:0:500[band];
[d]scale=54:96:flags=neighbor,scale={W}:{H}:flags=neighbor,crop=540:540:270:1100[blk];
[a][px]overlay=enable='lt(mod(t,1),0.18)'[o1];
[o1][band]overlay=x='70*sin(t*40)':y=1300:enable='between(mod(t,1),0.4,0.7)'[o2];
[o2][blk]overlay=x=120:y=300:enable='between(mod(t,2),1.1,1.5)',
sendcmd=f=CMD,rgbashift=rh=0:bh=0:edge=smear,format=yuv420p[v]
"""


# ---------------------------------------------------------------- grain
_GR = random.Random(16)
_GR_SCRATCH = [(_GR.randint(0, W - 3), _GR.random() < 0.3) for _ in range(FRAMES)]


def cmds_grain(t):
    x, on = _GR_SCRATCH[min(FRAMES - 1, round(t * FPS))]
    return [("drawbox@scratch", "x", x if on else -10)]


def graph_grain() -> str:
    return f"""
color=c=0x3a2a1c:s={W // 2}x{H // 2}:r={FPS}:d={DUR},format=yuv420p,
noise=c0s=100:c0f=t+u:c1s=10:c1f=t,scale={W}:{H}:flags=bicubic,
eq=contrast=1.35:brightness=0.03,format=gbrp[grain];
gradients=s={W}x{H}:r={FPS}:d={DUR}:c0=0xff4800:c1=0xffb347:c2=0x000000:c3=0x000000:nb_colors=4:speed=0.02:seed=3,
format=yuv420p,eq=brightness='-0.30+0.10*sin(t*25)+0.06*sin(t*61)':eval=frame,format=gbrp[leak];
[grain][leak]blend=all_mode=screen:all_opacity=0.9,format=yuv420p,
sendcmd=f=CMD,
drawbox@scratch=x=-10:y=0:w=2:h=ih:color=white@0.35:t=fill,
vignette=angle=PI/4,format=yuv420p[v]
"""


LOOPS = {
    "vhs-static-glitch": (graph_vhs, cmds_vhs),
    "rgb-chromatic-pulse": (graph_rgb, cmds_rgb),
    "crt-scanlines-dark": (graph_crt, cmds_crt),
    "digital-frame-drop": (graph_framedrop, cmds_framedrop),
    "film-grain-burn": (graph_grain, cmds_grain),
}


def build(name: str, work: Path) -> Path:
    graph_fn, cmd_fn = LOOPS[name]
    cmd_file = f"{name}.cmd"
    (work / cmd_file).write_text(sendcmd_script(cmd_fn), encoding="utf-8")
    graph = graph_fn().strip().replace("\n", "").replace("CMD", cmd_file)
    (work / f"{name}.graph").write_text(graph, encoding="utf-8")
    out = LIB / f"{name}.mp4"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-/filter_complex", f"{name}.graph",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-map", "[v]", "-map", "0:a", "-t", str(DUR), "-r", str(FPS),
        *ENCODE, str(out),
    ]
    # cwd = work so the graph and sendcmd files are referenced by bare name
    # (avoids escaping Windows drive colons inside the filtergraph).
    subprocess.run(cmd, cwd=work, check=True)
    return out


def main(argv: list[str]) -> int:
    names = argv or list(LOOPS)
    bad = [n for n in names if n not in LOOPS]
    if bad:
        print(f"unknown loop(s): {bad}. Known: {list(LOOPS)}")
        return 2
    LIB.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for n in names:
            out = build(n, Path(tmp))
            print(f"ok  {out.relative_to(ROOT)}  {out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
