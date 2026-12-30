# tests/unit/test_compare.py (Phase 9; invented drafts; no AI model)
import json
import wave
import cv2
import numpy as np
import pytest
from audit import compare, rules, verify
from audit.models import CheckResult, Coverage, Form, Item, Rule, StageResult
from audit.stage import results_of, save

FORM = Form(state="draft", speech_languages=["en"], text_languages=["en"]).model_dump(mode="json")
OK = {"source": "x", "status": "confirmed"}
CURE = Rule(id="no-cures", area="rules_safety", check="banned_word", words=["cures"], where=["screen", "caption"], **OK)
CODE = Rule(id="code", area="brief", check="exact_code", expected="LOVE15", where=["screen"], fix_type="edit", **OK)
CHEAP = Rule(id="cheap", area="brief", check="banned_word", words=["cheap"], where=["screen"], **OK)
OFFER = Rule(id="offer", area="brief", check="required_word", words=["15% off"], where=["screen"], **OK)
CLAIM = Rule(id="claim", area="rules_safety", check="claim", claim="It cures pain.", **OK)
SAY = Rule(id="say", area="brief", check="banned_word", words=["cheap"], where=["speech"], **OK)


def page(text, shade=60, quality=95, wide=360):
    """A soft picture with one line of text, saved as a JPG of the wanted quality."""
    y, x = np.mgrid[0:640, 0:360]
    image = np.stack([shade + 40 * np.sin(x / 40), shade + 40 * np.cos(y / 60), shade + 20 * np.sin((x + y) / 50)], -1).clip(0, 255).astype(np.uint8)
    cv2.putText(image, text, (20, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    (w, h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    image = cv2.resize(image, (wide, round(640 * wide / 360))) if wide != 360 else image
    return cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes(), [18, 318 - h, 22 + w, 328]


def voice(seed, seconds=2.0):
    return np.convolve(np.random.default_rng(seed).normal(0, 0.2, int(seconds * 16000)), np.ones(5) / 5, "same").astype(np.float32)


def draft(folder, wanted, screen, speech=(), quality=95, sha=None, shown=None, coverage=None, caption=None, wide=360, sound=None, ai=()):
    """screen: texts, 2 seconds each. shown: what the picture really shows, if the reader was wrong."""
    folder.mkdir()
    (folder / "frames").mkdir()
    items, frames = [], []
    for n, text in enumerate(screen):
        data, box = page((shown or screen)[n], 60 + 15 * n, quality, wide)
        (folder / f"frames/{n}.jpg").write_bytes(data)
        frames.append({"time": n * 2.0, "file": f"frames/{n}.jpg"})
        items.append(Item(id=f"T{n + 1}", source="screen", start=n * 2.0, end=n * 2 + 1.9, text=text, readings=4, frame=f"frames/{n}.jpg", box=[round(v * wide / 360) for v in box]))
    items += [Item(id=f"S{n + 1}", source="speech", start=n * 2.0, end=n * 2 + 2.0, text=t) for n, t in enumerate(speech)]
    if caption:
        items.append(Item(id="C1", source="caption", text=caption))
    if sound is not None:
        with wave.open(str(folder / "audio.wav"), "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
            f.writeframes((np.clip(sound, -1, 1) * 32767).astype(np.int16).tobytes())
    states = {"screen": "done", "speech": "done", "visual": "done", "sound": "partial", "caption": "done" if caption else "not_given", **(coverage or {})}
    save(folder, "context", StageResult(status="done", data={"rules": [r.model_dump(mode="json") for r in wanted], "form": FORM}))
    save(folder, "prepare", StageResult(status="done", data={"seconds": len(screen) * 2.0, "has_sound": sound is not None, "frames": frames}))
    save(folder, "timeline", StageResult(status="done", items=items, coverage=[Coverage(source=k, status=v) for k, v in states.items()]))
    (folder / "input.json").write_text(json.dumps({"sha256": sha or folder.name}), encoding="utf-8")
    save(folder, "judge", StageResult(status="done", data={"results": [a.model_dump() for a in ai]}))
    save(folder, "rules", StageResult(status="done", data={"results": [rules.check_rule(r, items, [Coverage(source=k, status=v) for k, v in states.items()], 10).model_dump() for r in wanted]}))
    save(folder, "verify", verify.work(folder, 1))
    return folder


def result(one, two, reviews1=None, reviews2=None):
    def answers(folder, reviews):
        out = results_of(folder, "verify")
        for r in out:
            r.review = (reviews or {}).get(r.rule_id)
        return out
    notes = {k: {"person": "Asha", "reason": "I looked"} for k in reviews2 or {}}
    links, same = compare.rows(one, answers(one, reviews1), two, answers(two, reviews2), notes)
    return {x["rule_id"]: x for x in links}, same


START = ["Hello friends", "this cures pain", "code LOVE51 now", "see you soon"]


def test_real_fixes_are_fixed_with_proof(tmp_path):
    one = draft(tmp_path / "a", [CURE, CODE, OFFER], START)
    two = draft(tmp_path / "b", [CURE, CODE, OFFER], ["Hello friends", "so soft and light", "code LOVE15 now", "15% off today"])
    links, same = result(one, two)
    assert {k: v["status"] for k, v in links.items()} == {"no-cures": "fixed", "code": "fixed", "offer": "fixed"} and not same
    assert "LOVE15" in links["code"]["reason"] and links["code"]["new"]["start"] == 4.0


@pytest.mark.parametrize("quality, wide", [(95, 360), (40, 360), (70, 480), (60, 270)])
def test_the_same_video_exported_twice_is_never_fixed(tmp_path, quality, wide):
    all_rules, sound = [CURE, CODE, OFFER, CLAIM, SAY], voice(1, 8)
    said = ["a cheap ring", "we love it", "use the code", "bye now"]
    one = draft(tmp_path / "a", all_rules, START, said, sound=sound)
    noise = np.random.default_rng(5).normal(0, 0.005, len(sound))
    for n, (read, heard) in enumerate([(START, said), (["Hello friends", "this cvres pain", "code LOVE15 now", "15% off"], ["a sheep ring", *said[1:]])]):   # the second reading is wrong everywhere
        two = draft(tmp_path / f"b{n}", all_rules, read, heard, quality=quality, wide=wide, shown=START, sound=sound * 0.8 + noise)
        for reviews in ({}, {r.id: "no_problem" for r in all_rules}):              # and even if a person says that all is fine
            links, same = result(one, two, {"claim": "problem", "say": "problem"}, reviews)
            assert same and links and "fixed" not in {v["status"] for v in links.values()}, (n, reviews, links)


@pytest.mark.parametrize("text", ["this helps cure pain", "this is curing pain", "this can cure pain", "this heals pain", "this cvres pain"])
def test_a_fix_that_only_looks_right_is_not_fixed(tmp_path, text):
    one = draft(tmp_path / "a", [CURE], START)
    links, _ = result(one, draft(tmp_path / "b", [CURE], ["Hello friends", text, "code LOVE51 now", "see you soon"]))
    assert links["no-cures"]["status"] == "cannot_check"


def test_a_brand_word_can_be_replaced(tmp_path):
    one = draft(tmp_path / "a", [CHEAP], ["our cheap rings"])
    assert result(one, draft(tmp_path / "b", [CHEAP], ["our lovely rings"]))[0]["cheap"]["status"] == "fixed"
    assert result(one, draft(tmp_path / "c", [CHEAP], ["our cheaper rings"]))[0]["cheap"]["status"] == "cannot_check"


def test_a_moved_line_is_still_found(tmp_path):
    one = draft(tmp_path / "a", [CURE], ["this cures pain", "Hello friends", "soft and light"])
    links, _ = result(one, draft(tmp_path / "b", [CURE], ["Hello friends", "soft and light", "see you soon", "this cures pain"]))
    assert links["no-cures"]["status"] == "still_open" and links["no-cures"]["place"]["start"] == 6.0


@pytest.mark.parametrize("state", ["failed", "partial", "wrong_language"])
def test_an_unread_draft_is_never_fixed(tmp_path, state):
    one = draft(tmp_path / "a", [CURE, CODE, CLAIM], START)
    links, _ = result(one, draft(tmp_path / "b", [CURE, CODE, CLAIM], ["Hello friends", "so soft", "code LOVE15 now"], coverage={"screen": state}))
    assert {v["status"] for v in links.values()} == {"cannot_check"} and len(links) == 3


def test_other_problem_words_stay_open_and_new_problems_are_named(tmp_path):
    two_words = CURE.model_copy(update={"words": ["cures", "heals"]})
    one = draft(tmp_path / "a", [two_words, CHEAP], START)
    links, _ = result(one, draft(tmp_path / "b", [two_words, CHEAP, CODE], ["Hello friends", "this heals pain", "code LOVE51 now", "a cheap ring"]))
    assert links["no-cures"]["status"] == "still_open" and "heals" in links["no-cures"]["reason"]
    assert links["cheap"]["status"] == "new" and links["code"]["status"] == "new"
    assert "came with the new draft" in links["cheap"]["reason"] and "check is new" in links["code"]["reason"]


def test_a_person_proves_what_the_tool_cannot(tmp_path):
    found = CheckResult(rule_id="claim", area="rules_safety", basis="ai", needs_person=True, result="not_met", evidence="check_this", proof_id="T2", quote="cures pain", reason="AI")
    one = draft(tmp_path / "a", [CLAIM], START, ai=[found])
    two = draft(tmp_path / "b", [CLAIM], ["Hello friends", "so soft and light", "bye"])
    assert result(one, two)[0]["claim"]["status"] == "cannot_check"
    assert result(one, two, {"claim": "problem"})[0]["claim"]["status"] == "cannot_check"
    done = result(one, two, {"claim": "problem"}, {"claim": "no_problem"})[0]["claim"]
    assert done["status"] == "fixed" and "Asha" in done["reason"]
    assert result(one, two, {"claim": "problem"}, {"claim": "problem"})[0]["claim"]["status"] == "still_open"
    assert result(one, two, {"claim": "no_problem"})[0] == {}             # never a problem, so nothing to follow


def test_an_answered_question_is_not_called_fixed(tmp_path):
    one = draft(tmp_path / "a", [CLAIM], START)
    two = draft(tmp_path / "b", [CLAIM], ["Hello friends"])
    assert result(one, two)[0]["claim"]["status"] == "cannot_check"
    assert result(one, two, None, {"claim": "no_problem"})[0] == {}


def test_a_problem_after_an_open_question_is_new(tmp_path):
    one = draft(tmp_path / "a", [SAY], ["Hello friends"], ["a lovely ring"])          # one speech reader: "please listen"
    assert result(one, draft(tmp_path / "b", [SAY], ["Hello friends"], ["a cheap ring"]))[0]["say"]["status"] == "new"


def test_a_right_code_that_nobody_confirmed_waits(tmp_path):
    rule = CODE.model_copy(update={"status": "unconfirmed", "needs_person": True})
    code = result(draft(tmp_path / "a", [rule], ["code LOVE51 now"]), draft(tmp_path / "b", [rule], ["code LOVE15 now"]))[0]["code"]
    assert code["status"] == "cannot_check" and "LOVE51" in code["reason"] and "LOVE15" in code["reason"]


def test_a_changed_or_missing_rule_is_not_fixed(tmp_path):
    one = draft(tmp_path / "a", [CURE, CHEAP], ["this cures pain", "cheap ring"])
    other = CURE.model_copy(update={"words": ["heals"], "version": 2})
    links, _ = result(one, draft(tmp_path / "b", [other], ["so soft and light"]))
    assert {v["status"] for v in links.values()} == {"cannot_check"} and len(links) == 2


def test_sound_and_picture_find_the_place(tmp_path):
    piece, other = voice(3, 1.5), voice(4, 6)
    whole = np.concatenate([other, piece * 0.5, voice(6, 2)])
    assert compare.same_sound(piece, whole) == pytest.approx(6.0, abs=0.01)
    assert compare.same_sound(voice(9, 1.5), whole) is None and compare.same_sound(np.zeros(16000, np.float32), whole) is None
    one = compare.Draft(draft(tmp_path / "a", [CODE], ["code LOVE51 now"]), [])
    for n, (text, same) in enumerate([("code LOVE51 now", True), ("code LOVE15 now", False), ("soft and light", False)]):
        two = compare.Draft(draft(tmp_path / f"b{n}", [CODE], ["Hello friends", text], quality=50), [])
        assert (compare.same_picture(one.items[0], one.folder, two.facts["frames"], two.folder) is not None) == same, text


def test_screen_lines_are_shown_once():
    line = {"id": "T1", "source": "screen", "start": 1.0, "text": "FORCES OF FASHION", "readings": 2}
    seen = compare.lines_to_show([line, {**line, "text": "EFORCES OF FASHION", "readings": 9}, {**line, "text": "A"}, {**line, "text": "code 15"}, {**line, "text": "code 51"}])
    assert [x["text"] for x in seen] == ["EFORCES OF FASHION", "code 15", "code 51"]


def test_an_old_answer_is_only_about_the_old_words(tmp_path):
    brands = Rule(id="brands", area="brief", check="other_brand", source="x")
    def named(quote, line):
        return CheckResult(rule_id="brands", area="brief", basis="ai", needs_person=True, evidence="check_this", proof_id=line, quote=quote, reason="AI")
    one = draft(tmp_path / "a", [brands], ["I wear Chanel", "bye"], ai=[named("Chanel", "T1")])
    two = draft(tmp_path / "b", [brands], ["I wear Cartier", "bye"], ai=[named("Cartier", "T1")])
    row = result(one, two, {"brands": "no_problem"})[0]["brands"]
    assert row["status"] == "new" and "Chanel" in row["reason"] and "Cartier" in row["reason"]


def test_the_brands_own_account_is_not_another_brand():
    from audit.judge import own_account
    own = ["Tanishq", "Moi Soi"]
    assert own_account("@tanishqjewellery", "@tanishqjewellery", own) and own_account("tanishqjewellery", "see @tanishqjewellery", own) and own_account("@moi_soi", "@moi_soi", own)
    assert not own_account("@malabargold", "@malabargold", own) and not own_account("Chanel", "in Chanel", own) and not own_account("@notanishq", "@notanishq", own)
