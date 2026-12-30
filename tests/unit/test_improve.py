# tests/unit/test_improve.py (improvement areas; invented data; no AI model)
import re
import cv2
import numpy as np
import pytest
from audit import improve, tips, words
from audit.models import Item
from audit.parts import fixed

FACTS = {"seconds": 20.0, "has_sound": True, "loudness": -14.0, "cuts": [5.0, 10.0, 15.0], "silences": []}
CLEAR = [{"time": t / 2, "blur": 0.3, "light": 180.0} for t in range(40)]
ALL = {"speech", "screen"}


def item(text, start, end, source="speech", readings=1):
    return Item(id=f"{source}{start}", source=source, text=text, start=start, end=end, readings=readings)


def show(text, start, end):
    return item(text, start, end, "screen", 4)


GOOD = [item("this is my Halo ring", 0.2, 3), item("I wear it every single evening", 5, 9), item("tap the link in bio", 16, 19),
        show("this is my Halo ring", 0.2, 3), show("I wear it every single evening", 5, 9), show("tap the link in bio", 16, 19)]


def result(items=GOOD, facts=(), worked=ALL, english=True, seen=CLEAR, size=(1080, 1920), sound="clear enough", own=("Halo",)):
    from audit.models import Tip
    f, parts = {**FACTS, **dict(facts)}, fixed(20.0)
    found = tips.measured(f, {"voice": sound}, items, set(), parts)
    found += [(o, Tip(part="x", kind=k, start=a, end=b, text=words.say(f"tip.{k}", **v))) for o, k, a, b, _, v in improve.more_ideas(f, items, set(), list(own), worked, english, seen, size)]
    out = improve.areas([t for _, t in found], f, {"voice": sound}, items, set(), list(own), worked, english, seen, size)
    assert [a.key for a in out] == list(improve.TITLE)
    return {a.key: a for a in out}


def test_a_well_made_video_is_good_everywhere():
    assert {k: a.state for k, a in result().items()} == dict.fromkeys(improve.TITLE, "good")


@pytest.mark.parametrize("area, kind, change", [
    ("hook", "late_start", {"items": [i.model_copy(update={"start": i.start + 4, "end": min(20, i.end + 4)}) for i in GOOD]}),
    ("message", "name_missing", {"own": ["Atria"]}), ("message", "name_late", {"items": [*[i for i in GOOD if "Halo" not in i.text], show("hello you", 0, 2), item("my Halo ring", 12, 14)]}),
    ("picture", "blurry", {"seen": [{**p, "blur": 0.8 if 4 <= p["time"] < 9 else 0.3} for p in CLEAR]}),
    ("picture", "dark", {"seen": [{**p, "light": 30.0 if p["time"] < 6 else 180.0} for p in CLEAR]}),
    ("picture", "small_picture", {"size": (480, 854)}), ("sound", "low_volume", {"facts": {"loudness": -30.0}}), ("sound", "noise", {"sound": "noise behind the voice"}),
    ("sound", "silence", {"facts": {"silences": [[10, 13]]}}), ("text", "no_subtitles", {"items": [i for i in GOOD if i.source == "speech"] + [item("people always notice these little golden details", 10, 14)]}),
    ("pace", "unchanged_shot", {"facts": {"cuts": []}}), ("ending", "no_ask", {"items": [i for i in GOOD if "bio" not in i.text] + [item("I think I try to balance it", 16, 19)]})])
def test_each_fault_is_named_in_its_own_area(area, kind, change):
    a = result(**change)[area]
    assert a.state == "better" and kind in [p.kind for p in a.points] and all(p.why and p.done and p.text for p in a.points)


def test_good_is_only_said_after_a_measurement():
    unread = result(items=[], worked=set())
    assert {k for k, a in unread.items() if a.state == "good"} <= {"picture", "pace"} and not any(a.points for k, a in unread.items() if k in ("message", "ending"))
    assert result(seen=[])["picture"].state == "unknown"
    assert result(seen=[{**p, "blur": None} for p in CLEAR])["picture"].state == "unknown"
    assert result(sound="not checked: music plays too, and that confuses this check")["sound"].state == "unknown"
    assert result(facts={"has_sound": False, "loudness": None})["sound"].state == "unknown"
    other = result(english=False)
    assert other["ending"].state == "unknown" and other["message"].state == "unknown"


def test_a_short_blur_or_a_fade_is_not_named():
    assert result(seen=[{**p, "blur": 0.9, "light": 10.0} if 4 <= p["time"] < 6 else p for p in CLEAR])["picture"].state == "good"


@pytest.mark.parametrize("blur, bad", [(0, False), (0.8, False), (4, True)])
def test_blur_is_measured(blur, bad):
    r = np.random.default_rng(1)
    image = np.full((960, 540), 120, np.uint8)
    for _ in range(300):
        x, y = int(r.integers(0, 520)), int(r.integers(0, 940))
        cv2.rectangle(image, (x, y), (x + int(r.integers(10, 80)), y + int(r.integers(10, 80))), int(r.integers(0, 255)), -1)
    image = cv2.GaussianBlur(image, (0, 0), blur) if blur else image
    assert (improve.blur_of(image) >= improve.T["blur"]) == bad
    assert improve.blur_of(np.full((960, 540), 120, np.uint8)) is None


def test_every_idea_has_an_area_a_reason_and_a_goal():
    s = words.sentences()
    kinds = set(s["tip"])
    assert kinds == set(improve.AREA_OF) == set(s["why"]) == set(s["goal"])
    assert not re.search(r"score|\d+ ?%|viral", " ".join(s["why"].values()) + " ".join(s["goal"].values()))
