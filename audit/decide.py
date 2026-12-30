# audit/decide.py
from audit.models import StageResult
from audit.stage import file_for, main, results_of


def settle(r) -> str:
    """Turn one rule result into: proven, waiting, ok or quiet (shown, not asked, not a pass)."""
    if r.review == "problem":
        return "proven"
    if r.review == "no_problem":
        return "ok"
    if r.quiet:
        return "quiet"
    if r.needs_person or r.evidence != "clear":
        return "waiting"
    return {"met": "ok", "not_met": "proven"}.get(r.result, "waiting")


def decide(results) -> dict:
    """Uses hard rules only. Tips are never passed in."""
    proven = [r for r in results if settle(r) == "proven"]
    waiting = [r for r in results if settle(r) == "waiting"]
    if any(not r.fixable for r in proven):
        decision = "Do not publish"
    elif proven:
        decision = "Changes needed"
    elif not results or any(r.critical for r in waiting):
        decision = "Needs a person"           # no checks is never a pass
    else:
        decision = "Ready for your sign-off"
    quiet = [r for r in results if settle(r) == "quiet"]
    groups = {}                               # one "Listen and confirm" card, not ten
    for r in waiting:
        groups.setdefault(r.wait_for, []).append(r.rule_id)
    return {"decision": decision, "must_fix": len(proven), "waiting": len(waiting),
            "quiet": len(quiet),
            "checks_done": len(results) - len(waiting) - len(quiet), "checks_total": len(results),
            "waiting_groups": groups,
            "creator_may_see": [r.rule_id for r in proven]}   # never unconfirmed AI answers


def work(run_dir, pass_no):
    last = 2 if file_for(run_dir, "verify", 2).exists() else 1
    results = results_of(run_dir, "verify", last)
    return StageResult(status="done", data=decide(results))


if __name__ == "__main__":
    main("decide", work)
