# tests/unit/test_story.py (storytelling and audience fit; the AI answers are invented; nothing is sent anywhere)
import json
import tempfile
from pathlib import Path
import pytest
from audit import gemini, story, tips, words
from audit.context import saved_audience
from audit.brands import Fact, load_brand
from audit.models import Area, Form, Item

LINES = ["Why did I stop wearing my ring to work?", "It was heavy and it caught on everything.", "Then I got this light Halo ring.", "Now I wear it every day, so try a light one."]
ITEMS = [Item(id=f"S{n}", source="speech", text=t, start=n * 5.0, end=n * 5.0 + 4, readings=1) for n, t in enumerate(LINES)]
FORM = {"audience": "working women, 25 to 35"}


def states(area):
    return {c.key: c.state for c in area.checks}


def run(monkeypatch, answer, items=ITEMS, form=FORM, own=("Halo",), saved=None, done=True):
    monkeypatch.setattr(story, "ask", lambda model, system, q, schema: answer(q))
    return story.look("video.mp4", items, set(), 20.0, list(own), form, saved, done)


def yes(q):
    if "too difficult" in q["question"]:
        return {"answer": "no", "id": ""}
    return {"answer": "yes", "id": q["lines"][-1]["id"]} if isinstance(q.get("lines", [None])[0], dict) else {"answer": "yes"}


def no(q):
    return {"answer": "no", "id": ""}


def test_found_points_show_the_line_that_proves_them(monkeypatch):
    s, a = run(monkeypatch, yes)
    assert (s.state, a.state) == ("good", "good") and set(states(s).values()) == {"found"} and s.by.startswith("Qwen")
    texts = {i.text: i.start for i in ITEMS}
    assert all(texts[c.quote] == c.start and c.read for c in s.checks) and "working women" in a.note


def test_missing_points_say_what_to_do_and_are_marked_as_ai(monkeypatch):
    s, a = run(monkeypatch, lambda q: no(q) if "too difficult" not in q["question"] else {"answer": "yes", "id": "S1"} if "lines" in q else {"answer": "yes"})
    assert s.state == a.state == "better" and len(s.points) == 6 and len(a.points) == 3
    assert all(p.text and p.why and p.done and p.by_ai for p in s.points + a.points)
    assert next(p for p in a.points if p.kind == "audience_words").start == 5.0          # the difficult line


def test_two_answers_that_differ_are_not_sure(monkeypatch):
    first_yes = lambda q: yes(q) if q.get("lines") and isinstance(q["lines"][0], dict) else {"answer": "no"}
    assert states(run(monkeypatch, first_yes)[0])["hook"] == "unsure"
    first_no = lambda q: no(q) if q.get("lines") and isinstance(q["lines"][0], dict) else {"answer": "yes"}
    assert set(states(run(monkeypatch, first_no)[0]).values()) == {"unsure"}


@pytest.mark.parametrize("answer", [lambda q: None, lambda q: {"answer": "unclear", "id": ""}, lambda q: {"answer": "yes", "id": "S99"}])
def test_no_clear_answer_or_an_invented_line_is_never_good(monkeypatch, answer):
    assert [a.state for a in run(monkeypatch, answer)] == ["unknown", "unknown"]


def test_few_words_no_audience_and_unread_words(monkeypatch):
    assert [a.state for a in run(monkeypatch, no, items=ITEMS[:1])] == ["unknown", "unknown"]
    none = run(monkeypatch, yes, form={})[1]
    assert none.state == "unknown" and "Nobody told the tool" in none.note
    assert all(a.state != "better" for a in run(monkeypatch, lambda q: no(q), done=False))       # unread words can hold it


def test_the_product_must_be_ours(monkeypatch):
    assert states(run(monkeypatch, yes, own=("Atria",))[0])["product"] == "unsure"


def test_the_saved_audience_is_marked_as_not_confirmed(monkeypatch):
    fact = {"key": "audience", "value": "families", "trust": "auto", "source": "x"}
    real = load_brand("tanishq")
    pack = lambda **k: real.model_copy(update={"facts": [Fact(**{**fact, **k})]})
    assert saved_audience(pack()) == {"text": "families", "sure": False} and saved_audience(pack(use="check")) is None and saved_audience(None) is None
    assert "nobody has confirmed" in run(monkeypatch, yes, form={"audience": "unknown"}, saved=saved_audience(pack()))[1].note


def test_every_question_has_all_its_sentences():
    for area, some in [*story.POINTS.items(), ("story", story.VISUAL)]:
        for k in some:
            assert all(words.say(f"{g}.{k}") for g in (area, f"{area}_tip", f"{area}_why", f"{area}_goal"))


# ---- Gemini. "send" is replaced, so no test can reach Google.
def google(monkeypatch, said, form=None, broken=None):
    calls = []

    def send(method, url, body=None, headers=None, wait=60):
        calls.append((method, url, body))
        if broken and broken in url:
            raise gemini.NoAnswer("limit")
        if url.endswith("/upload/v1beta/files"):
            return {}, {"x-goog-upload-url": gemini.HOST + "/place"}
        if url.endswith("/place"):
            return {"file": {"name": "files/1", "uri": "u", "state": "PROCESSING"}}, {}
        if url.endswith("/interactions"):
            return {"status": "completed", "steps": [{"type": "thought"}, {"type": "model_output", "content": [{"type": "text", "text": said if isinstance(said, str) else json.dumps(said)}]}]}, {}
        return {"state": "ACTIVE"}, {}
    monkeypatch.setattr(gemini, "send", send)
    monkeypatch.setattr(gemini, "key", lambda: "secret-key")
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    monkeypatch.setitem(story.S, "provider", "gemini")
    monkeypatch.chdir(tempfile.mkdtemp())     # the note "a video is at Google" is written beside the video
    Path("video.mp4").write_bytes(b"film")
    return calls, run(monkeypatch, yes, form={**FORM, "outside_ok": True} if form is None else form)


def full(answer="yes", second=1, proof="Why did I stop wearing my ring"):
    one = {"answer": answer, "second": second, "proof": proof}
    return {a: {k: ({"answer": "no", "second": 0, "proof": ""} if k == "words" else one) for k in q} for a, q in story.POINTS.items()}


def test_gemini_is_used_only_with_permission(monkeypatch):
    for form in (FORM, {**FORM, "outside_ok": False}):
        calls, out = google(monkeypatch, full(), form=form)
        assert not calls and out[0].by.startswith("Qwen") and "nobody allowed" in out[0].note


def test_weak_points_need_a_fact_a_fix_and_a_time(monkeypatch):
    good = {"second": 12, "what": "The brand is first said at 12 seconds.", "fix": "Say the brand earlier."}
    weak = [good, {**good, "second": 500}, {**good, "fix": ""}, {**good, "second": True}, "x", {"what": 3}]
    calls, (s, a) = google(monkeypatch, {**full(), "weak": weak})
    assert s.state == "better" and a.state == "good" and [(p.start, p.text, p.why, p.by_ai) for p in s.points] == [(12.0, good["fix"], good["what"], True)] and s.points[0].done
    assert len(google(monkeypatch, {**full(), "weak": [good] * 9})[1][0].points) == gemini.MOST_WEAK
    for nothing in ([], None, "x", {}):
        assert google(monkeypatch, {**full(), "weak": nothing})[1][0].state == "good"
    sent = next(b for m, u, b in calls if u.endswith("/interactions"))
    assert json.loads(sent["input"][1]["text"])["measured"].keys() == {"video_seconds", "brand_first_said_at_second", "brand_first_shown_at_second"}
    assert "weak" in sent["response_format"]["schema"]["required"] and gemini.NO_NAMES in sent["system_instruction"]


def test_gemini_gets_the_times_that_our_tools_measured():
    items = [Item(id="T1", source="screen", start=0, end=9, text="TANISHQ"), Item(id="S1", source="speech", start=38.04, end=40, text="a piece of Tanishq on")]
    assert gemini.measured(items, ["Tanishq"], 43.8) == {"video_seconds": 43.8, "brand_first_said_at_second": 38.0, "brand_first_shown_at_second": 0}
    assert gemini.measured(items, ["Halo"], 43.8)["brand_first_said_at_second"] == "not read by our tools"


def test_a_video_without_speech_is_checked_as_a_visual_ad(monkeypatch):
    logo = [Item(id="T1", source="screen", start=0, end=9, text="TANISHQ natural Diamonds", readings=20)]
    told = [Item(id="T2", source="screen", start=0, end=9, text="I stopped wearing my ring and this is the reason why I did", readings=20)]
    talk = ["Everywhere I go, I love talking about my country and our culture"]
    assert story.is_visual(logo) and not story.is_visual(ITEMS)
    assert not story.is_visual(logo + told) and not story.is_visual(logo, talk)          # a story in text, or speech that only Gemini heard
    asked = []

    def ask(file, system, question, schema):
        asked.append((system, question))
        return {**{a: {k: {"answer": "no", "second": 0, "proof": ""} if k == "next" else {"answer": "yes", "second": 1, "proof": "a close-up"} for k in q} for a, q in question["questions"].items()}, "weak": []}
    monkeypatch.setattr(gemini, "ask", ask)
    s = gemini.areas("v", logo, 20.0, ["Tanishq"], "", False, {"uri": "u"})[0]
    assert states(s) == {"eye": "found", "seen": "found", "clear": "found", "next": "missing"} and "visual ad" in s.note and gemini.SILENT in asked[0][0]
    s = gemini.areas("v", logo, 20.0, ["Tanishq"], "", False, {"uri": "u"}, talk)[0]
    assert set(states(s)) == set(story.POINTS["story"]) and not s.note and gemini.SILENT not in asked[1][0]


def test_an_ending_without_a_next_step_is_not_good(monkeypatch):
    said = full()
    said["story"]["next"] = {"answer": "no", "second": 0, "proof": ""}
    s = google(monkeypatch, said)[1][0]
    assert s.state == "better" and [p.kind for p in s.points] == ["story_next"]


def test_gemini_answers_are_checked_and_the_video_is_deleted(monkeypatch):
    calls, (s, a) = google(monkeypatch, full())
    assert s.state == a.state == "good" and "Gemini" in s.by and all(c.read for c in s.checks) and calls[-1][0] == "DELETE"
    sent = next(b for m, u, b in calls if u.endswith("/interactions"))
    assert sent["store"] is False and "secret-key" not in json.dumps(sent)
    assert not any(c.read for c in google(monkeypatch, full(proof="a cat jumps"))[1][0].checks)       # AI's own words
    assert set(states(google(monkeypatch, full(second=500))[1][0]).values()) == {"unsure"}            # a time outside the video


@pytest.mark.parametrize("said, broken", [(full(), "interactions"), ("not json", None), ({"story": {}}, None), (full(), "/upload/")])
def test_when_gemini_fails_qwen_answers_and_the_page_says_so(monkeypatch, said, broken):
    calls, out = google(monkeypatch, said, broken=broken)
    assert out[0].by.startswith("Qwen") and "Gemini did not answer" in out[0].note
    assert broken == "/upload/" or calls[-1][0] == "DELETE"


def test_old_audits_and_the_form_still_load():
    assert Form(state="draft", speech_languages=["en"], text_languages=["en"]).outside_ok is None
    assert Area(key="hook", title="x", state="good").checks == []
    with pytest.raises(gemini.NoAnswer):
        gemini.send("POST", "https://example.com/x")
