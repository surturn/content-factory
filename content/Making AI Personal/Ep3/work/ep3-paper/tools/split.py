"""Cut out/paper_full.mp4 into one insert per beat (out/part3/<beat>.mp4), frame exact."""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
s = json.loads((HERE / "src" / "scene.json").read_text(encoding="utf-8"))
(HERE / "out" / "part3").mkdir(parents=True, exist_ok=True)
for b in s["beats"]:
    a, e = round(b["start"] * 30), round((b["start"] + b["dur"]) * 30)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(HERE / "out" / "paper_full.mp4"), "-vf",
                    f"trim=start_frame={a}:end_frame={e},setpts=PTS-STARTPTS", "-an", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
                    str(HERE / "out" / "part3" / f"{b['beat']}.mp4")], check=True)
    print(b["beat"], e - a, "frames")
