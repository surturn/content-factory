import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import Seg, probe
from fx.pipeline import bare_props, cover, cutout_verdict, frame_ids, hdr_filter, head_top, make_base, reuse_frames


@pytest.fixture(scope="module")
def rotated(tmp_path_factory):
    """1280x720 coded, shown as 720x1280, like a phone held upright."""
    d = tmp_path_factory.mktemp("rot")
    flat, out = d / "flat.mp4", d / "rot.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=30:d=4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(flat)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-display_rotation", "90", "-i", str(flat),
                    "-c", "copy", str(out)], check=True)
    return out


def test_probe_reports_the_upright_size(rotated):
    info = probe(rotated)
    assert (info["width"], info["height"]) == (720, 1280)


def test_base_is_upright_1080x1920(rotated, tmp_path):
    dst = tmp_path / "base.mp4"
    make_base(rotated, [Seg(0.0, 1.0, at=0.0), Seg(2.0, 3.0, at=1.0)], dst)
    info = probe(dst)
    assert (info["width"], info["height"]) == (1080, 1920)
    assert info["duration"] == pytest.approx(2.0, abs=1 / 30)
    assert not info["has_audio"]


def test_cover_does_not_crop_9x16_sources():
    assert cover(Seg(0, 1, ax=500, ay=600), {"width": 720, "height": 1280}) == (0, 0, 500, 600)


def test_cover_crops_landscape_around_the_face_and_stays_inside():
    # 1920x1080: padded view has the picture at y=656.25; a face at the far left
    crop_x, crop_y, ax, ay = cover(Seg(0, 1, ax=20, ay=900), {"width": 1920, "height": 1080})
    assert (crop_x, crop_y) == (0, 0)
    assert 0 <= ax <= 1080 and 0 <= ay <= 1920


def test_head_top_is_the_first_row_with_a_person(tmp_path):
    a = np.zeros((100, 60), np.uint8)
    a[30:, 20:40] = 255
    for i in (1, 2, 3):
        im = Image.new("RGB", (60, 100), "white")
        im.putalpha(Image.fromarray(a))
        im.save(tmp_path / f"{i:06d}.webp", lossless=True)
    assert head_top(tmp_path, 1, 3) == pytest.approx(0.30)


def test_frame_ids_follow_the_source_so_recuts_reuse_the_cut_out():
    info = {"width": 720, "height": 1280}
    a = frame_ids([Seg(0.0, 0.1, at=0.0), Seg(1.0, 1.1, at=0.1)], info)
    moved = frame_ids([Seg(1.0, 1.1, at=0.0), Seg(0.0, 0.1, at=0.1)], info)
    assert len(a) == 6 and sorted(a) == sorted(moved) and a != moved


def test_reuse_links_matching_frames_only(tmp_path):
    old, new = tmp_path / "cut-old", tmp_path / "cut-new"
    old.mkdir()
    for n in (1, 2):
        (old / f"{n:06d}.webp").write_bytes(bytes([n]))
    (old / "index.json").write_text(json.dumps({"settings": "s", "ids": ["a", "b"]}))
    new.mkdir()
    assert reuse_frames(old, new, "s", ["b", "c", "a"]) == 2
    assert (new / "000001.webp").read_bytes() == bytes([2])
    assert not (new / "000002.webp").exists()
    other = tmp_path / "cut-other"
    other.mkdir()
    assert reuse_frames(old, other, "changed settings", ["a"]) == 0


def test_cutout_fallback_is_explained():
    assert cutout_verdict({"empty": 0, "jitter": 0.1}, 0.2) == (True, "used")
    ok, note = cutout_verdict({"empty": 3, "jitter": 0.1}, 0.2)
    assert not ok and "3 empty frames" in note


def test_stage_effects_copies_pictures_and_the_still_before_a_tear(tmp_path):
    from fx.effects import FxEvent
    from fx.pipeline import stage_effects

    content, work = tmp_path / "content", tmp_path / "work"
    (content / "photos").mkdir(parents=True)
    work.mkdir()
    Image.new("RGB", (40, 30), "red").save(content / "photos" / "a.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc=size=108x192:rate=30:duration=2", str(work / "base.mp4")], check=True)
    events = [FxEvent("collage", "proof", 0.2, 0.6, None, None, ("photos/a.png",)),
              FxEvent("tear-paper", "transition", 1.0, 1.9, None, None)]
    extra = stage_effects(content, work, events)
    assert (work / extra[0]["assets"][0]).is_file()
    assert (work / extra[1]["still"]).is_file()
    assert "hand" not in extra[1]


def test_stage_effects_uses_a_named_page_instead_of_the_frame_before(tmp_path):
    from fx.effects import FxEvent
    from fx.pipeline import stage_effects

    content, work = tmp_path / "content", tmp_path / "work"
    content.mkdir()
    work.mkdir()
    Image.new("RGB", (40, 30), "blue").save(content / "page.jpg")
    [extra] = stage_effects(content, work, [FxEvent("tear-away", "transition", 0.0, 1.2, None, None,
                                                    page="page.jpg")])
    assert extra["page"] and extra["still"] == "fx/page.jpg"
    assert Image.open(work / extra["still"]).getpixel((5, 5))[2] > 200


def test_sdr_gets_no_tonemap():
    assert hdr_filter({"transfer": "bt709"}) == "" and hdr_filter({"transfer": ""}) == ""


@pytest.mark.parametrize("transfer", ["smpte2084", "arib-std-b67"])
def test_hdr_base_comes_out_bt709(tmp_path, transfer):
    raw = tmp_path / "hdr.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=720x1280:r=30:d=2",
                    "-vf", f"format=yuv420p10le,setparams=color_primaries=bt2020:color_trc={transfer}:colorspace=bt2020nc",
                    "-c:v", "libx264", str(raw)], check=True)
    assert probe(raw)["transfer"] == transfer
    make_base(raw, [Seg(0.0, 1.0, at=0.0)], tmp_path / "base.mp4")
    assert probe(tmp_path / "base.mp4")["transfer"] == "bt709"


def test_the_torn_page_still_keeps_the_mood():
    bare = bare_props({"cues": [1], "effects": [1], "footage": [1], "moods": [1], "look": {}})
    assert bare == {"cues": [], "effects": [], "footage": [], "moods": [1], "look": {}}
