# tests/unit/test_tips.py (Phase 6; all data is invented; no AI model)
import json
import re
from datetime import date
import cv2
import numpy as np
import pysubs2
import pytest
from jinja2 import UndefinedError
from audit import advice, decide, product, report, run, tips, words
from audit.models import CheckResult, Coverage, Form, Item, Music, Rule, StageResult
from audit.music import music_result
from audit.parts import fixed, named
from audit.sound import stretches
from audit.stage import load, save

TODAY = date(2026, 12, 24)
FULL = dict(has_music="yes", track="Song, Artist", came_from="Shop", licence_holder="Brand", platforms_and_countries="Instagram, India",
            dates="2026-12-01 to 2027-01-31", paid_use="yes")
FACTS = {"seconds": 40.0, "has_sound": True, "loudness": -14.0, "cuts": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0], "silences": []}


def say_item(text, start, end, source="speech", readings=1, **more):
    return Item(id=f"{source}{start}", source=source, text=text, start=start, end=end, readings=readings, **more)


def form(**more):
    return Form(**{"state": "draft", "speech_languages": ["en"], "text_languages": ["en"], "platform": "instagram", **more})


def music_rule():
    return Rule(id="m", area="rules_safety", check="music", source="x", where=["sound"], fix_type="person")


def music(heard=True, has_sound=True, proof=(), **answers):
    more = {k: answers.pop(k) for k in ("boosted", "platform") if k in answers}
    f = form(music=Music(**answers), proof_files=list(proof), **more)
    return music_result(music_rule(), [say_item("Music", 4, 31, "sound")] if heard else [], f, TODAY, has_sound)


# ---- music
@pytest.mark.parametrize("answers, words_in", [
    ({}, "Nobody has given us details"), ({**FULL, "track": "not sure"}, "track name"),
    ({"has_music": "no"}, "the form says there is none"), ({**FULL, "dates": "2026-01-01 to 2026-02-01"}, "do not match"),
    ({**FULL, "platforms_and_countries": "YouTube"}, "do not match"), ({**FULL, "paid_use": "no", "boosted": True}, "do not match"),
    (FULL, "no proof file"), ({**FULL, "dates": "2026-99-99"}, "no proof file")])
def test_music_always_waits_and_says_why(answers, words_in):
    r = music(**answers)
    assert words_in in r.reason and decide.settle(r) == "waiting" and r.quote == "Music"


def test_music_with_proof_or_without_music_is_still_not_approved():
    for r in (music(**FULL, proof=["a.pdf"]), music(heard=False), music(heard=False, has_sound=False)):
        assert decide.settle(r) == "waiting" and not re.search("approved|copyright safe|allowed to use", r.reason)


def test_paid_ads_are_asked_about_unless_it_is_surely_not_an_ad():
    some = {**FULL, "paid_use": None}
    assert "paid ads" in music(**some).reason and "paid ads" in music(**some, boosted=True).reason
    not_ad = music(**some, boosted=False)
    assert "paid ads" not in not_ad.reason and "no proof file" in not_ad.reason and decide.settle(not_ad) == "waiting"


def test_music_windows_are_joined():
    assert stretches([(0, 4, True), (2, 6, True), (4, 8, False), (6, 10, False), (8, 12, True)]) == [(0, 6), (8, 12)]


# ---- tips
def kinds(facts=(), items=(), sound=(), logos=()):
    return [t.kind for _, t in tips.measured({**FACTS, **dict(facts)}, dict(sound), list(items), set(logos), fixed(40.0))]


def test_each_tip_comes_from_a_measurement():
    talk = say_item("hello there", 0.5, 2)
    assert kinds(items=[talk]) == []
    assert kinds({"loudness": -30}, [talk]) == ["low_volume"]
    assert kinds({"loudness": -30}) == []                       # nobody speaks, so quiet is not a fault
    assert kinds({"silences": [[10, 13]]}, [talk]) == ["silence"]
    assert kinds({"cuts": [5.0]}, [talk]) == ["unchanged_shot"]
    assert kinds(items=[say_item("hello", 6, 8)]) == ["late_start"]
    assert kinds(items=[talk], sound={"voice": "noise behind the voice"}) == ["noise"]


def test_text_that_is_too_short_but_not_subtitles_or_logos():
    long = say_item("order now and get free delivery in all cities", 8, 8.5, "screen", 2)
    talk = say_item("hello", 0, 1)
    assert kinds(items=[talk, long]) == ["short_text"]
    assert kinds(items=[talk, long, say_item(long.text, 8, 10)]) == []
    assert kinds(items=[talk, long], logos=[long.id]) == []


def test_opening_idea_is_marked_and_uses_the_creators_own_line(monkeypatch):
    later = say_item("this is my Halo ring", 9, 11)
    monkeypatch.setattr(tips, "ask", lambda *a, **k: {"answer": "no", "quote": ""})
    [(_, tip)] = tips.opening([say_item("so guess what", 0, 2), later], ["Halo"], fixed(40.0))
    assert tip.by_ai and later.text in tip.text and tip.proof_id == later.id
    assert tips.opening([say_item("my Halo ring", 0, 2)], ["Halo"], fixed(40.0)) == []
    monkeypatch.setattr(tips, "ask", lambda *a, **k: None)      # no answer is not a tip
    assert tips.opening([say_item("so guess what", 0, 2)], ["Halo"], fixed(40.0)) == []


def test_two_readings_must_agree_on_a_name_and_parts_cover_everything():
    lines = [say_item("a", 1, 2), say_item("b", 3, 4), say_item("c", 6, 8)]
    parts = named(lines, ["hook", "product", "ending"], ["hook", "claim", "ending"], 10)
    assert [p.name for p in parts] == ["hook", "other", "ending"]
    assert parts[0].start == 0 and parts[-1].end == 10 and all(a.end == b.start for a, b in zip(parts, parts[1:]))


# ---- sentences and fixes
def test_every_sentence_loads_and_a_missing_value_stops_it():
    with pytest.raises(UndefinedError):
        words.say("tip.silence", seconds="2")
    used = set(re.findall(r'say\(\s*f?"([a-z]+\.[a-z_]+)"', "".join(p.read_text(encoding="utf-8") for p in (run.ROOT / "audit").glob("*.py"))))
    assert len(used) > 15
    for key in used:
        group, name = key.split(".")
        assert name in words.sentences()[group], key
    for t in ("low_volume", "noise", "short_text", "late_start", "silence", "unchanged_shot"):
        assert t in words.sentences()["tip"]


def row(rule_id, check="banned_word", quote="cures", source="speech", state="draft", start=5.0, group="must_fix", basis="code", review=None, **more):
    rule = Rule(id=rule_id, area=more.pop("area", "rules_safety"), check=check, source="x", status="confirmed",
                words=["cures"], expected="LOVE15", claim="c", **more).model_dump()
    r = CheckResult(rule_id=rule_id, area=rule["area"], result="not_met", quote=quote, start=start, basis=basis, review=review,
                    proof_id=f"P{start}" if quote else None).model_dump()
    return {**r, "group": group, "fix": advice.fix_for(rule, r, source, state)}


def test_the_fix_follows_the_place_of_the_problem():
    assert [row("a", source=s)["fix"]["kind"] for s in ("speech", "screen", "caption")] == ["voice_over", "edit", "caption"]
    code = row("b", "exact_code", "LOVE51", "screen")["fix"]
    assert "LOVE51" in code["do"] and "LOVE15" in code["do"] and "LOVE15" in code["done"]
    assert "do not publish" in row("c", fixable=False)["fix"]["do"].lower()
    assert "published post" in row("d", state="published")["fix"]["do"]
    assert row("e", source="caption", state="published")["fix"]["kind"] == "caption"


def test_order_and_message_hide_what_is_not_proven():
    rows = [row("code", "exact_code", "LOVE51", "screen", area="brief", start=2.0), row("say", start=9.0), row("again", start=9.0),
            row("ai", "claim", "heals pain", start=1.0, basis="ai"), row("wait", quote="secret", group="waiting", start=3.0),
            row("yes", "claim", "fixes sleep", start=4.0, basis="ai", review="problem")]
    ideas = [{"text": "Trim it.", "by_ai": False}, {"text": "AI thought", "by_ai": True}]
    text = advice.message("B", "draft", rows, 2, ["Good volume."], ideas)
    assert text.index("cures") < text.index("LOVE51") and text.count("0:09") == 1 and "0:04" in text
    assert "heals pain" not in text and "0:01" not in text and "secret" not in text and "AI thought" not in text
    assert "still checking" in text and "Trim it." in text and "Good volume." in text


def test_subtitles_mark_lines_that_need_a_look(tmp_path):
    items = [say_item("It cures pain", 1, 2), say_item("A long line that needs more than one subtitle because it has many words and never seems to stop", 3, 8)]
    info = advice.subtitles(items, {items[0].id}, tmp_path / "s.srt")
    subs = pysubs2.load(str(tmp_path / "s.srt"))
    assert info["check"] == 1 and subs[0].plaintext == "[CHECK] It cures pain" and len(subs) >= 3
    assert subs[-1].end == 8000 and all(a.end <= b.start for a, b in zip(subs, subs[1:]))
    assert advice.subtitles([], set(), tmp_path / "none.srt") == {}


# ---- the golden rule: a tip never changes the decision
def test_tips_never_change_the_decision(tmp_path):
    results = [CheckResult(rule_id="a", area="brief", result="met", evidence="clear"),
               CheckResult(rule_id="b", area="brief", result="unclear", critical=False)]
    save(tmp_path, "verify", StageResult(status="done", data={"results": [r.model_dump() for r in results]}))
    before = decide.work(tmp_path, 1).data
    assert before["decision"] == "Ready for your sign-off"
    many = [{"part": "opening@0", "text": "Do not publish! must fix"}] * 50
    for result in (StageResult(status="done", data={"tips": many, "good": [], "parts": []}), StageResult(status="failed", error="x")):
        save(tmp_path, "tips", result)
        assert decide.work(tmp_path, 1).data == before
    assert "tips" not in (run.ROOT / "audit" / "decide.py").read_text(encoding="utf-8").split("def decide", 1)[1].split('"""', 2)[2]


# ---- photos and logos
def drawn(seed, size=(400, 300)):
    r = np.random.default_rng(seed)
    image = np.full((*size, 3), 235, np.uint8)
    for _ in range(40):
        x, y = int(r.integers(0, size[1])), int(r.integers(0, size[0]))
        cv2.rectangle(image, (x, y), (x + int(r.integers(8, 50)), y + int(r.integers(8, 50))), [int(c) for c in r.integers(0, 255, 3)], -1)
    return image


def test_logo_is_found_only_where_it_is():
    logo, scene = drawn(1, (120, 160)), drawn(2, (800, 500))
    assert product.logo_seen(logo, scene) < 10
    scene[300:480, 100:340] = cv2.resize(logo, (240, 180))
    assert product.logo_seen(logo, scene) >= 10
    assert product.logo_seen(np.zeros((50, 50, 3), np.uint8), scene) == 0


def test_no_photo_means_ask_the_brand(tmp_path):
    from audit.rules import product_result
    rule = Rule(id="p", area="product", check="product", source="x")
    none = product_result(rule, StageResult(status="done", data={"product": "Halo", "photos": 0, "closest": []}))
    assert none.wait_for == "ask_brand" and "Halo" in none.reason
    assert "did not run" in product_result(rule, StageResult(status="failed")).reason
    (tmp_path / "b" / "halo_ring").mkdir(parents=True)
    (tmp_path / "b" / "halo_ring" / "1.JPG").touch()
    assert len(product.photos_of("b", "Halo Ring", tmp_path)) == 1 and product.photos_of("b", "../", tmp_path) == []


def test_missing_proof_file_stops_at_the_start(tmp_path):
    (tmp_path / "v.mp4").write_bytes(b"x")
    with pytest.raises(ValueError, match="proof"):
        run.new_run(tmp_path / "v.mp4", "atog", None, form(proof_files=[str(tmp_path / "no.pdf")]), TODAY)


def test_a_published_video_is_not_told_to_wait_before_posting():
    from audit.advice import message
    assert "before you post" in message("B", "draft", [], 2, [], [])
    assert "before you post" not in message("B", "published", [], 2, [], [])
