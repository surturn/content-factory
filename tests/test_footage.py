import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.footage import FootageError, load_record, move, save_record, sync


def entry(**kw):
    return {"first": 1, "last": 3, "query": "busy cafe", "layout": "split", **kw}


def fresh():
    return sync([], {"footage": [entry()]})[0]


def approved():
    m = fresh()
    move(m, "approved", file="x.mp4", by_sydney=True)
    return m


def test_search_then_pick():
    m = fresh()
    move(m, "fetched", candidates=[{"letter": "a"}])
    move(m, "approved", file="raw/footage/x.mp4", by_sydney=True)
    assert (m["state"], m["file"]) == ("approved", "raw/footage/x.mp4")


def test_add_skips_search():
    assert approved()["state"] == "approved"


@pytest.mark.parametrize("to,kw", [("approved", {"file": "x.mp4"}),    # not by Sydney
                                   ("approved", {"by_sydney": True}),  # no file
                                   ("fetched", {"candidates": []}),    # nothing found
                                   ("wanted", {})])                    # not a move
def test_guards(to, kw):
    with pytest.raises(FootageError):
        move(fresh(), to, **kw)


@pytest.mark.parametrize("start", ["fetched", "approved"])
def test_back_to_wanted_clears(start):
    m = fresh()
    move(m, "fetched", candidates=[{"letter": "a"}])
    if start == "approved":
        move(m, "approved", file="x.mp4", by_sydney=True)
    move(m, "wanted")
    assert (m["state"], m["candidates"], m["file"]) == ("wanted", [], None)


@pytest.mark.parametrize("kw", [{"query": "empty cafe"}, {"first": 2}, {"last": 4}])
def test_changed_words_or_query_drops_approval(kw):
    [n] = sync([approved()], {"footage": [entry(**kw)]})
    assert n["state"] == "wanted"


def test_changed_layout_keeps_approval():
    [n] = sync([approved()], {"footage": [entry(layout="overlay")]})
    assert n["state"] == "approved"


def test_record_round_trip(tmp_path):
    assert load_record(tmp_path, "take1") == []
    save_record(tmp_path, "take1", [approved()])
    assert load_record(tmp_path, "take1")[0]["file"] == "x.mp4"
    assert (tmp_path / "work" / "footage" / "take1.json").is_file()
