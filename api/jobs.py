# api/jobs.py
"""One audit at a time, one saved step per stage. After a restart, DBOS continues from the last finished stage."""
import json
import uuid
from threading import Lock
from pathlib import Path
from dbos import DBOS, DBOSConfig, SetWorkflowID
from audit import child, run
from audit.models import CheckResult
from audit.report import collect, html
from audit.settings import SETTINGS
from audit.stage import file_for, load, results_of
from api.db import Store, dump, now

JOBS = SETTINGS["jobs"]
QUEUE = "audits"
store: Store = None                           # set by start()
runs: Path = None
linking = Lock()
working: set[str] = set()                     # audits with a step that is running at this moment
STOPPED = "You stopped this check."


@DBOS.step(name="stage")
def one_stage(audit_id: str, n: int) -> str:
    stage, pass_no = run.STEPS[n]
    if halted(audit_id):
        return "halted"
    before = store.row("SELECT status FROM stages WHERE audit_id=? AND name=? AND pass_no=?", audit_id, stage, pass_no)
    if before and before["status"] in ("done", "failed", "skipped") and file_for(runs / audit_id, stage, pass_no).exists():
        return before["status"]               # finished before the pause
    working.add(audit_id)
    try:
        return do_stage(audit_id, n)
    except child.Halted:
        with store.open(write=True) as db:    # it starts from the beginning after Resume
            db.execute("DELETE FROM stages WHERE audit_id=? AND name=? AND pass_no=?", (audit_id, stage, pass_no))
        file_for(runs / audit_id, stage, pass_no).unlink(missing_ok=True)
        return "halted"
    finally:
        working.discard(audit_id)


def do_stage(audit_id: str, n: int) -> str:
    stage, pass_no = run.STEPS[n]
    with store.open(write=True) as db:
        db.execute("UPDATE audits SET status='running' WHERE id=? AND status='waiting'", (audit_id,))
        db.execute("INSERT OR REPLACE INTO stages (audit_id,name,pass_no,status) VALUES (?,?,?,'running')", (audit_id, stage, pass_no))
    if run.uses_qwen(stage, runs / audit_id):
        run.start_ollama()
    result = run.run_step(n, runs / audit_id, SETTINGS["limits_seconds"])
    with store.open(write=True) as db:
        db.execute("UPDATE stages SET status=?, seconds=?, error=? WHERE audit_id=? AND name=? AND pass_no=?",
                   (result.status, result.seconds, result.error, audit_id, stage, pass_no))
    return result.status


@DBOS.step(name="finish")
def finish(audit_id: str, failed_at: str) -> str:
    """Save the result. Safe to run twice: a finished audit is left alone."""
    if store.row("SELECT status FROM audits WHERE id=?", audit_id)["status"] in ("done", "failed"):
        return "already saved"
    if failed_at:
        with store.open(write=True) as db:
            db.execute("UPDATE audits SET status='failed', error=? WHERE id=?", (f"The step '{failed_at}' failed. There is no decision.", audit_id))
        return "failed"
    folder = runs / audit_id
    results = results_of(folder, "verify", 2 if file_for(folder, "verify", 2).exists() else 1)
    versions = {r["id"]: r["version"] for r in load(folder, "context").data["rules"]}
    tips, data = load(folder, "tips").data, load(folder, "report").data
    with store.open(write=True) as db:
        rows = [(f"{audit_id}:{r.rule_id}", audit_id, "rule", r.rule_id, versions[r.rule_id], r.model_dump_json()) for r in results]
        rows += [(f"{audit_id}:tip:{n}", audit_id, "tip", None, None, dump(t)) for n, t in enumerate(tips.get("tips", []))]
        rows += [(f"{audit_id}:good:{n}", audit_id, "good", None, None, dump({"text": t})) for n, t in enumerate(data["good"])]
        db.executemany("INSERT INTO results VALUES (?,?,?,?,?,?)", rows)
        save_decision(db, audit_id, data["decision"])
        db.execute("UPDATE audits SET status='done', report_json=? WHERE id=?", (dump(data), audit_id))
    link_drafts(audit_id)
    return "done"


@DBOS.workflow(name="audit", max_recovery_attempts=JOBS["max_recovery_attempts"])
def audit(audit_id: str) -> str:
    for n, (stage, _) in enumerate(run.STEPS):
        status = one_stage(audit_id, n)
        if status == "halted":
            return "halted"                   # Resume starts a new workflow, so other videos can be checked in the meantime
        if status == "failed" and stage in run.MUST_WORK:
            return finish(audit_id, stage)
    return finish(audit_id, "")


def save_decision(db, audit_id: str, decision: dict, signed_by: str | None = None) -> None:
    counts = {k: v for k, v in decision.items() if k != "decision"}
    db.execute("INSERT INTO decisions (audit_id,decision,counts_json,signed_by,created_at) VALUES (?,?,?,?,?)",
               (audit_id, decision["decision"], dump(counts), signed_by, now()))


def with_reviews(audit_id: str) -> list[CheckResult]:
    """The saved results, with the newest answer of a person on each."""
    out = []
    for r in store.rows("SELECT id, result_json, (SELECT answer FROM reviews WHERE result_id=results.id ORDER BY id DESC LIMIT 1) AS answer "
                        "FROM results WHERE audit_id=? AND kind='rule' ORDER BY rowid", audit_id):
        result = CheckResult(**json.loads(r["result_json"]))
        result.review = r["answer"]
        out.append(result)
    return out


def link_drafts(audit_id: str) -> None:
    """Save what happened to each old problem. If the two drafts cannot be compared, nothing is 'fixed'."""
    from audit import compare
    from audit.decide import settle
    from audit.words import say
    old_id = store.row("SELECT previous_audit_id FROM audits WHERE id=?", audit_id)["previous_audit_id"]
    if not old_id:
        return
    old, new = with_reviews(old_id), with_reviews(audit_id)
    notes = {r["rule_id"]: r for r in store.rows("SELECT r.rule_id, v.person, v.reason FROM reviews v JOIN results r ON r.id=v.result_id WHERE r.audit_id=? ORDER BY v.id", audit_id)}
    try:
        with linking:
            links, same = compare.rows(runs / old_id, old, runs / audit_id, new, notes)
    except Exception as problem:
        print("could not compare the drafts:", repr(problem), flush=True)
        have, same = {r.rule_id for r in new}, False
        links = [{"rule_id": r.rule_id, "status": "cannot_check", "reason": say("compare.failed"), "old": {"quote": r.quote, "start": r.start, "state": settle(r), "result": r.result},
                  "new": {"quote": ""} if r.rule_id in have else {}, "place": {"start": None, "line": ""}} for r in old if settle(r) != "ok"]
    with store.open(write=True) as db:
        db.execute("DELETE FROM draft_links WHERE new_audit_id=?", (audit_id,))
        db.executemany("INSERT INTO draft_links (new_audit_id,old_result_id,new_result_id,status,proof_json,created_at) VALUES (?,?,?,?,?,?)",
                       [(audit_id, f"{old_id}:{x['rule_id']}" if x["old"] else None, f"{audit_id}:{x['rule_id']}" if x["new"] else None,
                         x["status"], dump({**x, "same_video": same}), now()) for x in links])


def decide_again(audit_id: str) -> dict:
    """After a review: a new decision row, a new report and a new creator message."""
    from audit.decide import decide
    results = with_reviews(audit_id)
    decision = decide(results)
    folder = runs / audit_id
    data = json.loads(json.dumps(collect(folder, results, decision), default=str))
    page = html(data)
    with store.open(write=True) as db:
        save_decision(db, audit_id, decision)
        db.execute("UPDATE audits SET report_json=? WHERE id=?", (dump(data), audit_id))
    (folder / "report.html").write_text(page, encoding="utf-8")
    link_drafts(audit_id)
    for a in store.rows("SELECT a.id FROM audits a JOIN videos v ON v.id=a.video_id WHERE a.previous_audit_id=? AND a.status='done' AND v.deleted_at IS NULL", audit_id):
        link_drafts(a["id"])                  # the answer about the old draft changes the comparison too
    return decision


# ---- Pause, Resume, Stop
def control(audit_id: str) -> str:
    return (store.row("SELECT state FROM controls WHERE audit_id=?", audit_id) or {"state": "go"})["state"]


def workflow_of(audit_id: str) -> str:
    return (store.row("SELECT workflow_id FROM controls WHERE audit_id=?", audit_id) or {"workflow_id": audit_id})["workflow_id"]


def halted(audit_id: str) -> bool:
    return control(audit_id) != "go"


def set_control(audit_id: str, state: str, workflow: str, only_from: str | None = None) -> bool:
    """False: the audit ended in the meantime, or another click was first."""
    with store.open(write=True) as db:
        now_is = db.execute("SELECT state FROM controls WHERE audit_id=?", (audit_id,)).fetchone()
        if not db.execute("SELECT 1 FROM audits WHERE id=? AND status IN ('waiting','running')", (audit_id,)).fetchone() \
                or only_from and (now_is["state"] if now_is else "go") != only_from:
            return False
        db.execute("INSERT OR REPLACE INTO controls (audit_id,state,workflow_id,changed_at) VALUES (?,?,?,?)", (audit_id, state, workflow, now()))
        if state == "stopped":
            db.execute("UPDATE audits SET status='failed', error=? WHERE id=?", (STOPPED, audit_id))
    return True


def pause(audit_id: str) -> bool:
    return set_control(audit_id, "paused", workflow_of(audit_id), only_from="go")


def stop_audit(audit_id: str) -> bool:
    return set_control(audit_id, "stopped", workflow_of(audit_id))


def resume(audit_id: str) -> bool:
    if not set_control(audit_id, "go", f"{audit_id}-{uuid.uuid4().hex[:6]}", only_from="paused"):
        return False
    enqueue(audit_id)
    return True


def enqueue(audit_id: str) -> None:
    with SetWorkflowID(workflow_of(audit_id)):            # the same ID can never run twice
        DBOS.enqueue_workflow(QUEUE, audit, audit_id)


def check_stuck(audit_id: str) -> None:
    """Never show 'running' for an audit that nobody will continue."""
    if halted(audit_id):
        return                                # paused: Resume continues it, also after a restart
    state = DBOS.get_workflow_status(workflow_of(audit_id))
    if state is None:
        return
    new = {"ERROR": "failed", "MAX_RECOVERY_ATTEMPTS_EXCEEDED": "stuck", "CANCELLED": "stuck"}.get(state.status)
    if state.status in ("PENDING", "ENQUEUED") and state.app_version not in (None, JOBS["application_version"]):
        new = "stuck"                         # the program changed while this audit was open
    if new:
        why = "This audit stopped and will not continue. Use 'Run again'."
        with store.open(write=True) as db:
            db.execute("UPDATE audits SET status=?, error=? WHERE id=? AND status IN ('waiting','running')", (new, why, audit_id))


def start(app_store: Store, run_folder: Path) -> None:
    global store, runs
    store, runs = app_store, Path(run_folder)
    child.halted = lambda folder: halted(Path(folder).name)
    DBOS(config=DBOSConfig(name="brand-video-audit", application_version=JOBS["application_version"], run_admin_server=False,
                           system_database_url=f"sqlite:///{(store.path.parent / 'dbos.sqlite3').as_posix()}", log_level="WARNING"))
    DBOS.launch()
    DBOS.register_queue(QUEUE, global_concurrency=JOBS["audits_at_once"], worker_concurrency=JOBS["audits_at_once"], on_conflict="always_update")
    for a in store.rows("SELECT id FROM audits WHERE status IN ('waiting','running') ORDER BY created_at"):
        if not halted(a["id"]) and DBOS.get_workflow_status(workflow_of(a["id"])) is None:
            enqueue(a["id"])                  # saved, but the PC stopped before it joined the queue


def stop() -> None:
    DBOS.destroy()
