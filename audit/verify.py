# audit/verify.py
"""Join code answers and AI answers, then check every ID, quote and time."""
from audit.models import CheckResult, Form, Item, Rule, StageResult
from audit.rules import blank, verify_quote
from audit.sort_out import sort_out
from audit.settings import read_input
from audit.stage import load, main, proof_items, results_of
from audit.watch import add_answers


def merge(rules: list[Rule], code: list[CheckResult], ai: list[CheckResult]) -> list[CheckResult]:
    """Later answers win. AI may answer claim, product and visual rules only."""
    final = {r.id: blank(r) for r in rules}   # a rule with no answer stays "unclear"
    kinds = {r.id: r.check for r in rules}
    for answer in code:
        if answer.rule_id in final:
            final[answer.rule_id] = answer
    for answer in ai:
        if kinds.get(answer.rule_id) in ("claim", "product", "visual", "other_brand"):
            answer.basis, answer.needs_person = "ai", True
            if answer.evidence == "clear":
                answer.evidence = "check_this"    # AI alone is never "clear"
            final[answer.rule_id] = answer
    return list(final.values())


def verify(answer: CheckResult, items: dict[str, Item]) -> CheckResult:
    if answer.proof_id is None and not answer.quote and answer.basis == "code":
        return answer                         # a code search that found nothing
    if answer.proof_id is None and answer.result == "unclear":
        return answer                         # nothing is claimed, so nothing to prove
    item = items.get(answer.proof_id or "")
    if verify_quote(item, answer.quote):
        answer.start, answer.end = item.start, item.end   # the AI never writes a time
        return answer
    answer.result, answer.evidence, answer.searched, answer.quiet = "unclear", "could_not_tell", False, ""
    answer.proof_id, answer.quote, answer.start, answer.end = None, "", None, None
    answer.reason = "The proof could not be confirmed. A person must check."
    return answer


def work(run_dir, pass_no):
    context = load(run_dir, "context").data
    rules = [Rule(**r) for r in context["rules"]]
    passes = range(1, pass_no + 1)            # pass 2 is laid over pass 1
    code = [r for n in passes for r in results_of(run_dir, "rules", n)]
    ai = [r for n in passes for r in results_of(run_dir, "judge", n)]
    items = {i.id: i for i in proof_items(run_dir, pass_no)}
    newer = {i.replaces: i for i in items.values() if i.replaces}
    results = []
    for r in add_answers(rules, merge(rules, code, ai), load(run_dir, "watch")):
        if r.proof_id in newer:               # the close look read this line again
            r.proof_id = newer[r.proof_id].id
        results.append(verify(r, items))
    results = sort_out(rules, results, load(run_dir, "timeline").coverage, Form(**context["form"]), read_input(run_dir).get("ask_again", []))
    return StageResult(status="done", data={"results": [r.model_dump() for r in results]})


if __name__ == "__main__":
    main("verify", work)
