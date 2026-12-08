import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_short as bs
import timeline as tl


def test_speech_print_matches_studio():
    # values taken from a caption file OpenFilm 0.5.4 wrote itself
    assert tl.speech_print([]) == "811c9dc5"
    lines = ["Laptop or phone", "still works, keeping", "it a bit", "longer may be",
             "your cheapest upgrade", "and if your", "business depends on",
             "hardware, put higher", "memory costs now,", "comment down below", "on the advice"]
    assert tl.speech_print(lines) == "741cfa17"


def words(*spec):
    return [{"word": w, "start": s, "end": e} for w, s, e in spec]


def test_speech_captions_carry_note_style_and_safe_zone(tmp_path):
    cues = [bs.Cue(0.0, 1.0, [(0.0, "Q&A", False), (0.5, "now", True)])]
    bs.write_vtt(cues, tmp_path / "captions" / "captions.vtt", speech=True)
    text = (tmp_path / "captions" / "captions.vtt").read_text(encoding="utf-8")
    assert f"{tl.SPEECH_NOTE} {tl.speech_print(['Q&A now'])}" in text
    assert "STYLE" in text and "line:72%,end" in text
    assert "Q&amp;A <00:00:00.500><c.em>now</c>" in text


def test_film_uses_the_studio_captions_and_links_shot_to_voice(tmp_path):
    seg = bs.Seg(src_in=1.0, src_out=2.0, at=0.0, words=[0])
    bs.write_film(tmp_path, "assets/a.mp4", "assets/voice.wav", [seg], [], None, [])
    film = (tmp_path / "film.html").read_text(encoding="utf-8")
    assert 'src="captions/captions.vtt"' in film
    assert '<video id="s1" data-link="s1"' in film
    assert '<audio id="v1" data-link="s1"' in film


def test_transcript_cues_are_in_source_time():
    cues = bs.transcript_cues(words(("one", 3.0, 3.4), ("two.", 3.5, 3.9), ("three", 7.0, 7.4)), 8.0)
    assert [c.start for c in cues] == [3.0, 7.0]
    assert [w for _, w, _ in cues[0].words] == ["one", "two."]
