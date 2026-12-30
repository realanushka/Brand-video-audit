# audit/music.py
"""Compare the music that was heard with the form. It asks for proof; it never says that music is allowed."""
import re
from datetime import date
from audit.models import CheckResult, Form, Item, Rule
from audit.words import clock, say

NEEDED = {"track": "track name and artist", "came_from": "where it came from", "licence_holder": "who has the licence",
          "platforms_and_countries": "which platforms and countries", "dates": "start and end date", "paid_use": "if paid ads are allowed"}
EMPTY = {"", "not sure", "unknown", "unclear", "?", "don't know", "dont know"}
NO = {"no", "none", "false", "not allowed"}


def known(value) -> bool:
    return value is not None and value.strip().lower() not in EMPTY


def problems(form: Form, today: date) -> list[str]:
    """Only clear conflicts. Anything harder to read is left for the person."""
    m, out = form.music, []
    if form.platform != "unknown" and form.platform.lower() not in m.platforms_and_countries.lower() \
            and not re.search(r"\b(all|any|every|worldwide)\b", m.platforms_and_countries.lower()):
        out.append(f"the plan is {form.platform}, the music details say “{m.platforms_and_countries}”")
    try:
        days = [date.fromisoformat(d) for d in re.findall(r"\d{4}-\d{2}-\d{2}", m.dates)]
    except ValueError:
        days = []
    if days and (today > max(days) or (len(days) > 1 and today < min(days))):
        out.append(f"today is {today.isoformat()}, the music dates are “{m.dates}”")
    if form.boosted and m.paid_use.strip().lower() in NO:
        out.append("the post will be a paid ad, but paid use is not allowed")
    return out


def music_result(rule: Rule, heard: list[Item], form: Form, today: date, has_sound: bool) -> CheckResult:
    from audit.rules import blank
    m = form.music
    if not heard:
        return blank(rule, wait_for="listen", searched=True, reason=say("music.none" if has_sound else "music.no_sound"))
    at = ", ".join(f"{clock(i.start)} to {clock(i.end)}" for i in heard[:4]) + (" and later" if len(heard) > 4 else "")
    missing = [text for key, text in NEEDED.items() if not known(getattr(m, key))
               and not (key == "paid_use" and form.boosted is False)]      # it will not be a paid ad
    if known(m.has_music) and m.has_music.strip().lower() in NO:
        reason = say("music.form_says_none", at=at)
    elif missing:
        reason = say("music.no_details", at=at, missing=", ".join(missing))
    elif wrong := problems(form, today):
        reason = say("music.no_match", at=at, problems="; ".join(wrong))
    elif not form.proof_files:
        reason = say("music.no_proof", at=at)
    else:
        reason = say("music.ready", at=at)
    return blank(rule, evidence="check_this", proof_id=heard[0].id, quote="Music", start=heard[0].start, end=heard[0].end, reason=reason)
