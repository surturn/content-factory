import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.looks import LookError, load_presets, needs_matte, resolve_look

PRESETS = load_presets()


def test_no_look_is_refused_and_lists_the_choices():
    with pytest.raises(LookError, match="studio.*natural|natural.*studio"):
        resolve_look(None, PRESETS)


def test_preset_by_name():
    assert resolve_look("studio", PRESETS)["backdrop"] == "darken"


def test_override_changes_one_thing_only():
    look = resolve_look({"preset": "studio", "accent": "#00e0ff"}, PRESETS)
    assert look["accent"] == "#00e0ff"
    assert look["backdrop"] == "darken"
    assert PRESETS["studio"]["accent"] != "#00e0ff"


@pytest.mark.parametrize("value", [
    "neon", {"preset": "studio", "colour": "#fff"}, {"preset": "studio", "backdrop": "lava"},
    {"preset": "studio", "backdrop": "image"},
])
def test_bad_look_refused(value):
    with pytest.raises(LookError):
        resolve_look(value, PRESETS)


def test_every_preset_resolves():
    for name in PRESETS:
        resolve_look(name, PRESETS)


def test_matte_only_when_something_goes_behind_the_speaker():
    natural, studio = resolve_look("natural", PRESETS), resolve_look("studio", PRESETS)
    assert needs_matte(natural, []) is False
    assert needs_matte(natural, ["text-behind"]) is True
    assert needs_matte(studio, []) is True


def test_warm_needs_the_cut_out():
    warm = resolve_look("warm", PRESETS)
    assert warm["backdrop"] == "dim" and warm["lut"].endswith("portra400.cube")
    assert needs_matte(warm, []) is True


def test_every_preset_has_every_setting():
    assert len({frozenset(p) for p in PRESETS.values()}) == 1


def test_a_mood_needs_the_cut_out_so_the_face_stays_clear():
    assert needs_matte(resolve_look("natural", PRESETS), ["mood"]) is True
