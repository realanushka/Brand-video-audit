"""Only what is found, unclear or not read is asked. 'Nothing found' is never a pass."""
import pytest
from audit import judge
from audit.brands import UNREAD
from audit.decide import decide, settle
from audit.models import CheckResult, Coverage, Form, Item, Music, Rule
from audit.rules import blank, check_rule
from audit.sort_out import sort_out

READ = [Coverage(source=s, status="done") for s in ("speech", "screen")] + [Coverage(source="caption", status="not_given")]
PARTLY = [Coverage(source="speech", status="partial", note="possible words in the music at 0:04, 0:08"), *READ[1:]]


def rule(id="r", check="claim", **more):
    base = {"claim": {"claim": "It cures pain."}, "banned_word": {"words": ["cure"]}, "required_word": {"words": ["15% off"]}}.get(check, {})
    return Rule(**{"id": id, "area": "rules_safety", "check": check, "source": "x", **base, **more})


def form(**more):
    return Form(**{"state": "draft", "speech_languages": ["en"], "text_languages": ["en"], **more})


def one(r, answer, coverage=READ, f=None, again=()):
    sort_out([r, UNREAD], [answer], coverage, f or form(), again)
    return answer.quiet, settle(answer)


def test_a_finished_search_that_found_nothing_is_not_asked_and_not_a_pass():
    answer = blank(rule(), searched=True)
    assert one(rule(), answer) == ("nothing_found", "quiet")
    d = decide([answer])
    assert (d["decision"], d["quiet"], d["waiting"], d["checks_done"]) == ("Ready for your sign-off", 1, 0, 0)


@pytest.mark.parametrize("answer", [dict(), dict(searched=False, reason="This check failed: x. It is not a pass."),
                                    dict(searched=True, quote="heals", proof_id="S1", result="not_met")])
def test_a_failure_or_a_finding_is_always_asked(answer):
    assert one(rule(), blank(rule(), **answer)) == ("", "waiting")


def test_unread_words_become_one_question():
    answer, listen = blank(rule(), searched=True), check_rule(UNREAD, [], PARTLY, 20)
    assert one(rule(), answer, PARTLY) == ("not_read", "quiet")
    assert one(UNREAD, listen, PARTLY) == ("", "waiting") and listen.start == 4.0 and "0:08" in listen.reason
    assert decide([answer, listen])["decision"] == "Needs a person"
    assert settle(check_rule(UNREAD, [], READ, 20)) == "ok"
    assert settle(check_rule(UNREAD, [], [], 20)) == "waiting"          # a reader that did not run is not 'read'
    ban = rule(check="banned_word", status="confirmed")
    assert one(ban, check_rule(ban, [], PARTLY, 20), PARTLY)[0] == "not_read"


def test_without_the_listen_question_every_check_is_asked():
    answer = blank(rule(), searched=True)
    sort_out([rule()], [answer], PARTLY, form())
    assert settle(answer) == "waiting"


def test_a_problem_of_the_last_draft_is_asked_again():
    assert one(rule(), blank(rule(), searched=True), again=["r"]) == ("", "waiting")


def test_reminders_are_only_for_things_a_video_cannot_show():
    setting, picture = rule(check="visual", needs_deal=True), rule(check="visual")
    tag = rule(check="required_word", where=["caption"])
    assert one(setting, blank(setting)) == ("reminder", "quiet") and one(picture, blank(picture)) == ("", "waiting")
    assert one(tag, check_rule(tag, [], READ, 20))[0] == "reminder"
    assert one(tag, check_rule(tag, [], READ, 20), f=form(state="published")) == ("", "waiting")


def test_music_that_was_not_heard():
    m = rule(check="music")
    assert one(m, blank(m, searched=True))[0] == "nothing_found"
    assert one(m, blank(m, searched=True), f=form(music=Music(has_music="yes")))[0] == ""
    assert one(m, blank(m, searched=True, quote="Music", proof_id="A1"))[0] == ""


def test_required_words():
    r = rule(check="required_word")
    seen = Item(id="T1", source="screen", start=1, end=3, text="15% off today", readings=3)
    once = Item(id="S1", source="speech", start=1, end=3, text="get 15% off")
    assert one(r, check_rule(r, [seen], READ, 20))[1] == "ok" and one(r, check_rule(r, [once], READ, 20))[0] == "note"
    assert one(r, check_rule(r, [], READ, 20))[1] == "waiting"          # missing: always asked


def test_a_persons_answer_wins():
    assert settle(CheckResult(rule_id="r", area="brief", quiet="note", review="problem")) == "proven"


def card(*names, x=True):
    texts = ["TANISHQ", *(["X"] if x else []), *names]
    return [Item(id=f"T{n}", source="screen", start=17.5, end=19, text=t, readings=4) for n, t in enumerate(texts)]


@pytest.mark.parametrize("items, note", [(card("De Beers Group"), True), (card("De Beers Group", x=False), False),
                                         (card("De Beers Group") + [Item(id="S1", source="speech", start=3, end=5, text="better than Kalyan")], False)])
def test_partners_on_an_end_card_are_a_note(monkeypatch, items, note):
    names = [n for n in ("De Beers Group", "Kalyan") if any(n in i.text for i in items)]
    monkeypatch.setattr(judge, "ask", lambda *a, **k: {"brands": [{"item_id": "", "name": n} for n in names]})
    r = rule(check="other_brand", area="brief")
    answer = judge.judge_brands(r, [i for i in items if len(i.text) > 1], ["Tanishq"], "m", (), items)
    assert (answer.quiet == "note") is note and answer.quote
    assert one(r, answer)[1] == ("quiet" if note else "waiting")
