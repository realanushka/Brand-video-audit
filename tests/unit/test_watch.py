# tests/unit/test_watch.py (Gemini as the main viewer, Qwen as the backup; every answer is invented; nothing is sent anywhere)
import json
import pytest
from api.questions import question
from audit import ask_gemini, child, gemini, judge, parts, run, scene, story, tips, watch
from audit.models import Area, CheckResult, Coverage, Form, Item, Rule, StageResult
from audit.sort_out import sort_out
from audit.stage import load, proof_items, save
from audit.verify import verify

ITEMS = [Item(id="S1", source="speech", start=1, end=4, text="I like to carry a bit of foam with me"),
         Item(id="S2", source="speech", start=5, end=8, text="I am in Chanel today and I wear Tanishq"),
         Item(id="T1", source="screen", start=0, end=9, text="FORCES OF FASHION", readings=9),
         Item(id="A1", source="sound", start=0, end=10, text="Music")]
OWN = ["Tanishq", "Tata"]
BRAND = Rule(id="other", area="brief", check="other_brand", source="x")
CLAIM = Rule(id="pure", area="product", check="claim", claim="The gold is pure.", source="x")
MUSIC = Rule(id="music", area="rules_safety", check="music", source="x")


def said(**more):
    return {"message": "Indian fashion on a world stage", "sections": [{"second": 0, "purpose": "hook", "what": "a dark hall"}, {"second": 4, "purpose": "story", "what": "talks"}, {"second": 6, "purpose": "proof", "what": "shows it"}],
            "shots": [{"second": 0, "what": "a dark hall", "sensitive": "no"}, {"second": 5, "what": "a woman wears a ring", "sensitive": "yes"}], "opening": "no",
            "brands": [{"name": n, "shown": s, "spoken": not s, "second": t, "proof": p} for n, s, t, p in
                       (("Tanishq", True, 0, "logo"), ("Tata", True, 0, "logo"), ("Chanel", False, 6, "in Chanel today"), ("Vogue", True, 0, "sideways logo"))],
            "products": [{"second": 7, "what": "touches the earring"}], "speech": [{"second": 1, "text": "I like to carry a bit of home with me."}, {"second": 5, "text": "I am in Chanel today and I wear Tanishq."}],
            "hard_to_read": [{"second": 3, "text": "comes from our country"}], "music": "yes", "claims": {"c1": {"answer": "no", "second": 0, "proof": ""}}, **more}


def judged(look=lambda some: {}, items=ITEMS, known=(), **more):
    return watch.judge(said(**more), items, list(known), OWN, {"c1": ("pure", "The gold is pure")}, 10.0, [{"time": 0.0, "file": "frames/0.jpg"}], look)


def nothing(rule):
    return CheckResult(rule_id=rule.id, area=rule.area, basis="ai", needs_person=True, searched=True, reason="AI read 4 lines and did not notice this.")


def final(rule, before, watched):
    """The same way as verify.py: add, prove, sort."""
    proofs = {i.id: i for i in ITEMS + watched.items}
    done = [verify(r, proofs) for r in watch.add_answers([rule], [before], watched)]
    return sort_out([rule], done, [Coverage(source=s, status="done") for s in ("speech", "screen", "caption")], Form(state="draft", speech_languages=["en"], text_languages=["en"]))[0]


def test_our_own_brands_are_left_out_and_each_other_brand_gets_a_state():
    asked = []
    out = judged(lambda some: asked.extend(b["name"] for b in some) or {"Vogue": 1.0})
    assert {b["name"]: b["state"] for b in out.data["brands"]} == {"Chanel": "agree", "Vogue": "confirmed"} and asked == ["Vogue"]
    assert {b["name"]: b["state"] for b in judged().data["brands"]}["Vogue"] == "open"


def test_a_part_of_a_name_is_not_the_name():
    assert not watch.read_name("Vogue Forces of Fashion", ["FORCES OF FASHION"]) and watch.read_name("Vogue Forces of Fashion", ["VOGUE", "FORCES", "OF FASHION"])
    assert not watch.read_name("Dior", ["DIORAMA"])


def test_a_broken_second_look_leaves_the_brand_open():
    def broken(some):
        raise RuntimeError("no model")
    assert {b["name"]: b["state"] for b in judged(broken).data["brands"]}["Vogue"] == "open"


def test_a_brand_that_only_gemini_saw_is_asked_and_never_decided():
    r = final(BRAND, nothing(BRAND), judged(brands=[{"name": "Vogue", "shown": True, "spoken": False, "second": 0, "proof": "logo"}]))
    assert (r.quote, r.result, r.quiet, r.needs_person) == ("Vogue", "unclear", "", True) and "only Gemini noticed it" in r.reason


def test_all_brands_are_in_one_question():
    before = nothing(BRAND).model_copy(update={"proof_id": "S2", "quote": "Chanel", "names": ["Chanel"], "result": "unclear", "evidence": "check_this", "searched": False,
                                               "reason": "AI noticed: Chanel (0:05). Small logo text, maybe misread: EFORCES (0:00). Ask the brand if this is allowed."})
    r = final(BRAND, before, judged(lambda some: {"Vogue": 0.0}))
    assert r.names == ["Chanel", "Vogue"] and r.proof_id == "S2" and r.reason.count("Chanel") == 1 and "Vogue (0:00, seen by Gemini" in r.reason
    asked = question(BRAND.model_dump(), {**r.model_dump(), "proof_source": "Speech"}, "Tanishq", {})
    assert "“Chanel” and “Vogue”" in asked["ask"] and "Vogue" in asked["noticed"] and "EFORCES" not in asked["noticed"]


def test_our_own_name_is_never_lost_when_gemini_adds_one():
    before = nothing(BRAND).model_copy(update={"proof_id": "S2", "quote": "Chanel", "result": "unclear", "evidence": "check_this", "reason": "AI noticed: Chanel (0:05). Ask the brand if this is allowed."})
    r = final(BRAND, before, judged())                               # no list of names, as in an older result
    assert r.names == ["Chanel", "Vogue"] and r.quote == "Chanel" and "Chanel (0:05); Vogue" in r.reason


def test_two_names_for_one_brand_use_the_shortest():
    out = judged(lambda some: {b["name"]: 0.0 for b in some}, brands=[{"name": "Vogue / Vogue Forces of Fashion", "shown": True, "spoken": False, "second": 0, "proof": "logo"}])
    assert [(b["name"], b["state"]) for b in out.data["brands"]] == [("Vogue", "confirmed")]


def test_a_misread_logo_gives_way_to_the_name_that_gemini_saw():
    before = nothing(BRAND).model_copy(update={"proof_id": "T1", "quote": "FORCES", "result": "unclear", "evidence": "check_this", "reason": "AI noticed: Small logo text, maybe misread: FORCES (0:00). Ask the brand if this is allowed."})
    r = final(BRAND, before, judged(brands=[{"name": "Vogue", "shown": True, "spoken": False, "second": 0, "proof": "logo"}]))
    assert r.quote == "Vogue" and r.names == ["Vogue"] and "misread: FORCES" in r.reason


def test_claims_gemini_can_add_a_problem_but_never_clear_one():
    yes = judged(claims={"c1": {"answer": "yes", "second": 6, "proof": "pure gold"}})
    r = final(CLAIM, nothing(CLAIM), yes)
    assert (r.result, r.evidence, r.quote, r.start, r.quiet) == ("not_met", "check_this", "pure gold", 6, "")
    found = nothing(CLAIM).model_copy(update={"result": "not_met", "evidence": "check_this", "proof_id": "S2", "quote": "Tanishq", "searched": False})
    r = final(CLAIM, found, judged())
    assert (r.result, r.quote) == ("not_met", "Tanishq")
    r = final(CLAIM, nothing(CLAIM), judged())
    assert r.quiet == "nothing_found" and "also watched the video and did not notice it" in r.reason and r.evidence != "clear"


def test_music_that_only_gemini_heard_is_asked():
    r = final(MUSIC, nothing(MUSIC), judged(items=ITEMS[:3]))
    assert r.quiet == "" and "Gemini heard music" in r.reason
    assert final(MUSIC, nothing(MUSIC), judged(items=ITEMS[:3], music="no")).quiet == "nothing_found"


def test_misheard_words_are_shown_with_and_without_subtitles():
    d = judged().data["differences"]
    assert [(x["heard"], x["shown"], x["gemini"], x["speech_id"]) for x in d] == [("foam", "", "home", "S1")]
    known = [{"start": 1, "speech_id": "S1", "heard": "foam", "shown": "home"}]
    assert [(x["shown"], x["gemini"]) for x in judged(known=known).data["differences"]] == [("home", "home")]
    items = [Item(id="S1", source="speech", start=1, end=2, text="you make headlines go to some extent"), Item(id="S2", source="speech", start=3, end=4, text="everywhere I go I talk")]
    speech = [{"second": 1, "text": "You make headlines though to some extent. Everywhere I go I talk."}]
    known = [{"start": 1, "speech_id": "S1", "heard": "go", "shown": "though"}]
    assert [x["gemini"] for x in judged(items=items, known=known, speech=speech).data["differences"]] == ["though"]


def test_hard_text_becomes_an_idea_and_not_a_message():
    areas = [Area(key="text", title="Text", state="good"), Area(key="pace", title="Pace", state="good")]
    out = watch.hard_text(areas, judged())
    assert [a.state for a in out] == ["better", "good"] and out[0].points[0].by_ai and "comes from our country" in out[0].points[0].text
    assert watch.hard_text(areas, StageResult(status="skipped")) == areas


def test_wrong_entries_and_times_are_not_trusted():
    out = judged(brands=[{"name": "Dior", "shown": True, "second": 999, "proof": "x"}, "text", {"name": 5}, {"name": "123"}], products=[{"second": 1}], hard_to_read=[{"second": -1, "text": "x"}],
                 claims={"c1": {"answer": "yes", "second": 2, "proof": ""}})
    assert [(b["name"], b["start"], b["state"]) for b in out.data["brands"]] == [("Dior", None, "open")]
    assert out.data["products"] == out.data["hard_to_read"] == [] and out.data["claims"]["pure"]["answer"] == "unclear"
    with pytest.raises(gemini.NoAnswer):
        judged(brands="Dior")


# ---- the whole step; "send" is replaced
WORDS = {}


def folder(tmp_path, monkeypatch, outside=True, answer=None, areas=None):
    (tmp_path / "video.mp4").write_bytes(b"film")
    (tmp_path / "input.json").write_text(json.dumps({"video": "video.mp4"}), encoding="utf-8")
    form = Form(state="draft", speech_languages=["en"], text_languages=["en"], outside_ok=outside).model_dump(mode="json")
    save(tmp_path, "context", StageResult(status="done", data={"form": form, "brand": "Tanishq", "hints": [], "own_group": ["Tata"], "audience": None, "rules": [BRAND.model_dump(mode="json"), CLAIM.model_dump(mode="json")]}))
    save(tmp_path, "timeline", StageResult(status="done", items=ITEMS))
    save(tmp_path, "prepare", StageResult(status="done", data={"seconds": 10.0, "frames": []}))
    WORDS.clear()
    WORDS.update(brands=[], c1={"answer": "unrelated", "item_id": "", "quote": ""})
    calls = []

    def send(method, url, body=None, headers=None, wait=60):
        calls.append((method, url, body))
        if url.endswith("/upload/v1beta/files"):
            return {}, {"x-goog-upload-url": gemini.HOST + "/place"}
        if url.endswith("/place"):
            return {"file": {"name": "files/1", "uri": "u", "state": "ACTIVE"}}, {}
        if url.endswith("/interactions"):
            if len(body["input"]) == 1:       # only words, no video
                if WORDS.get("fail"):
                    raise gemini.NoAnswer("limit")
                text = {"brands": WORDS["brands"]} if "brands" in body["response_format"]["schema"]["properties"] else {"c1": WORDS["c1"]}
                return {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps(text)}]}]}, {}
            text = answer if "brands" in body["response_format"]["schema"]["properties"] else areas
            if text is None:
                raise gemini.NoAnswer("limit")
            return {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps(text)}]}]}, {}
        return {}, {}
    monkeypatch.setattr(gemini, "send", send)
    monkeypatch.setattr(gemini, "key", lambda: "secret-key")
    monkeypatch.setattr(watch, "second_look", lambda film, some, seconds: {"Vogue": 0.0})
    monkeypatch.setitem(story.S, "provider", "gemini")
    return calls


@pytest.mark.parametrize("outside", [None, False])
def test_nothing_is_sent_without_permission(tmp_path, monkeypatch, outside):
    calls = folder(tmp_path, monkeypatch, outside, said())
    assert ask_gemini.work(tmp_path, 1).status == "skipped" and not calls
    save(tmp_path, "ask_gemini", StageResult(status="skipped"))
    assert watch.work(tmp_path, 1).status == "skipped"


def deleted_after_the_video(calls) -> bool:
    """After the last question with the video comes the DELETE. Later questions hold only words."""
    kinds = ["video" if body and "video" in json.dumps(body.get("input", "")) and '"uri"' in json.dumps(body) else method for method, url, body in calls if isinstance(body, (dict, type(None)))]
    return "DELETE" in kinds and "video" not in kinds[kinds.index("DELETE"):]


def test_the_video_is_sent_once_and_deleted(tmp_path, monkeypatch):
    one = {"answer": "yes", "second": 1, "proof": "a bit of foam"}
    calls = folder(tmp_path, monkeypatch, answer=said(), areas={"story": {k: one for k in story.POINTS["story"]}})
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    out = watch.work(tmp_path, 1)
    assert out.status == "done" and [a["key"] for a in out.data["areas"]] == ["story", "audience"]
    assert sum(u.endswith("/place") for _, u, _ in calls) == 1 and deleted_after_the_video(calls) and "secret-key" not in str(calls)
    save(tmp_path, "watch", out)
    assert "G1" in {i.id for i in proof_items(tmp_path, 1)}
    monkeypatch.setattr(story, "ask", lambda *a: pytest.fail("Qwen is not needed"))
    form = {"outside_ok": True}
    assert "Gemini" in story.look("v", ITEMS, set(), 10.0, ["Tanishq"], form, None, True, load(tmp_path, "watch"))[0].by


def test_a_failure_is_shown_and_the_video_is_still_deleted(tmp_path, monkeypatch):
    calls = folder(tmp_path, monkeypatch)
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    out = watch.work(tmp_path, 1)
    assert out.status == "failed" and "limit" in out.error and deleted_after_the_video(calls) and watch.for_report(out)["used"] is False
    assert all(run.uses_qwen(s, tmp_path) for s in run.USES_QWEN)                    # Qwen takes over everything
    calls = folder(tmp_path, monkeypatch, answer=said())             # only the story question fails: the rest is kept
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    out = watch.work(tmp_path, 1)
    save(tmp_path, "watch", out)
    assert out.status == "done" and "areas" not in out.data and deleted_after_the_video(calls)
    assert [s for s in sorted(run.USES_QWEN) if run.uses_qwen(s, tmp_path)] == ["tips"]      # only for the story
    assert watch.add_answers([BRAND], [nothing(BRAND)], StageResult(status="failed"))[0].quote == ""


# ---- the switch: Gemini is the main viewer, Qwen is the backup
def test_a_brand_or_claim_that_gemini_forgot_is_found_in_the_words(tmp_path, monkeypatch):
    """Tanishq2, 29 December 2026: Gemini wrote down "in Chanel today", but its list of brands had only Vogue."""
    folder(tmp_path, monkeypatch, answer=said(brands=[{"name": "Vogue", "shown": True, "spoken": False, "second": 0, "proof": "logo"}],
                                              claims={"c1": {"answer": "no", "second": 0, "proof": ""}}))
    heard = [Item(id="S1", source="speech", start=1, end=3, text="I'm of course in Chanel today"), Item(id="S2", source="speech", start=4, end=6, text="this gold is one hundred percent pure")]
    save(tmp_path, "timeline", StageResult(status="done", items=heard))
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    WORDS.update(brands=[{"item_id": "S1", "name": "Chanel"}, {"item_id": "S1", "name": "Invented"}], c1={"answer": "makes", "item_id": "S2", "quote": "one hundred percent pure"})
    save(tmp_path, "watch", watch.work(tmp_path, 1))
    monkeypatch.setattr(judge, "ask", lambda *a, **k: pytest.fail("Qwen was asked"))
    before = [CheckResult(**r) for r in judge.work(tmp_path, 1).data["results"]]
    after = {r.rule_id: r for r in watch.add_answers([BRAND, CLAIM], before, watch.load(tmp_path, "watch"))}
    assert after["other"].names == ["Chanel", "Vogue"] and "Chanel (0:01)" in after["other"].reason
    assert after["pure"].result == "not_met" and after["pure"].quote and after["pure"].needs_person          # Gemini's "no" does not clear it


def test_qwen_is_not_asked_when_gemini_has_answered(tmp_path, monkeypatch):
    one = {"answer": "yes", "second": 1, "proof": "a bit of foam"}
    folder(tmp_path, monkeypatch, answer=said(), areas={"story": {k: one for k in story.POINTS["story"]}})
    for module in (scene, parts, judge, tips, story):
        monkeypatch.setattr(module, "ask", lambda *a, **k: pytest.fail("Qwen was asked"))
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    save(tmp_path, "watch", watch.work(tmp_path, 1))
    assert not any(run.uses_qwen(s, tmp_path) for s in run.USES_QWEN)
    seen = scene.work(tmp_path, 1)
    assert [(i.start, i.end) for i in seen.items] == [(0, 5), (5, 10)] and "may show sensitive content" in seen.items[1].text and "sensitive" not in seen.items[0].text
    assert seen.coverage[0].status == "partial"                      # a person must still check the pictures
    assert [(p["name"], p["start"], p["end"]) for p in parts.work(tmp_path, 1).data["parts"]] == [("hook", 0, 4), ("other", 4, 6), ("claim", 6, 10)]
    first = {r["rule_id"]: r for r in judge.work(tmp_path, 1).data["results"]}
    assert set(first) == {"other", "pure"} and all(r["needs_person"] and r["evidence"] != "clear" for r in first.values())
    assert judge.work(tmp_path, 2).data["results"] == []
    late = [Item(id="S1", source="speech", start=1, end=2, text="hello there")]
    assert [t.kind for _, t in tips.opening(late, ["Tanishq"], parts.fixed(10), said=said())] == ["topic"] and tips.opening(late, ["Tanishq"], parts.fixed(10), said=said(opening="yes")) == []


@pytest.mark.parametrize("broken", [{"shots": []}, {"sections": []}, {"claims": {}}, {"brands": "x"}, {"speech": None}])
def test_half_an_answer_means_that_qwen_does_the_work(tmp_path, monkeypatch, broken):
    calls = folder(tmp_path, monkeypatch, answer=said(**broken))
    out = ask_gemini.work(tmp_path, 1)
    save(tmp_path, "ask_gemini", out)
    assert out.status == "failed" and calls[-1][0] == "DELETE" and ask_gemini.answer(tmp_path) is None
    assert all(run.uses_qwen(s, tmp_path) for s in run.USES_QWEN)


def test_if_the_comparison_breaks_qwen_checks_the_claims(tmp_path):
    save(tmp_path, "ask_gemini", StageResult(status="done", data={"said": said(), "areas": []}))
    save(tmp_path, "watch", StageResult(status="failed"))
    assert run.uses_qwen("judge", tmp_path) and not run.uses_qwen("scene", tmp_path)


def test_if_gemini_cannot_read_the_words_qwen_does(tmp_path, monkeypatch):
    folder(tmp_path, monkeypatch, answer=said())
    save(tmp_path, "ask_gemini", ask_gemini.work(tmp_path, 1))
    WORDS["fail"] = True
    out = watch.work(tmp_path, 1)
    save(tmp_path, "watch", out)
    assert out.status == "done" and "words" not in out.data and run.uses_qwen("judge", tmp_path) and not run.uses_qwen("scene", tmp_path)


@pytest.mark.parametrize("reply", [{"brands": "x"}, {"brands": [{"item_id": "S1"}]}, {"brands": [], "c1": {"answer": "maybe"}}])
def test_words_in_the_wrong_form_are_not_used(monkeypatch, reply):
    monkeypatch.setattr(gemini, "ask", lambda *a, **k: reply)
    with pytest.raises(gemini.NoAnswer):
        watch.read_words(ITEMS, [CLAIM])


def test_a_stopped_step_leaves_no_video_at_google(tmp_path, monkeypatch):
    calls = folder(tmp_path, monkeypatch, answer=said())
    (tmp_path / gemini.LEFT).write_text('{"name": "files/9"}', encoding="utf-8")          # the process was stopped in the middle
    monkeypatch.setattr(run, "run_stage", lambda *a: (_ for _ in ()).throw(child.Halted()))
    with pytest.raises(child.Halted):
        run.run_step(run.STEPS.index(("ask_gemini", 1)), tmp_path, {"other": 30})
    assert calls[-1][0] == "DELETE" and calls[-1][1].endswith("files/9") and not (tmp_path / gemini.LEFT).exists()
    ask_gemini.work(tmp_path, 1)
    assert not (tmp_path / gemini.LEFT).exists()


def test_google_busy_gets_more_tries(monkeypatch):
    tries = []

    def send(*a, **k):
        tries.append(1)
        if len(tries) < 4:
            raise gemini.Busy("503")
        return {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "text", "text": "{}"}]}]}, {}
    monkeypatch.setattr(gemini, "send", send)
    monkeypatch.setattr(gemini, "BUSY_WAITS", (0, 0, 0, 0))
    assert gemini.ask(None, "s", {}, {}) == {} and len(tries) == 4


def test_a_badly_read_subtitle_is_marked_and_a_real_name_stays_first():
    shown = [Item(id="S1", source="speech", start=1, end=4, text="whether it comes to your jewellery"), Item(id="T1", source="screen", start=1, end=3, text="Cusi iewellery", readings=3),
             Item(id="S2", source="speech", start=6, end=8, text="I'm in Chanel today")]
    r = judge.judge_brands(BRAND, shown, OWN, "none", said=[{"item_id": "T1", "name": "Cusi iewellery"}, {"item_id": "S2", "name": "Chanel"}])
    assert r.names == ["Chanel"] and r.quote == "Chanel" and "maybe misread: Cusi iewellery" in r.reason


def test_qwen_leaves_the_memory_after_its_last_step(tmp_path, monkeypatch):
    save(tmp_path, "ask_gemini", StageResult(status="done", data={"said": said(), "areas": []}))
    save(tmp_path, "watch", StageResult(status="done"))              # judge needs Qwen, tips does not
    freed = []
    monkeypatch.setattr(run, "run_stage", lambda *a: StageResult(status="done"))
    monkeypatch.setattr(run, "unload", lambda: freed.append(1))
    run.run_step(run.STEPS.index(("judge", 1)), tmp_path, {"other": 30})
    assert freed == [1]


def test_a_claim_that_gemini_is_not_sure_about_is_asked():
    out = judged(claims={"c1": {"answer": "unclear", "second": 0, "proof": ""}})
    r = final(CLAIM, nothing(CLAIM), out)
    assert r.quiet == "" and "could not tell" in r.reason
    r = final(CLAIM, nothing(CLAIM), judged())
    assert r.quiet == "nothing_found" and r.reason.count("Gemini") == 1 and "also watched" in r.reason


def test_a_partner_on_an_end_card_is_a_note_and_not_a_question():
    card = [Item(id=f"T{n}", source="screen", start=8, end=9, text=t, readings=3) for n, t in enumerate(("TANISHQ", "X", "De Beers"), 5)]
    out = judged(items=ITEMS + card, brands=[{"name": "De Beers", "shown": True, "spoken": False, "second": 8, "proof": "end card"}])
    assert final(BRAND, nothing(BRAND), out).quiet == "note"
