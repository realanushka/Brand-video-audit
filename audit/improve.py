# audit/improve.py
"""Improvement areas: one line for each part of the craft. It says good, better (can be better) or unknown (could not tell).
'good' only after a real measurement. There are no scores, and decide.py never reads this."""
from pathlib import Path
from audit.models import Area, Item, Point, Tip
from audit.rules import clean, find_word
from audit.settings import SETTINGS
from audit.timeline import _words
from audit.words import clock, say

T = SETTINGS["tips"]
TITLE = {"hook": "The first seconds", "message": "Brand and product name", "picture": "Picture quality", "sound": "Sound", "text": "Text on the screen",
         "pace": "Cuts and pace", "ending": "The ending"}
AREA_OF = {"late_start": "hook", "topic": "hook", "topic_line": "hook", "name_late": "message", "name_missing": "message", "blurry": "picture", "dark": "picture",
           "small_picture": "picture", "low_volume": "sound", "noise": "sound", "silence": "sound", "short_text": "text", "no_subtitles": "text",
           "unchanged_shot": "pace", "no_ask": "ending"}
ASK = ["link in bio", "link in my bio", "link below", "the link", "tap", "click", "swipe", "shop now", "shop at", "shop on", "buy now", "buy it", "order now", "order yours", "get yours",
       "use code", "use my code", "use the code", "code", "follow", "subscribe", "visit", "download", "sign up", "book now", "try it", "comment below", "tell me in the comments",
       "dm me", "dm us", "message us", "save this", "share this", "check out", "check it out", "website"]      # phrases, not single everyday words such as "try"


# ---- picture: measured on the saved pictures
def blur_of(gray) -> float | None:
    """0 = sharp, 1 = blurry: how much detail is left after one more blur (idea: Crete, 2007). None = too plain to tell."""
    import cv2
    import numpy as np
    high, wide = gray.shape
    k = 540 / min(high, wide)
    gray = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR).astype(np.float32)
    best = []
    pairs = []
    for axis, size in ((1, (9, 1)), (0, (1, 9))):
        first, again = np.abs(np.diff(gray, axis=axis)), np.abs(np.diff(cv2.blur(gray, size), axis=axis))
        pairs.append((first, np.maximum(0, first - again)))
    y, x = gray.shape[0] // 6, gray.shape[1] // 6
    for a in range(6):
        for b in range(6):
            field = [(d[a * y:(a + 1) * y, b * x:(b + 1) * x], v[a * y:(a + 1) * y, b * x:(b + 1) * x]) for d, v in pairs]
            detail = [(float(d.mean()), float((d.sum() - v.sum()) / max(d.sum(), 1e-6))) for d, v in field]
            if max(d for d, _ in detail) > 1:
                best.append(max(left for d, left in detail if d > 0.5))
    return float(np.percentile(best, 15)) if len(best) >= 4 else None      # the sharpest parts count: a soft background is normal


def look(run_dir: Path, frames: list[dict]) -> list[dict]:
    """For each saved picture: blur and brightness."""
    import cv2
    import numpy as np
    from audit.product import picture
    out = []
    for f in frames:
        gray = cv2.cvtColor(picture(run_dir / f["file"]), cv2.COLOR_BGR2GRAY)
        out.append({"time": f["time"], "blur": blur_of(gray), "light": float(np.percentile(gray, 90))})
    return out


def size_of(video: Path) -> tuple[int, int] | None:
    import cv2
    film = cv2.VideoCapture(str(video))
    size = int(film.get(cv2.CAP_PROP_FRAME_WIDTH)), int(film.get(cv2.CAP_PROP_FRAME_HEIGHT))
    film.release()
    return size if min(size) > 0 else None


def stretches(marks: list[tuple[float, bool]], seconds: float, least: float) -> list[tuple[float, float]]:
    """Times where a fault lasts long enough. One odd picture, a fade or a quick movement does not count."""
    out, start = [], None
    for t, bad in [*marks, (seconds, False)]:
        if bad and start is None:
            start = t
        elif not bad and start is not None:
            if t - start >= least:
                out.append((start, t))
            start = None
    return sorted(out, key=lambda x: x[0] - x[1])


# ---- ideas that are new here; the older ones are made in tips.py
def more_ideas(facts: dict, items: list[Item], logo_ids: set, own: list[str], worked: set, english: bool, seen: list[dict], size) -> list[tuple]:
    """(order, kind, start, end, item, values)"""
    out, seconds = [], facts["seconds"]
    speech = [i for i in items if i.source == "speech"]
    screen = [i for i in items if i.source == "screen" and not i.block and i.readings >= 2]
    for a, b in stretches([(p["time"], p["blur"] is not None and p["blur"] >= T["blur"]) for p in seen], seconds, T["bad_picture_seconds"])[:1]:
        out.append((1, "blurry", a, b, None, {"at": clock(a), "seconds": f"{b - a:.0f}"}))
    for a, b in stretches([(p["time"], p["light"] < T["dark"]) for p in seen], seconds, T["bad_picture_seconds"])[:1]:
        out.append((2, "dark", a, b, None, {"at": clock(a), "seconds": f"{b - a:.0f}"}))
    if size and min(size) < T["small_picture"]:
        out.append((3, "small_picture", None, None, None, {"wide": size[0], "high": size[1]}))
    if english and own and {"speech", "screen"} <= worked and (speech or screen):
        first = named(speech + screen, own)
        if first is None:
            out.append((3, "name_missing", None, None, None, {"name": " or ".join(own)}))
        elif first.start > seconds / 2:
            out.append((3, "name_late", first.start, first.end, first, {"name": own[0], "at": clock(first.start)}))
    if {"speech", "screen"} <= worked and len(speech) >= 3:
        shown = {w for i in screen if i.id not in logo_ids for w in _words(i.text)}
        spoken = [w for i in speech for w in _words(i.text) if len(w) > 3]
        if len(spoken) >= 10 and sum(w in shown for w in spoken) < 0.3 * len(spoken):
            out.append((3, "no_subtitles", None, None, None, {}))
    if english and {"speech", "screen"} <= worked and speech and asked(speech + screen, seconds) is None:
        out.append((4, "no_ask", max(0.0, seconds - T["ending_seconds"]), seconds, None, {"seconds": T["ending_seconds"]}))
    return out


def named(items: list[Item], own: list[str]) -> Item | None:
    return min((i for i in items if any(find_word(o, i.text) for o in own)), key=lambda i: i.start, default=None)


def asked(items: list[Item], seconds: float) -> tuple[Item, str] | None:
    """The last words that ask people to do something."""
    for i in sorted(items, key=lambda i: -i.end):
        if i.end >= seconds - T["ending_seconds"]:
            for w in ASK:
                if m := find_word(w, i.text):
                    return i, m.group()
    return None


# ---- the seven lines
def point(tip: Tip) -> Point:
    return Point(kind=tip.kind, text=tip.text, why=say(f"why.{tip.kind}"), done=say(f"goal.{tip.kind}"), start=tip.start, end=tip.end, by_ai=tip.by_ai)


def areas(tips: list[Tip], facts: dict, sound: dict, items: list[Item], logo_ids: set, own: list[str], worked: set, english: bool, seen: list[dict], size) -> list[Area]:
    speech = [i for i in items if i.source == "speech"]
    screen = [i for i in items if i.source == "screen" and not i.block and i.readings >= 2]
    words = speech + [i for i in screen if i.id not in logo_ids]
    both, seconds = {"speech", "screen"} <= worked, facts["seconds"]
    good, unknown = {}, {}

    first = min((i.start for i in words), default=None)
    if first is None:
        unknown["hook"] = say("area.no_words")
    else:
        good["hook"] = say("area.hook_now") if first < 1 else say("area.hook", seconds=f"{first:.1f}")
    name = named(speech + screen, own) if own else None
    if name and english:
        good["message"] = say("area.message", at=clock(name.start))
    else:
        unknown["message"] = say("area.no_name" if own and both and english else "area.not_read")
    measured = [p for p in seen if p["blur"] is not None]
    if not seen:
        unknown["picture"] = say("area.no_picture")
    elif len(measured) < 0.5 * len(seen):
        unknown["picture"] = say("area.plain_picture")
    else:
        good["picture"] = say("area.picture", count=len(measured))
    if not facts["has_sound"]:
        unknown["sound"] = say("area.silent")
    elif not speech or facts.get("loudness") is None:
        unknown["sound"] = say("area.no_voice")
    elif sound.get("voice") != "clear enough":
        unknown["sound"] = say("area.voice_unknown")
    else:
        good["sound"] = say("area.sound")
    long = [i for i in screen if i.id not in logo_ids and len(_words(i.text)) >= 4]
    if "screen" not in worked:
        unknown["text"] = say("area.not_read")
    elif not long:
        unknown["text"] = say("area.no_text")
    else:
        good["text"] = say("area.text", count=len(long))
    good["pace"] = say("area.pace", count=len(facts["cuts"]), most=T["unchanged_shot_seconds"])
    ask = asked(speech + screen, seconds)
    if ask and english:
        good["ending"] = say("area.ending", words=clean(ask[1]), at=clock(ask[0].start))
    else:
        unknown["ending"] = say("area.no_ending" if both and english else "area.not_read")

    out = []
    for key, title in TITLE.items():
        points = [point(t) for t in tips if AREA_OF[t.kind] == key]
        sure = [p for p in points if not p.by_ai]
        state = "better" if points else "good" if key in good else "unknown"
        note = "" if sure else good.get(key) or unknown[key]
        out.append(Area(key=key, title=title, state=state, note=note, points=points))
    return out
