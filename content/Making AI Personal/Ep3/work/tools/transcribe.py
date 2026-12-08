"""Ep3 step 2: word-level transcripts for every clip (faster-whisper small, CUDA fp16).
Reads audio/*.wav, writes ep3-transcripts/<stem>.json  [{"word","start","end","prob"}]."""
import json, sys
from pathlib import Path
sys.path.insert(0, r"C:\Users\semutryr\Desktop\Content")
from batch_transcribe import add_cuda_dll_dirs
add_cuda_dll_dirs()
from faster_whisper import WhisperModel

here = Path(__file__).resolve().parent.parent
out = here / "ep3-transcripts"; out.mkdir(exist_ok=True)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "small"
model = WhisperModel(MODEL, device="cuda", compute_type="float16")
# glossary only (names), not the script, so the transcript shows what was really said
prompt = "Making AI Personal, Not Boring. Sydney. S10, PS5, PS6, SK Hynix, Micron, Samsung, TrendForce, Gartner, Nvidia, HBM, DRAM, Yongin, Idaho."
for wav in sorted((here / "audio").glob("*.wav")):
    if "screen_recording" in wav.stem:
        continue
    segs, info = model.transcribe(str(wav), language="en", word_timestamps=True, initial_prompt=prompt,
                                  vad_filter=False, condition_on_previous_text=False, beam_size=5)
    words = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3), "prob": round(w.probability, 3)}
             for s in segs for w in (s.words or []) if w.word.strip()]
    (out / f"{wav.stem}.json").write_text(json.dumps(words, indent=1), encoding="utf-8")
    print(wav.stem, len(words))
