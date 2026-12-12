"""Mood moments: from words in the plan to film times and Remotion props."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import Seg
from fx.moods import MoodError, MoodEvent, load_moods, resolve_moods
from fx.pipeline import write_props

WORDS = [{"word": f"w{i}", "start": float(i), "end": i + 0.5} for i in range(10)]
SEGS = [Seg(0.0, 10.0, at=0.0, words=list(range(10)))]


def moods(*entries, segs=SEGS):
    return resolve_moods({"moods": list(entries)}, WORDS, segs, load_moods())


def gloom(first, last, **extra):
    return {"name": "gloomy", "first": first, "last": last, **extra}


def test_a_mood_gets_film_times_from_its_words():
    assert moods(gloom(2, 4)) == [MoodEvent("gloomy", 2.0, 4.5, 1)]


def test_no_moods_is_an_empty_list():
    assert resolve_moods({}, WORDS, SEGS, load_moods()) == []


def test_unknown_name_lists_the_choices():
    with pytest.raises(MoodError, match="unknown.*'sad'.*gloomy"):
        moods({"name": "sad", "first": 1})


def test_missing_first_word_is_named():
    with pytest.raises(MoodError, match='mood 1.*"first"'):
        moods({"name": "gloomy"})


def test_a_cut_word_names_the_mood():
    with pytest.raises(MoodError, match="mood 1 .gloomy.: word 5 was cut"):
        moods(gloom(4, 5), segs=[Seg(0.0, 5.0, at=0.0, words=[0, 1, 2, 3, 4])])


def test_moods_may_not_overlap():
    with pytest.raises(MoodError, match="overlap"):
        moods(gloom(1, 4), gloom(3, 6))


def test_occurrence_picks_the_repeat():
    segs = [Seg(2.0, 4.0, at=0.0, words=[2, 3]), Seg(0.0, 6.0, at=2.0, words=[0, 1, 2, 3, 4, 5])]
    assert moods(gloom(2, 3, occurrence=2), segs=segs)[0].start == 4.0


def test_props_carry_the_preset_with_the_times(tmp_path):
    (tmp_path / ".fx").mkdir()
    path = write_props(tmp_path, SEGS, [], [], {}, None, False, moods=moods(gloom(2, 4)))
    got = json.loads(path.read_text())["moods"]
    assert got == [{"start": 2.0, "end": 4.5, "name": "gloomy", **load_moods()["gloomy"]}]
