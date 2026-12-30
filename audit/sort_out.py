# audit/sort_out.py
"""What must a person answer, and what is only information? Code decides this; no AI.

A person is asked when something was found, is unclear, or could not be checked. The rest is shown, and is never called a pass:
  nothing_found  the search finished and found nothing
  not_read       nothing found, but not all words were read. One question ("words-not-read") covers all of these
  reminder       a video cannot show it, such as a setting of the post
  note           found, but it looks normal, such as a partner on the end card, or a message that the brief asks for"""
from audit.decide import settle
from audit.models import CheckResult, Coverage, Form, Rule

SEARCH = {"claim", "other_brand", "banned_word"}
WORDS = {"required_word", "exact_code", "banned_word"}


def gaps(coverage: list[Coverage]) -> list[Coverage]:
    """Speech or screen text that was not fully read."""
    state = {c.source: c for c in coverage}
    missing = [Coverage(source=s, status="failed", note="it did not run") for s in ("speech", "screen") if s not in state]
    return missing + [state[s] for s in ("speech", "screen") if s in state and state[s].status not in ("done", "nothing")]


def kind(rule: Rule, r: CheckResult, coverage: list[Coverage], form: Form) -> str:
    if rule.check == "visual" and rule.needs_deal:
        return "reminder"
    given = {c.source: c.status for c in coverage}
    if rule.check == "required_word" and rule.where == ["caption"] and given.get("caption") == "not_given" and form.state == "draft":
        return "reminder"
    if r.quote and rule.check == "required_word" and r.result == "met" and r.evidence != "clear":
        return "note"                         # heard once: it is there, nothing is at risk
    if r.quote:
        return r.quiet                        # judge.py marks a partner as a note
    if rule.check == "music" and r.searched and (form.music.has_music or "").strip().lower() != "yes":
        return "nothing_found"
    if rule.check in SEARCH:
        unread = [g.source for g in gaps(coverage) if g.source in rule.where]
        others = [s for s in rule.where if s not in ("speech", "screen") and given.get(s) not in ("done", "nothing", "not_given")]
        if unread and not others and (r.searched or rule.check == "banned_word"):
            return "not_read"
        return "nothing_found" if r.searched and not unread else ""
    return ""


def sort_out(rules: list[Rule], results: list[CheckResult], coverage: list[Coverage], form: Form, ask_again=()) -> list[CheckResult]:
    """ask_again: checks that were a real problem in the last draft. 'Nothing found' is not enough for these."""
    by_id = {r.id: r for r in rules}
    covered = "words-not-read" in by_id
    for r in results:
        rule = by_id[r.rule_id]
        if rule.check in WORDS and r.basis == "code" and r.result == "met" and r.evidence == "clear":
            r.needs_person = False            # surely there, or surely not there: nothing to ask, also when the rule waits for approval
        wanted = kind(rule, r, coverage, form)
        r.quiet = ""
        if r.rule_id not in ask_again and settle(r) == "waiting":      # proven or surely fine stays as it is
            r.quiet = wanted
        if r.quiet == "not_read" and not covered:
            r.quiet = ""
    return results
