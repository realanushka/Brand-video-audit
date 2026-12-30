# audit/rules.py
import unicodedata
from difflib import SequenceMatcher
import regex
from datetime import date
from audit.models import CheckResult, Coverage, Form, Item, Rule, StageResult
from audit.music import music_result
from audit.settings import read_input
from audit.sort_out import gaps
from audit.stage import all_items, load, main
from audit.words import clock, say

_WORD = r"[\p{L}\p{M}\p{N}]"


def clean(text: str) -> str:
    """The same Hindi or Telugu word can be stored in two ways. Make them equal."""
    return regex.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def find_word(phrase: str, text: str):
    """Whole-word search. 'made' is not 'ad'. Works in Hindi and Telugu."""
    phrase = clean(phrase)
    if not phrase:
        return None
    return regex.search(rf"(?<!{_WORD}){regex.escape(phrase)}(?!{_WORD})", clean(text), regex.IGNORECASE)


def verify_quote(item, quote: str) -> bool:
    """The quote must be inside the saved item, word for word."""
    return item is not None and find_word(quote, item.text) is not None


def label_needed(video_seconds: float):
    """ASCI label time in seconds. None = the whole brand section, so a person checks."""
    if video_seconds <= 15:
        return min(3.0, video_seconds)
    if video_seconds <= 120:
        return video_seconds / 3
    return None


def seconds_seen(items) -> float:
    """Total time on screen, without counting an overlap twice."""
    total, last = 0.0, 0.0
    for a, b in sorted((i.start, i.end) for i in items if i.start is not None and i.end is not None):
        total += max(0.0, b - max(a, last))
        last = max(last, b)
    return total


def blank(rule: Rule, **more) -> CheckResult:
    waits = {"paid_label": "legal", "claim": "legal", "music": "proof", "other_brand": "ask_brand"}
    first = {"needs_person": rule.needs_person, "critical": rule.critical, "fixable": rule.fixable,
             "fix_type": rule.fix_type, "wait_for": waits.get(rule.check, "look")}
    return CheckResult(rule_id=rule.id, area=rule.area, **{**first, **more})


def strength(item: Item) -> dict:
    """How sure is the reading? One speech reader, or one frame, is not enough."""
    if item.source == "caption" or item.readings >= 2:
        return {"evidence": "clear"}
    return {"evidence": "check_this", "wait_for": "listen" if item.source == "speech" else "look"}


def found(rule: Rule, item: Item, quote: str, result: str, reason: str) -> CheckResult:
    return blank(rule, result=result, proof_id=item.id, quote=quote, start=item.start,
                 end=item.end, reason=reason, **strength(item))


def best(hits):
    """Prefer the strongest proof: caption or repeated reading before a single one."""
    return max(hits, key=lambda h: (h[0].source == "caption" or h[0].readings >= 2))


def not_found(rule: Rule, coverage: list[Coverage], items: list[Item], result: str) -> CheckResult:
    """'Not found' counts only if every needed reader worked and finished."""
    state = {c.source: c for c in coverage}
    for source in rule.where:
        c = state.get(source)
        if source == "caption" and c and c.status == "not_given" and rule.where != ["caption"]:
            continue                          # a draft has no caption yet
        if c is None or c.status not in ("done", "nothing"):
            why = (c.note or c.status) if c else "did not run"
            return blank(rule, reason=f"Could not check {source}: {why}. It is not a pass.")
    if "speech" in rule.where and any(i.source == "speech" and i.readings < 2 for i in items):
        return blank(rule, result=result, evidence="check_this", wait_for="listen", searched=True,
                     reason="Not found, but only one speech reader was used. Please listen.")
    return blank(rule, result=result, evidence="clear", searched=True, reason="Not found in a full search.")


def looks_like(expected: str, word: str) -> bool:
    """LOVE51 looks like LOVE15. Needs a digit, so normal words are not compared."""
    a, b = expected.upper(), word.upper()
    return a != b and any(x.isdigit() for x in b) and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.75


ALIKE = str.maketrans("OoIilL", "001111")      # O and 0, I and l and 1 look the same on a screen


def code_words(item: Item):
    """Each word, and two words together: a spoken 'LOVE 51' is one code."""
    words = list(regex.finditer(rf"{_WORD}+", clean(item.text)))
    for n, w in enumerate(words):
        yield w.group(), w.group()
        if n + 1 < len(words):
            yield w.group() + words[n + 1].group(), clean(item.text)[w.start():words[n + 1].end()]


def point_out(rule: Rule, items: list[Item], answer: CheckResult) -> CheckResult:
    """Show a person something that may answer the rule, such as 'in association with'."""
    hits = [(i, m.group()) for i in items if i.source in rule.where
            for w in rule.look_for if (m := find_word(w, i.text))]
    if not hits:
        return answer
    item, quote = best(hits)
    more = found(rule, item, quote, "unclear", "")
    seen = seconds_seen([i for i, _ in hits if i.source == "screen"])
    more.reason = f'{answer.reason} But "{quote}" was found' + (f" (on screen for at least {seen:.1f} s)" if seen else "") \
        + ". A person decides what it means."
    more.evidence, more.wait_for = "check_this", answer.wait_for
    return more


def check_rule(rule: Rule, items: list[Item], coverage: list[Coverage], video_seconds: float) -> CheckResult:
    here = [i for i in items if i.source in rule.where]
    hits = [(i, m.group()) for i in here for w in rule.words if (m := find_word(w, i.text))]
    if rule.check == "banned_word":
        if not hits:
            return not_found(rule, coverage, here, "met")
        item, quote = best(hits)
        answer = found(rule, item, quote, "not_met", f'"{quote}" is on the list for this check')
        if rule.ban_type == "claim":          # "does not cure" may be allowed
            answer.needs_person, answer.wait_for = True, "legal"
        return answer
    if rule.check == "required_word":
        if hits:
            item, quote = best(hits)
            return found(rule, item, quote, "met", "Required words found")
        return not_found(rule, coverage, here, "not_met")
    if rule.check == "exact_code":
        want = rule.expected.upper()
        wrong = [(i, shown) for i in here for joined, shown in code_words(i)
                 if looks_like(want, joined) and joined.upper().translate(ALIKE) != want.translate(ALIKE)
                 and not find_word(want, shown)]
        alike = [(i, shown) for i in here for joined, shown in code_words(i)
                 if joined.upper() != want and joined.upper().translate(ALIKE) == want.translate(ALIKE)]
        if wrong:
            item, quote = best(wrong)
            return found(rule, item, quote, "not_met", f"Shows {quote}; the brief says {rule.expected}")
        if alike:
            item, quote = best(alike)
            answer = found(rule, item, quote, "unclear", f"Reads like {quote}; the brief says {rule.expected}. "
                           "O and 0, or I, l and 1, look the same. A person must look.")
            answer.evidence = "check_this"
            return answer
        right = [(i, m.group()) for i in here if (m := find_word(rule.expected, i.text))]
        if right:
            item, quote = best(right)
            return found(rule, item, quote, "met", "Code is correct")
        return not_found(rule, coverage, here, "not_met")
    if rule.check == "unread":
        left = gaps(coverage)
        if not left:
            return blank(rule, result="met", evidence="clear", reason="All words were read.")
        notes = "; ".join(f"{'speech' if c.source == 'speech' else 'screen text'}: {c.note or c.status}" for c in left)
        at = regex.search(r"(\d+):(\d\d)", notes)
        return blank(rule, evidence="check_this", wait_for="listen", start=float(int(at[1]) * 60 + int(at[2])) if at else None,
                     reason=f"The tool could not read all the words. {notes[0].upper()}{notes[1:]}.")
    if rule.check == "paid_label":
        if not hits:
            answer = not_found(rule, coverage, here, "not_met")
            answer.wait_for = "legal"
            return point_out(rule, items, answer)
        need = label_needed(video_seconds)
        shown = seconds_seen([i for i, _ in hits if i.source == "screen"])
        item, quote = best(hits)
        text = "the whole brand section" if need is None else f"{need:.1f} s"
        answer = found(rule, item, quote, "met" if need is not None and shown >= need else "not_met",
                       f"Label on screen for {shown:.1f} s; the rule asks for {text}")
        answer.wait_for = "legal"
        return answer
    return point_out(rule, items, blank(rule, reason="A person must check this."))   # claim, product, visual, music


def product_result(rule: Rule, seen: StageResult) -> CheckResult:
    """The closest pictures, for a person to compare. No limit was tested, so no yes or no."""
    if seen.status != "done":
        return blank(rule, reason=say("product.failed"))
    if not seen.data["photos"]:
        return blank(rule, wait_for="ask_brand", reason=say("product.no_photo", product=seen.data["product"]))
    times = sorted({m["time"] for c in seen.data["closest"] for m in c["moments"][:1]})
    return blank(rule, start=times[0], reason=say("product.look", product=seen.data["product"], at=", ".join(map(clock, times))))


def work(run_dir, pass_no):
    context, timeline = load(run_dir, "context"), load(run_dir, "timeline")
    items, seconds = all_items(run_dir, pass_no), load(run_dir, "prepare").data["seconds"]
    results = []
    for raw in context.data["rules"]:
        rule = Rule(**raw)
        try:
            if rule.check == "music":
                sound = load(run_dir, "sound")
                if sound.status != "done":
                    raise ValueError("the sound was not read")
                results.append(music_result(rule, [i for i in items if i.source == "sound"], Form(**context.data["form"]),
                                            date.fromisoformat(read_input(run_dir)["today"]), load(run_dir, "prepare").data["has_sound"]))
            elif rule.check == "product":
                results.append(product_result(rule, load(run_dir, "product")))
            else:
                results.append(check_rule(rule, items, timeline.coverage, seconds))
        except Exception as problem:          # one bad rule must not hide the others
            results.append(blank(rule, reason=f"This check failed: {problem}. It is not a pass."))
    return StageResult(status="done", data={"results": [r.model_dump() for r in results]})


if __name__ == "__main__":
    main("rules", work)
