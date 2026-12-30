# audit/advice.py
"""Turn results into instructions, their order, the creator message and a subtitle file. No AI here."""
import textwrap
from pathlib import Path
from audit.words import clock, say

SIZE = {"reshoot": 0, "voice_over": 1, "edit": 2, "caption": 3, "ask_brand": 4, "person": 5}
LEVEL = {"rules_safety": 0, "product": 1, "brief": 2, "sound_picture": 3}


def options(words: list[str]) -> str:
    return " or ".join(f"“{w}”" for w in words[:3])


def fix_for(rule: dict, result: dict, source: str, state: str) -> dict:
    """kind = size of the fix, do = the instruction, done = how we know it is fixed."""
    kind, quote, check = rule["fix_type"], result["quote"], rule["check"]
    if not rule["fixable"]:
        return {"kind": "person", "do": say("fix.never"), "done": ""}
    done = say("done.other")
    if result.get("review") == "problem" and check == "music":
        return {"kind": "person", "do": say("fix.music"), "done": say("done.music")}
    if result.get("review") == "problem" and kind == "ask_brand" and quote:
        kind, check = "edit", "banned_word"   # the brand said no, so the creator must take it out
    if kind in ("ask_brand", "person"):
        do = say(f"fix.{kind}")
    elif check == "paid_label":
        kind, do, done = "edit", say("fix.label", options=options(rule["words"])), say("done.label")
    elif check in ("banned_word", "claim") and quote:
        kind = {"caption": "caption", "screen": "edit"}.get(source, "voice_over")
        do = say({"caption": "fix.caption_word", "screen": "fix.screen_word"}.get(source, "fix.speech_word"), quote=quote)
        done = say("done.word", quote=quote)
    elif check == "exact_code":
        right = rule["expected"]
        if quote:
            kind = {"caption": "caption", "screen": "edit"}.get(source, "voice_over")
            do = say({"caption": "fix.code_caption", "screen": "fix.code_screen"}.get(source, "fix.code_speech"), quote=quote, right=right)
        else:
            do = say("fix.code_missing", right=right)
        done = say("done.code", right=right)
    elif check == "required_word":
        do = say("fix.add_caption" if rule["where"] == ["caption"] else "fix.add_words", options=options(rule["words"]))
        done = say("done.present")
    else:
        do = say(f"fix.{kind}")
    if state == "published" and kind != "caption":
        kind = {"reshoot": "person", "ask_brand": "ask_brand", "person": "person"}.get(kind, "edit")
        do = say(f"posted.{kind}")
    return {"kind": kind, "do": do, "done": done}


def in_order(rows: list[dict]) -> list[dict]:
    """Law and safety first, then the biggest fix: filming again can make small edits pointless."""
    return sorted(rows, key=lambda r: (LEVEL.get(r["area"], 9), SIZE[r["fix"]["kind"]], r["start"] or 0))


def together(rows: list[dict]) -> list[dict]:
    """Two rules that point at the same words give one instruction, not two."""
    out = {}
    for r in in_order(rows):
        key = (r["proof_id"], r["quote"].lower()) if r["quote"] else (r["rule_id"],)
        out.setdefault(key, r)
    return list(out.values())


def message(brand: str, state: str, rows: list[dict], waiting: int, good: list[str], tips: list[dict]) -> str:
    """Only proven problems, or AI findings a person confirmed. AI ideas and open checks are not told."""
    must = [r for r in rows if r["group"] == "must_fix" and (r["basis"] != "ai" or r["review"] == "problem")]
    must, ideas = together(must), [t for t in tips if not t["by_ai"]]
    lines = [say("message.hello", state="post" if state == "published" else "draft", brand=brand), ""]
    if good:
        lines += [say("message.keep")] + [f"- {g}" for g in good[:2]] + [""]
    if must:
        lines.append(say("message.must_posted" if state == "published" else "message.must"))
        for n, r in enumerate(must, 1):
            at = f"{clock(r['start'])} " if r["start"] is not None else ""
            lines.append(f"{n}. {at}{r['fix']['do']} {r['fix']['done']}".rstrip())
    else:
        lines.append(say("message.nothing_yet"))
    lines.append("")
    if waiting:
        lines += [say("message.waiting_posted" if state == "published" else "message.waiting"), ""]
    if ideas:
        lines += [say("message.optional")] + [f"- {t['text']}" for t in ideas] + [""]
    return "\n".join(lines + [say("message.goodbye" if must else "message.goodbye_ok")])


def subtitles(items, check_ids: set, file: Path) -> dict:
    """What was heard, as an SRT file. A line that needs a look starts with [CHECK], so nobody posts it by mistake."""
    import pysubs2
    subs, marked = pysubs2.SSAFile(), 0
    for i in (i for i in items if i.source == "speech"):
        rows = textwrap.wrap(i.text, 42)
        cues = ["\n".join(rows[n:n + 2]) for n in range(0, len(rows), 2)]
        total, at = sum(map(len, cues)), i.start
        for cue in cues:                      # a long sentence is split; the times inside it are estimates
            end = at + (i.end - i.start) * len(cue) / total
            event = pysubs2.SSAEvent(start=int(at * 1000), end=int(end * 1000))
            event.plaintext = ("[CHECK] " if i.id in check_ids else "") + cue
            subs.append(event)
            at = end
        marked += i.id in check_ids
    if not len(subs):
        return {}
    subs.save(str(file), encoding="utf-8")
    return {"file": file.name, "lines": len(subs), "check": marked}
