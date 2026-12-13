"""Word timeline for the paper film: cuts/part3_beats.json (from tools/assemble.py 3 --plan) ->
src/timeline.json, with every word in film seconds (the film starts at the first voiceover beat)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
b = json.loads((HERE.parent / "cuts" / "part3_beats.json").read_text(encoding="utf-8"))
T0 = b[0]["tl_start"]
beats = [{"beat": x["beat"], "line": x["line"], "start": round(x["tl_start"] - T0, 3), "dur": x["dur"]} for x in b]
words = [{"w": w["w"], "t": round(x["tl_start"] - T0 + w["t"], 3), "e": round(x["tl_start"] - T0 + w["e"], 3),
          "line": x["line"]} for x in b for w in x["words"]]
(HERE / "src" / "timeline.json").write_text(json.dumps(
    {"t0": T0, "total": round(b[-1]["tl_start"] + b[-1]["dur"] - T0, 3), "beats": beats, "words": words},
    indent=0), encoding="utf-8")
print(f"{len(beats)} beats, {len(words)} words")
