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


FILM = '<video id="s1" src="assets/a.mp4#t=0,2" at="0.0"></video>\n'


def draft(tmp_path, film=FILM):
    proj = tmp_path / "projects" / "take"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "film.html").write_text(film, encoding="utf-8")
    bs.write_vtt([bs.Cue(0.0, 1.0, [(0.0, "hello", False), (0.5, "there", False)])],
                 proj / tl.CAPTIONS, speech=True)
    tl.finish_draft(proj)
    return proj


def change(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_no_timeline_is_none_and_a_build_makes_a_draft(tmp_path):
    assert tl.state(tmp_path / "projects" / "take") is tl.Timeline.NONE
    assert tl.state(draft(tmp_path)) is tl.Timeline.DRAFT


def test_a_moved_clip_makes_it_edited(tmp_path):
    proj = draft(tmp_path)
    change(proj / "film.html", 'at="0.0"', 'at="1.5"')
    assert tl.state(proj) is tl.Timeline.EDITED


def test_changed_words_make_it_edited(tmp_path):
    proj = draft(tmp_path)
    change(proj / tl.CAPTIONS, "there", "their")
    assert tl.state(proj) is tl.Timeline.EDITED


def test_a_changed_caption_style_or_position_makes_it_edited(tmp_path):
    proj = draft(tmp_path)
    change(proj / tl.CAPTIONS, "line:72%,end", "line:50%,end")
    assert tl.state(proj) is tl.Timeline.EDITED


def test_captions_studio_rebuilt_stay_a_draft(tmp_path):
    # what Studio does on first open: new timings and grouping, a new fingerprint
    proj = draft(tmp_path)
    cues = [bs.Cue(0.1, 0.6, [(0.1, "hello", False)]), bs.Cue(0.6, 1.2, [(0.6, "there", False)])]
    bs.write_vtt(cues, proj / tl.CAPTIONS, speech=True)
    assert tl.state(proj) is tl.Timeline.DRAFT


def test_line_endings_alone_stay_a_draft(tmp_path):
    proj = draft(tmp_path)
    film = proj / "film.html"
    film.write_bytes(film.read_bytes().replace(b"\r\n", b"\n"))
    assert tl.state(proj) is tl.Timeline.DRAFT


def test_a_timeline_without_a_mark_counts_as_edited(tmp_path):
    proj = draft(tmp_path)
    (proj / tl.MARK).unlink()
    assert tl.state(proj) is tl.Timeline.EDITED


def test_an_edited_timeline_is_not_rebuilt(tmp_path):
    proj = draft(tmp_path)
    change(proj / "film.html", 'at="0.0"', 'at="1.5"')
    with pytest.raises(tl.TimelineEdited):
        tl.start_draft(proj, tmp_path / "replaced", redraft=False)
    assert 'at="1.5"' in (proj / "film.html").read_text(encoding="utf-8")


def test_redraft_saves_the_edited_timeline_first(tmp_path):
    proj = draft(tmp_path)
    change(proj / "film.html", 'at="0.0"', 'at="1.5"')
    tl.start_draft(proj, tmp_path / "replaced", redraft=True)
    (saved,) = (tmp_path / "replaced").iterdir()
    assert 'at="1.5"' in (saved / "film.html").read_text(encoding="utf-8")
    assert (saved / tl.CAPTIONS).is_file()
    assert not (proj / tl.MARK).exists()


def test_a_draft_may_be_rebuilt_without_saving(tmp_path):
    proj = draft(tmp_path)
    tl.start_draft(proj, tmp_path / "replaced", redraft=False)
    assert not (tmp_path / "replaced").exists() and not (proj / tl.MARK).exists()
