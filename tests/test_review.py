import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.review import KINDS, SCHEMA, ReviewError, ask, candidates, find_key, markdown, mmss, parse, pick_model, prompt

TEMPLATE = json.loads((ROOT / "template-short" / "template.json").read_text(encoding="utf-8"))


def test_key_found_under_the_name_sydney_used(tmp_path, monkeypatch):
    for name in ("GOOGLE_API_KEY", "google_api_key", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    (tmp_path / ".env").write_text("PIXABAY_API_KEY=p\ngoogle_api_key=abc\n", encoding="utf-8")
    assert find_key(tmp_path) == "abc"


def test_no_key_gives_none(tmp_path, monkeypatch):
    for name in ("GOOGLE_API_KEY", "google_api_key", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert find_key(tmp_path) is None


def test_prompt_takes_its_numbers_from_the_template():
    text = prompt(TEMPLATE)
    assert "1080x1920" in text
    assert "25%" in text and "72%" in text
    assert "top 173 px" in text


def test_schema_kinds_match():
    assert SCHEMA["properties"]["notes"]["items"]["properties"]["kind"]["enum"] == list(KINDS)


@pytest.mark.parametrize("t,secs", [("00:05", 5), ("1:05", 65), ("1:05.5", 65.5), ("0:00:10", 10)])
def test_mmss(t, secs):
    assert mmss(t) == secs


def test_unreadable_time_sorts_last():
    assert mmss("end") == float("inf")


def test_parse_sorts_by_time_and_clamps_severity():
    raw = json.dumps({"summary": "s", "hook": "h", "notes": [
        {"time": "01:10", "kind": "sound", "severity": 14, "note": "a", "fix": "b"},
        {"time": "00:02", "kind": "hook", "severity": 0, "note": "c", "fix": "d"},
        {"time": "00:30", "kind": "pacing", "severity": "x", "note": "e", "fix": "f"},
    ]})
    review = parse(raw)
    assert [n["time"] for n in review["notes"]] == ["00:02", "00:30", "01:10"]
    assert [n["severity"] for n in review["notes"]] == [1, 1, 10]


@pytest.mark.parametrize("raw", ["not json", "[]", '{"summary": "s"}'])
def test_parse_refuses_bad_answers(raw):
    with pytest.raises(ReviewError):
        parse(raw)


def test_markdown_table_escapes_pipes_and_names_the_worst():
    review = parse(json.dumps({"summary": "ok", "hook": "strong", "notes": [
        {"time": "00:04", "kind": "captions", "severity": 3, "note": "a | b", "fix": "x"},
        {"time": "01:20", "kind": "safe-zone", "severity": 7, "note": "card\nunder bar", "fix": "lower it"},
    ]}))
    page = markdown(review, "draft.mp4", "gemini-9-flash")
    assert "| 00:04 | captions | 3 | a / b | x |" in page
    assert "| 01:20 | safe-zone | 7 | card under bar | lower it |" in page
    assert "Worst: 01:20 safe-zone (severity 7)." in page


def test_markdown_without_notes():
    page = markdown({"summary": "", "hook": "", "notes": []}, "v.mp4", "m")
    assert page.rstrip().endswith("None.")


def test_pick_model_takes_the_newest_plain_flash():
    names = ["models/gemini-2.5-flash", "models/gemini-3.5-flash-lite", "models/gemini-3.5-flash",
             "models/gemini-3.5-flash-preview-tts", "models/gemini-3.5-pro", "models/gemini-3.5-flash-image",
             "models/gemini-10-flash-preview", "models/text-embedding-004"]
    assert pick_model(names) == "gemini-10-flash-preview"
    assert pick_model(names[:4]) == "gemini-3.5-flash"


def test_pick_model_prefers_stable_over_preview_of_the_same_version():
    assert pick_model(["gemini-3.5-flash-preview-05", "gemini-3.5-flash"]) == "gemini-3.5-flash"


def test_pick_model_honours_a_named_model():
    assert pick_model(["models/gemini-3.5-pro", "models/gemini-3.5-flash"], "gemini-3.5-pro") == "gemini-3.5-pro"
    with pytest.raises(ReviewError):
        pick_model(["models/gemini-3.5-flash"], "gemini-99-ultra")


def test_pick_model_without_flash_refuses():
    with pytest.raises(ReviewError):
        pick_model(["models/gemini-3.5-pro"])


def _err(code):
    from google.genai import errors
    cls = errors.ServerError if code >= 500 else errors.ClientError
    return cls(code, {"error": {"code": code, "message": "m", "status": "S"}})


def test_candidates_newest_first():
    assert candidates(["gemini-2.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"]) == \
        ["gemini-3.8-flash", "gemini-2.5-flash"]


def test_ask_retries_a_busy_model_then_moves_on():
    calls, waits = [], []

    def call(model):
        calls.append(model)
        if model == "new":
            raise _err(503)
        return "answer"
    assert ask(call, ["new", "old"], sleep=waits.append, log=lambda *_: None) == ("answer", "old")
    assert calls == ["new", "new", "new", "old"]
    assert waits == [10, 20]


def test_ask_stops_at_once_on_a_real_error():
    calls = []

    def call(model):
        calls.append(model)
        raise _err(400)
    with pytest.raises(ReviewError, match="answered 400"):
        ask(call, ["a", "b"], sleep=lambda _: None, log=lambda *_: None)
    assert calls == ["a"]


def test_ask_gives_up_when_every_model_is_busy():
    def call(model):
        raise _err(429)
    with pytest.raises(ReviewError, match="every model was busy"):
        ask(call, ["a", "b", "c", "d"], sleep=lambda _: None, log=lambda *_: None)


def test_cli_refuses_a_raw_take_before_looking_for_a_key(tmp_path, capsys):
    import review
    take = tmp_path / "content" / "P" / "Ep1" / "20261212_194749.mp4"
    take.parent.mkdir(parents=True)
    take.write_bytes(b"x")
    assert review.main([str(take)]) == 1
    assert "not sent" in capsys.readouterr().out
