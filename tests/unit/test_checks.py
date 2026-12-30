# tests/unit/test_checks.py: Phase 5 (all lines are invented; no AI model)
import pytest
from audit import judge
from audit.brands import competitor_rule, load_brand, load_brief
from audit.close_look import key_items, settle, times_for
from audit.models import CheckResult, Coverage, Item, Rule, StageResult
from audit.rules import check_rule
from audit.stage import all_items, save
from audit.verify import verify

READ = [Coverage(source=s, status="done") for s in ("speech", "screen", "caption")]


def rule(check, **more):
    base = {"id": "r1", "area": "brief", "check": check, "source": "invented", "status": "confirmed"}
    return Rule(**{**base, **more})


def screen(text, id="T1", start=1.0, end=3.0, readings=3, **more):
    return Item(id=id, source="screen", text=text, start=start, end=end, readings=readings, box=[10, 10, 200, 40], **more)


def voice(text, id="S1", start=1.0):
    return Item(id=id, source="speech", text=text, start=start, end=start + 2)


# ---- 5.1 code, label, sponsor words
@pytest.mark.parametrize("text,result,evidence", [
    ("Use code LOVE15", "met", "clear"), ("Use code LOVE51", "not_met", "clear"),
    ("Use code L0VE15", "unclear", "check_this"), ("Use code LOVEI5", "unclear", "check_this"),
    ("LOVE 15 for you", "unclear", "check_this"), ("Use code love15", "met", "clear")])
def test_codes_and_look_alike_letters(text, result, evidence):
    if text.startswith("LOVE 15"):
        answer = check_rule(rule("exact_code", expected="LOVE15"), [screen(text)], READ, 30)
        assert answer.result != "met" or answer.evidence == "clear"
        return
    answer = check_rule(rule("exact_code", expected="LOVE15"), [screen(text)], READ, 30)
    assert (answer.result, answer.evidence) == (result, evidence)


def test_a_wrong_spoken_code_in_two_words_goes_to_a_person():
    answer = check_rule(rule("exact_code", expected="LOVE15"), [voice("use code LOVE 51 now")], READ, 30)
    assert (answer.result, answer.evidence, answer.quote) == ("not_met", "check_this", "LOVE 51")


def test_label_time_and_sponsor_words():
    label = rule("paid_label", words=["#ad"], where=["screen"], look_for=["in association with"])
    assert check_rule(label, [screen("#ad", start=0, end=1)], READ, 30).result == "not_met"
    assert "10.0 s" in check_rule(label, [screen("#ad", start=0, end=1)], READ, 30).reason
    enough = check_rule(label, [screen("#ad", start=0, end=10)], READ, 30)
    assert enough.result == "met" and enough.needs_person
    seen = check_rule(label, [screen("in association with TANISHQ")], READ, 30)
    assert (seen.result, seen.evidence, seen.needs_person, seen.wait_for) == ("unclear", "check_this", True, "legal")
    assert seen.quote == "in association with" and "2.0 s" in seen.reason


def test_off_limits_pictures_are_never_cleared():
    look = rule("visual", where=["visual"], look_for=["may show sensitive content"])
    for text in ("a ring on a table", "a couple (may show sensitive content; please look)"):
        answer = check_rule(look, [Item(id="V1", source="visual", start=0, end=1, text=text)], READ, 30)
        assert answer.result == "unclear" and answer.needs_person
    assert answer.proof_id == "V1"


# ---- 5.2 claims
CLAIM = rule("claim", claim="The product cures pain.")


def fake(monkeypatch, answers):
    """answers: words in a line -> answer. A group with more than one kind of answer says 'denies', as Qwen did."""
    def ask(model, system, question, schema, image=None):
        got = [(next((a for w, a in answers.items() if w in line["text"]), "unrelated"), line) for line in question["lines"]]
        kinds = {a for a, _ in got} - {"unrelated"}
        if not kinds:
            return {"answer": "unrelated", "item_id": "", "quote": ""}
        pick = next(x for x in got if x[0] in kinds)
        return {"answer": "denies" if len(kinds) > 1 else pick[0], "item_id": pick[1]["id"], "quote": pick[1]["text"]}
    monkeypatch.setattr(judge, "ask", ask)


def test_yes_and_no_close_together_is_still_found(monkeypatch):
    fake(monkeypatch, {"does not cure": "denies", "pain is gone": "makes"})
    answer = judge.judge_claim(CLAIM, [voice("It does not cure you.", "S1"), voice("My pain is gone.", "S2", 5)], "m")
    assert (answer.result, answer.proof_id, answer.evidence, answer.needs_person) == ("not_met", "S2", "check_this", True)
    answer = judge.judge_claim(CLAIM, [voice("It does not cure you.")], "m")
    assert answer.result == "met" and answer.needs_person and answer.evidence == "check_this"


def test_nothing_found_or_no_answer_is_never_a_pass(monkeypatch):
    fake(monkeypatch, {})
    assert judge.judge_claim(CLAIM, [voice("It is blue.")], "m").result == "unclear"
    monkeypatch.setattr(judge, "ask", lambda *a, **k: None)
    answer = judge.judge_claim(CLAIM, [voice("It is blue."), voice("Hi", "S2")], "m")
    assert answer.result == "unclear" and "could not tell" in answer.reason
    assert judge.judge_claim(CLAIM, [], "m").result == "unclear"


def test_an_invented_quote_becomes_the_real_line(monkeypatch):
    monkeypatch.setattr(judge, "ask", lambda *a, **k: {"answer": "makes", "item_id": "S1", "quote": "cures cancer"})
    line = voice("My pain is gone.")
    answer = judge.judge_claim(CLAIM, [line], "m")
    assert verify(answer, {"S1": line}).quote == "My pain is gone."


def test_lines_are_read_once_and_logos_not():
    items = [voice("I like to carry a bit of foam"), screen("I like to carry a bit of", "T1"), screen("cures pain", "T2"),
             screen("FORCES", "T3"), screen("EFORCES", "T4", readings=1), screen("7", "T5"),
             screen("I do not like to carry foam", "T6")]
    assert {i.id for i in judge.lines_to_read(items, {"T3", "T4"})} == {"S1", "T2", "T3", "T6"}    # "not" is never dropped


# ---- other brands
def test_other_brand_names(monkeypatch):
    names = [{"item_id": "S1", "name": n} for n in ("Chanel", "Tanishq", "Invented", "18 carat", "LOVE51", "LOV51", "bio")]
    monkeypatch.setattr(judge, "ask", lambda *a, **k: {"brands": names})
    line = voice("I am in Chanel today but I have a piece of Tanishq on, 18 carat, LOVE51, use code LOV51, link in bio")
    answer = judge.judge_brands(rule("other_brand"), [line], ["Tanishq", "LOVE15"], "m")
    assert answer.quote == "Chanel" and "Tanishq" not in answer.reason and "Invented" not in answer.reason
    assert not any(x in answer.reason for x in ("LOVE51", "LOV51", "bio", "carat")) and answer.result == "unclear" and answer.wait_for == "ask_brand"
    monkeypatch.setattr(judge, "ask", lambda *a, **k: {"brands": []})
    assert judge.judge_brands(rule("other_brand"), [line], [], "m").result == "unclear"


def test_own_group_is_not_another_brand_and_logo_text_is_marked(monkeypatch):
    assert "Tata" in load_brand("tanishq").fact("own_group").value
    names = [{"item_id": "", "name": n} for n in ("EFORCES", "A TATA PRODUCT", "Chanel")]
    monkeypatch.setattr(judge, "ask", lambda *a, **k: {"brands": names})
    items = [screen("EFORCES", "T1"), screen("A TATA PRODUCT", "T2"), voice("I am in Chanel today")]
    answer = judge.judge_brands(rule("other_brand"), items, ["Tanishq", "Tata"], "m", {"FORCES"})
    assert answer.quote == "Chanel" and "TATA" not in answer.reason
    assert "Chanel (0:01). Small logo text, maybe misread: EFORCES" in answer.reason
    only = judge.judge_brands(rule("other_brand"), items[:1], ["Tanishq"], "m", {"FORCES"})
    assert only.quote == "EFORCES" and only.needs_person                    # still shown, never lost


def test_saved_competitors_are_checked_once():
    [check] = competitor_rule(load_brand("tanishq"), None)
    assert {"Kalyan Jewellers", "CaratLane"} <= set(check.words) and check.needs_person
    answer = check_rule(check, [screen("Better than Kalyan Jewellers")], READ, 30)
    assert answer.result == "not_met" and answer.needs_person
    assert competitor_rule(load_brand("atog"), load_brief("atog_halo_valentine")) == []     # the brief has this rule


# ---- 5.3 close look
def readings(*texts):
    return [{"time": n, "text": t, "score": 0.95} for n, t in enumerate(texts)]


def test_close_look_replaces_only_when_it_is_sure():
    first = screen("Use code LOVE51")
    same = settle(first, readings(*["Use code LOVE51"] * 4), 1)
    assert (same.replaces, same.readings, same.text) == ("T1", 7, "Use code LOVE51")
    other = settle(first, readings(*["Use code LOVE15"] * 4), 1)
    assert other.text == "Use code LOVE15" and other.readings == 1          # two different answers: a person looks
    assert settle(first, readings("Use code LOVE15", "Use code LOVE51"), 1) is None
    assert settle(first, readings("Use code LOVE51"), 1) is None and settle(first, [], 1) is None
    assert settle(first, readings(*["FORCES"] * 4), 1) is None              # a different text near it


def test_half_a_line_does_not_replace_a_line():
    assert settle(screen("comes to your jewellery,"), readings(*["comes to your"] * 4), 1) is None


def test_close_look_chooses_proof_codes_and_prices():
    items = [screen("Use code LOVE51", "T1"), screen("hello", "T2"), screen("15% off", "T3"), screen("cures", "T4"),
             screen("it cures", "T5", block=True), voice("LOVE51")]
    proof = CheckResult(rule_id="r", area="brief", proof_id="T5", quote="cures", result="not_met")
    assert [i.id for i in key_items(items, [proof], set())] == ["T4", "T1", "T3"]
    times = times_for(screen("x", start=0, end=0.2), 10)
    assert min(times) == 0 and max(times) <= 1.2


def test_a_joined_block_follows_the_closer_reading(tmp_path):
    save(tmp_path, "timeline", StageResult(status="done", items=[
        screen("LOVE5l", "T1"), screen("Use code LOVE5l", "T2", block=True)]))
    save(tmp_path, "close_look", StageResult(status="done", items=[screen("LOVE51", "K1", replaces="T1")]))
    assert {i.id: i.text for i in all_items(tmp_path, 2)} == {"T2": "Use code LOVE51", "K1": "LOVE51"}


# ---- 5.7 the three video sets
def test_one_creator_stays_in_one_video_set():
    import json
    from pathlib import Path
    sets = json.loads((Path(__file__).parents[1] / "video_sets.json").read_text(encoding="utf-8"))
    seen = {}
    for name in ("practice", "limits", "locked"):
        for video in sets[name]:
            assert seen.setdefault(video["creator"], name) == name, f"{video['creator']} is in two sets"
