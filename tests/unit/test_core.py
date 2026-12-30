# tests/unit/test_core.py (all data is invented)
import sqlite3
import time
from datetime import date
from pathlib import Path
import pytest
from pydantic import ValidationError
from audit import child, ollama_client, run
from audit.cache import cache_key, reusable
from audit.context import pick_rules
from audit.decide import decide
from audit.models import CheckResult, Coverage, Form, Item, Rule, StageResult
from audit.rules import check_rule, find_word, label_needed, seconds_seen, verify_quote
from audit.stage import load, save
from audit.timeline import build
from audit.verify import merge, verify

ALL_READ = [Coverage(source=s, status="done") for s in ("speech", "screen", "caption")]


def rule(check="banned_word", **more):
    base = {"id": "r1", "area": "rules_safety", "check": check, "source": "invented",
            "status": "confirmed"}
    if check in ("banned_word", "required_word", "paid_label"):
        base["words"] = ["cures"]
    if check == "claim":
        base["claim"] = "The product cures pain."
    return Rule(**{**base, **more})


def screen(text, start=1.0, end=2.0, readings=2, id="T1"):
    return Item(id=id, source="screen", start=start, end=end, text=text, readings=readings)


def voice(text, readings=1, id="S1"):
    return Item(id=id, source="speech", start=1, end=2, text=text, readings=readings)


def make(result="met", evidence="clear", **more):
    return CheckResult(rule_id="r", area="brief", result=result, evidence=evidence, **more)


@pytest.mark.parametrize("word,text,found", [
    ("ad", "This is an Ad", True), ("ad", "made in India", False),
    ("cure", "a secure box", False), ("cures", "Halo cures it", True),
    ("LOVE15", "use LOVE51", False), ("#ad", "new #AD today", True), ("", "text", False),
    ("\u0958\u0932\u092e", "\u092f\u0939 \u0915\u093c\u0932\u092e", True),   # one Hindi word, two storage forms
])
def test_whole_words(word, text, found):
    assert (find_word(word, text) is not None) is found


@pytest.mark.parametrize("results,expected", [
    ([], "Needs a person"),
    ([make()], "Ready for your sign-off"),
    ([make(), make("not_met")], "Changes needed"),
    ([make("not_met"), make("not_met", fixable=False)], "Do not publish"),
    ([make(), make("unclear", "could_not_tell")], "Needs a person"),
    ([make("met", "check_this")], "Needs a person"),
    ([make("not_met", needs_person=True)], "Needs a person"),
    ([make("not_met", review="no_problem")], "Ready for your sign-off"),
    ([make("unclear", "check_this", review="problem")], "Changes needed"),
    ([CheckResult(rule_id="r", area="brief")], "Needs a person"),
])
def test_decision(results, expected):
    assert decide(results)["decision"] == expected


def test_invented_quote_is_rejected():
    item = voice("Halo is quiet")
    assert verify_quote(item, "is quiet")
    assert not verify_quote(item, "Halo is quiet and cures")
    assert not verify_quote(item, "") and not verify_quote(None, "Halo")
    bad = make("not_met", "check_this", basis="ai", proof_id="S9", quote="cures")
    assert verify(bad, {"S1": item}).result == "unclear"


def test_typing_mistake_in_a_rule_is_an_error():
    with pytest.raises(ValidationError):
        rule(neds_person=True)


@pytest.mark.parametrize("check", ["paid_label", "claim", "product", "visual", "music"])
def test_some_rules_always_need_a_person(check):
    assert rule(check, needs_person=False).needs_person
    assert rule(status="unconfirmed").needs_person


def test_not_found_counts_only_after_a_full_search():
    clean_text = [screen("quiet ring")]
    assert check_rule(rule(), clean_text, ALL_READ, 30).evidence == "clear"
    for status in ("failed", "partial", "wrong_language"):
        cover = [Coverage(source="speech", status=status)] + ALL_READ[1:]
        assert check_rule(rule(), clean_text, cover, 30).result == "unclear"
    assert check_rule(rule(), clean_text, [], 30).result == "unclear"


def test_one_speech_reader_is_not_enough():
    answer = check_rule(rule(), [voice("a quiet ring")], ALL_READ, 30)
    assert (answer.evidence, answer.wait_for) == ("check_this", "listen")
    assert check_rule(rule(), [voice("it cures")], ALL_READ, 30).evidence == "check_this"
    both = [voice("it cures"), screen("it cures")]
    assert check_rule(rule(), both, ALL_READ, 30).evidence == "clear"


def test_wrong_code_and_claim_ban():
    code = rule("exact_code", expected="LOVE15")
    assert check_rule(code, [screen("Use LOVE51 now")], ALL_READ, 30).result == "not_met"
    assert check_rule(code, [screen("Use love15 now")], ALL_READ, 30).result == "met"
    assert check_rule(code, [screen("Use LOVE51", readings=1)], ALL_READ, 30).evidence == "check_this"
    assert check_rule(rule(ban_type="claim"), [screen("never cures")], ALL_READ, 30).needs_person


@pytest.mark.parametrize("video,need", [(10, 3), (15, 3), (30, 10), (120, 40), (121, None)])
def test_label_time(video, need):
    assert label_needed(video) == need


def test_label_overlap_is_counted_once():
    assert seconds_seen([screen("Ad", 0, 2), screen("Ad", 1, 3), screen("Ad", 5, 6)]) == 4


def test_failed_reader_and_draft_caption():
    ok = StageResult(status="done", items=[voice("hello", id="")],
                     coverage=[Coverage(source="speech", status="done")])
    line = build({"speech": ok, "screen_text": StageResult(status="failed", error="crash")},
                 {"state": "draft", "caption": None})
    state = {c.source: c.status for c in line.coverage}
    assert state == {"speech": "done", "screen": "failed", "visual": "failed",
                     "sound": "failed", "caption": "not_given"}
    assert line.items[0].id == "S1"


def test_rule_scope():
    form = Form(state="draft", speech_languages=["en"], text_languages=["en"],
                product="Halo", country="IN")
    rules = [rule(id="atria", product="Atria"), rule(id="halo", product="Halo"),
             rule(id="unsure", product="unknown"), rule(id="platform", platform="instagram"),
             rule(id="old", valid_until="2026-01-01"), rule(id="other", brand="b2")]
    used, left_out = pick_rules(rules, "b1", form, date(2026, 12, 23))
    assert {r.id: r.needs_person for r in used} == {"halo": False, "unsure": True, "platform": True}
    assert left_out == ["atria", "old", "other"]


def test_merge_keeps_every_rule_and_limits_ai():
    rules = [rule(id="a"), rule("claim", id="b"), rule(id="c")]
    first = [CheckResult(rule_id=x, area="brief", result="met", evidence="clear") for x in "ab"]
    second = [CheckResult(rule_id="a", area="brief", result="not_met", evidence="clear")]
    ai = [make("met").model_copy(update={"rule_id": x}) for x in "ab"]
    final = {r.rule_id: r for r in merge(rules, first + second, ai)}
    assert final["a"].result == "not_met" and final["a"].basis == "code"
    assert final["b"].needs_person and final["b"].evidence == "check_this"
    assert final["c"].result == "unclear"


def test_saved_result_is_not_reused_when_broken():
    parts = dict.fromkeys(["video_hash", "brand", "brief", "form", "rules", "facts",
                           "proof_hashes", "models", "settings"], "x")
    assert cache_key(**parts) != cache_key(**{**parts, "proof_hashes": "y"})
    assert reusable("done", ["done", "skipped"], False)
    assert not reusable("done", ["done", "failed"], False)
    assert not reusable("done", ["done"], True) and not reusable("done", [], False)


def fake_stage(monkeypatch, folder, name, code):
    (folder / "audit").mkdir(exist_ok=True)
    (folder / "audit" / f"{name}.py").write_text(code, encoding="utf-8")
    monkeypatch.setattr(child, "ROOT", folder)


def test_time_limit_also_stops_grandchildren(monkeypatch, tmp_path):
    fake_stage(monkeypatch, tmp_path, "slow", (
        "import subprocess, sys\n"
        "subprocess.run([sys.executable, '-c', 'import time, pathlib; time.sleep(3); "
        "pathlib.Path(\"escaped\").touch()'])\n"))
    began = time.time()
    answer = child.run_stage("slow", tmp_path / "run", 1.5)
    assert answer.status == "failed" and "longer" in answer.error
    assert time.time() - began < 2.8
    time.sleep(3)
    assert not (tmp_path / "escaped").exists()


def test_stage_can_print_telugu_and_missing_file_fails(monkeypatch, tmp_path):
    fake_stage(monkeypatch, tmp_path, "words", "print('\u0c07\u0c26\u0c3f')\n")
    answer = child.run_stage("words", tmp_path / "run", 20)
    assert "wrote no result" in answer.error and "\u0c07\u0c26\u0c3f" in answer.error


def test_a_person_can_stop_a_step_at_once(monkeypatch, tmp_path):
    fake_stage(monkeypatch, tmp_path, "slow", "import time\ntime.sleep(30)\n")
    monkeypatch.setattr(child, "halted", lambda folder: True)
    began = time.time()
    with pytest.raises(child.Halted):
        child.run_stage("slow", tmp_path / "run", 25)
    assert time.time() - began < 10 and not (tmp_path / "run" / "slow.json").exists()


def test_whole_flow_with_invented_readings(monkeypatch, tmp_path):
    """Real child processes for the code stages; saved answers replace the models."""
    form = {"state": "draft", "caption": None, "speech_languages": ["en"], "text_languages": ["en"]}
    rules = [rule(id="no-cure"), rule("exact_code", id="code", area="brief", expected="LOVE15"),
             rule("required_word", id="box", area="brief", words=["plain box"]),
             rule("paid_label", id="label", words=["Ad"]), rule("music", id="music", area="sound_picture")]
    saved = {
        "context": StageResult(status="done", data={
            "form": form, "rules": [r.model_dump(mode="json") for r in rules]}),
        "prepare": StageResult(status="done", data={"seconds": 30}),
        "speech": StageResult(status="done", items=[voice("Halo cures it in a plain box", id="")],
                              coverage=[Coverage(source="speech", status="done")]),
        "screen_text": StageResult(status="done", coverage=[Coverage(source="screen", status="done")],
                                   items=[screen("Halo cures it", 1, 2, id=""), screen("LOVE51", 20, 22, 1, id=""),
                                          screen("Ad", 26, 29, id=""), screen("plain box", 21, 22, id="")]),
        "close_look": StageResult(status="done", items=[
            Item(id="T2b", source="screen", start=20, end=22, text="LOVE51", readings=5, replaces="T2")]),
    }
    real = child.run_stage

    def stage(name, run_dir, limit, pass_no=1):
        if name in ("timeline", "rules", "verify", "decide"):
            return real(name, run_dir, limit, pass_no)
        answer = saved.get(name, StageResult(status={"scene": "failed", "ask_gemini": "skipped", "watch": "skipped"}.get(name, "done")))
        save(run_dir, name, answer, pass_no)
        return answer
    (tmp_path / "input.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(run, "run_stage", stage)
    freed = []
    monkeypatch.setattr(run, "unload", lambda: freed.append(1))
    assert run.run_all(tmp_path, {"other": 30}, lambda *a: None) == "done"
    answer = load(tmp_path, "decide").data
    assert answer["decision"] == "Changes needed"
    assert (answer["must_fix"], answer["waiting"], answer["checks_done"], answer["checks_total"]) == (2, 2, 3, 5)
    assert answer["waiting_groups"] == {"legal": ["label"], "proof": ["music"]}
    assert set(answer["creator_may_see"]) == {"no-cure", "code"}
    assert len(freed) == 4                    # scene, tips (parts, judge and tips share one model), close look, judge again


def test_database_locks():
    db = sqlite3.connect(":memory:")
    db.executescript((Path(__file__).parents[2] / "api" / "schema.sql").read_text(encoding="utf-8"))
    db.executescript("""
      INSERT INTO brands VALUES ('b','B','IN','t');
      INSERT INTO facts (brand_id,fact_key,version,state,trust,source,created_at)
        VALUES ('b','k',1,'provided','client','s','t');
      INSERT INTO rules VALUES ('r',1,'b','{}','t');
      INSERT INTO briefs VALUES ('f',1,'b','{}',NULL,'t');
      INSERT INTO videos (id,file_path,sha256,created_at) VALUES ('v','p','h','t');
      INSERT INTO audits (id,brand_id,video_id,brief_id,brief_version,form_json,versions_json,
        cache_key,status,created_at) VALUES ('a','b','v','f',1,'{}','{}','k','done','t');
      INSERT INTO results VALUES ('x','a','rule','r',1,'{}');
      INSERT INTO reviews VALUES (1,'x','problem','why','me','t');
      INSERT INTO decisions VALUES (1,'a','d','{}',NULL,'t');
      INSERT INTO rules VALUES ('r',2,'b','{}','t');""")
    for table in ("facts", "rules", "briefs", "reviews", "decisions"):
        for command in (f"UPDATE {table} SET created_at='z'", f"DELETE FROM {table}",
                        f"INSERT OR REPLACE INTO {table} SELECT * FROM {table}"):
            with pytest.raises(sqlite3.IntegrityError, match="add-only"):
                db.execute(command)
    with pytest.raises(sqlite3.IntegrityError):    # "fixed" needs the old problem
        db.execute("INSERT INTO draft_links VALUES (1,'a',NULL,'x','fixed','{}','t')")
    with pytest.raises(sqlite3.IntegrityError):    # a review needs a reason
        db.execute("INSERT INTO reviews VALUES (2,'x','problem',' ','me','t')")


def test_ollama_is_off(monkeypatch):
    def off():
        raise ConnectionError("Ollama is not running")
    monkeypatch.setattr(ollama_client, "client", off)
    assert ollama_client.ask("m", "s", {}, {"required": []}) is None
    ollama_client.unload()                    # must not crash
