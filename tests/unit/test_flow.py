# tests/unit/test_flow.py (all data is invented; no AI model)
import json
import subprocess
from datetime import date
from types import SimpleNamespace as N
import pytest
from audit import prepare, run, scene
from audit.models import Coverage, Form, Item, StageResult
from audit.parts import fixed
from audit.report import html
from audit.screen_text import blocks, join
from audit.speech import extra_words, join_spelling, sentences
from audit.stage import load, save
from audit.timeline import build, differences, logos, only_spelling


def film(path, seconds, *more, picture="testsrc2=s=360x640:r=30"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{picture}:d={seconds}", *more,
                    "-pix_fmt", "yuv420p", "-shortest", str(path)], check=True)


def prepared(folder, name="video.mp4"):
    (folder / "input.json").write_text(json.dumps({"video": name}), encoding="utf-8")
    return prepare.work(folder, 1).data


@pytest.mark.parametrize("seconds", [2, 0.5])
def test_silent_and_very_short_videos_finish(tmp_path, seconds):
    film(tmp_path / "video.mp4", seconds)
    data = prepared(tmp_path)
    assert data["has_sound"] is False and data["loudness"] is None and data["frames"][0]["time"] == 0
    times = [f["time"] for f in data["frames"]]
    assert times == sorted(times) and data["picture_complete"]


def test_sound_cuts_and_silence_have_real_times(tmp_path):
    film(tmp_path / "video.mp4", 6, "-f", "lavfi", "-i", "aevalsrc='if(between(t,2,4),0,0.3*sin(900*t))':d=6",
         "-vf", "drawbox=c=white:t=fill:enable='gte(t,3)'", picture="color=c=black:s=360x640:r=30")
    data = prepared(tmp_path)
    assert data["cuts"] == pytest.approx([3.0], abs=0.05)
    assert data["silences"][0] == pytest.approx([2, 4], abs=0.1)
    assert (tmp_path / "audio.wav").stat().st_size > 100_000


def test_short_text_between_two_planned_frames_is_caught(tmp_path):
    text = ("drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='CURES PAIN':fontsize=60:fontcolor=white:"
            "x=10:y=300:enable='between(t,4.1,4.4)'")
    film(tmp_path / "video.mp4", 6, "-vf", text, picture="color=c=black:s=360x640:r=30")
    assert any(4.1 <= t <= 4.4 for t in prepared(tmp_path)["scan_alerts"])


def test_bad_files_are_refused(tmp_path):
    (tmp_path / "video.mp4").write_bytes(b"not a video")
    with pytest.raises(RuntimeError):
        prepared(tmp_path)
    form = Form(state="draft", speech_languages=["en"], text_languages=["en"])
    for name in ("missing.mp4", "notes.txt"):
        with pytest.raises(ValueError):
            run.new_run(tmp_path / name, "atog", None, form, date(2026, 12, 23))


def seen(time, text, score=0.9, top=100):
    return {"time": time, "text": text, "score": score, "box": [10, top, 200, top + 30], "frame": f"{time}.jpg"}


def test_repeated_text_is_joined_but_other_numbers_are_not():
    items = join([seen(1, "TANISHQ"), seen(1.5, "TANISHO", 0.99), seen(2, "TANISHQ"), seen(2.5, "TANISHQ")])
    assert [(i.text, i.readings, i.start, i.end) for i in items] == [("TANISHQ", 3, 1, 2.5)]
    items = join([seen(1, "Use code LOVE15"), seen(1.5, "Use code LOVE51"), seen(2, "Use code LOVE15")])
    assert {(i.text, i.readings) for i in items} == {("Use code LOVE15", 2), ("Use code LOVE51", 1)}
    assert len(join([seen(1, "Ad"), seen(6, "Ad")])) == 2               # shown twice, not for 5 seconds
    assert {i.text for i in join([seen(t, x) for t, x in ((1, "it cures you"), (1.5, "it cures you"),
                                                         (2, "it cares you"), (2.5, "it cares you"))])} \
        == {"it cures you", "it cares you"}                             # a repeated other reading is kept


def test_a_phrase_split_over_two_pieces_or_lines_is_found():
    def piece(text, left, top, start=1, end=3):
        return Item(source="screen", text=text, box=[left, top, left + 100, top + 30], start=start, end=end, readings=2)
    found = blocks([piece("premature", 10, 100), piece("ejaculation gone", 10, 135), piece("Ad", 10, 900)])
    assert [(i.text, i.start, i.end, i.readings) for i in found] == [("premature ejaculation gone", 1, 3, 2)]
    assert [i.text for i in blocks([piece("box", 120, 102), piece("plain", 10, 100)])] == ["plain box"]
    assert blocks([piece("plain", 10, 100, 1, 2), piece("box", 120, 100, 3, 4)]) == []       # not at the same time


def part(start, end, text, p=0.1):
    words = text.split()
    step = (end - start) / len(words)
    return N(start=start, end=end, text=text, no_speech_prob=p,
             words=[N(start=start + i * step, end=start + (i + 1) * step, word=" " + w) for i, w in enumerate(words)])


def test_song_words_and_spelled_codes():
    assert [x["text"] for x in extra_words([part(4, 6, "who is that girl")], [])] == ["who is that girl"]
    assert extra_words([part(4, 6, "who is that girl")], [part(4, 6, "who is that girl")]) == []
    assert extra_words([part(4, 6, "who is that girl", 0.8)], []) == []
    assert join_spelling("Use L-O-V-E-1-5 now") == "Use LOVE15 now"
    assert join_spelling("a well-made, 3-in-1 ring") == "a well-made, 3-in-1 ring"


def test_each_sentence_gets_its_own_time():
    lines = sentences([part(0, 10, "It is gold. It looks lovely. Use code L-O-V-E-1-5 now")])
    assert [i.text for i in lines] == ["It is gold.", "It looks lovely.", "Use code LOVE15 now"]
    assert all(a.end <= b.start for a, b in zip(lines, lines[1:])) and lines[1].start > 2


def test_speech_and_subtitle_differences():
    items = [Item(id="S1", source="speech", start=1, end=4, text="And I like to carry a bit of foam with me"),
             Item(source="screen", start=1, end=2, text="I like to carry a bit of home"),
             Item(source="screen", start=2.5, end=4, text="with me and if I can help"),
             Item(source="screen", start=1, end=4, text="FORCES OF FASHION")]
    assert [(d["heard"], d["shown"]) for d in differences(items)] == [("foam", "home")]
    assert only_spelling("recognize", "recognise") and not only_spelling("love51", "love15")
    assert not only_spelling("can", "can't") and not only_spelling("foam", "home")


def test_a_logo_is_set_aside_but_a_subtitle_and_a_short_code_are_not():
    def at(n, text, start, end, top, left=400, right=600):
        return Item(id=f"T{n}", source="screen", text=text, start=start, end=end, box=[left, top, right, top + 20])
    logo = [at(1, "FORCES", 0, 8, 50), at(2, "EFORCES", 9, 15, 50), at(3, ":FORCES", 16, 22, 50), at(4, "FOCHN", 23, 23, 50)]
    lines = [at(10 + n, t, n * 5, n * 5 + 4, 900, 100, 700) for n, t in
             enumerate(["your jewellery comes to", "a piece of gold", "use code LOVE51", "tap the link", "now"])]
    assert logos(logo + lines, 30) == {"T1", "T2", "T3", "T4"}
    said = Item(id="S1", source="speech", start=0, end=4, text="whether your jewelry comes to this")
    assert differences([said, *lines]) == []


def test_text_is_blurred_only_in_the_copy_for_qwen(tmp_path):
    import cv2
    import numpy as np
    (tmp_path / "frames").mkdir()
    picture = np.zeros((400, 200, 3), np.uint8)
    picture[200:220:2, 50:150] = 255
    file = tmp_path / "frames" / "a.jpg"
    cv2.imwrite(str(file), picture)
    before = file.read_bytes()
    copy = cv2.imread(scene.smaller(file, 640, [[50, 200, 150, 220]]))
    assert copy[205:215, 60:140].std() < 25 < cv2.imread(str(file))[205:215, 60:140].std()
    assert file.read_bytes() == before


def test_unbuilt_stage_is_partial_and_parts_cover_everything():
    skipped = StageResult(status="skipped", coverage=[Coverage(source="sound", status="partial", note="n")])
    state = {c.source: c.status for c in build({"sound": skipped}, {"state": "draft"}).coverage}
    assert state["sound"] == "partial" and state["speech"] == "failed"
    for seconds in (0.5, 2, 3, 9, 12.1, 60, 120):
        parts = fixed(seconds)
        assert parts[0].start == 0 and parts[-1].end == seconds
        assert all(a.end == b.start for a, b in zip(parts, parts[1:]))


def test_scene_says_unclear_and_how_much_it_saw(monkeypatch, tmp_path):
    frames = [{"time": float(t), "file": f"{t}.jpg"} for t in range(40)]
    save(tmp_path, "context", StageResult(status="done", data={"form": {"product": "unknown"}, "brand": "B"}))
    save(tmp_path, "prepare", StageResult(status="done", data={
        "frames": frames, "cuts": [float(t) for t in range(1, 40)], "seconds": 40.0}))
    monkeypatch.setattr(scene, "smaller", lambda path, side, boxes=(): str(path))
    monkeypatch.setattr(scene, "ask", lambda *a, **k: None)
    assert scene.work(tmp_path, 1).status == "failed"
    good = {"main_action": "a hand", "product_visible": "yes", "plain_box_visible": "no", "sensitive_content": "unclear"}
    monkeypatch.setattr(scene, "ask", lambda *a, **k: good)
    monkeypatch.setattr(scene, "client", lambda: N(list=lambda: N(models=[])))
    result = scene.work(tmp_path, 1)
    assert "of 40 shots" in result.coverage[0].note and result.coverage[0].status == "partial"
    assert result.items[0].text == "a hand"


def test_text_from_a_video_cannot_change_the_page():
    data = {"brand": "B", "brief": None, "seconds": 5, "never_say": "x", "input": {"original_name": "v", "video": "v.mp4", "today": "d"},
            "photos": {}, "decision": {"decision": "Needs a person", "must_fix": 0, "waiting": 0, "checks_done": 0, "checks_total": 0, "waiting_groups": {}},
            "coverage": [], "not_built": [], "results": [], "differences": [], "questions": [], "stages": {}, "versions": {}, "left_out": [],
            "timeline": [{"start": 1, "source": "screen", "text": "<script>alert('approve')</script>", "readings": 1}]}
    page = html(data)
    assert "<script>alert" not in page and "&lt;script&gt;" in page
