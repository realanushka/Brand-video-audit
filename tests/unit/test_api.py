# tests/unit/test_api.py (Phase 7; invented data; no AI model)
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).parent))
import fake_engine
from api import jobs, main
from api.db import Store
from api.seed import seed

FORM = {"state": "draft", "speech_languages": ["en"], "text_languages": ["en"], "platform": "instagram", "country": "IN", "deal": "paid", "boosted": False}
V = "/api/v1"
ME = {"person": "Tester", "reason": "I looked"}


def film(path, colour):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=180x320:d=1:r=10", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path.read_bytes()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    patch, base = pytest.MonkeyPatch(), tmp_path_factory.mktemp("api")
    fake_engine.install(patch.setattr)
    patch.setattr(main, "ollama_models", lambda: {})
    with TestClient(main.create_app(base / "data", base / "runs")) as web:
        web.base, web.patch, web.count = base, patch, 0
        yield web
    patch.undo()


def upload(web, colour="red", name="v.mp4", form=FORM, video=None, files=(), **more):
    clip = web.base / f"{colour}.mp4"
    data = video if video is not None else (clip.read_bytes() if clip.exists() else film(clip, colour))
    return web.post(f"{V}/audits", data={"brand": "atog", "form": json.dumps(form), **more}, files=[("video", (name, data)), *files])


def wait(web, audit_id):
    for _ in range(300):
        a = web.get(f"{V}/audits/{audit_id}").json()
        if a["status"] not in ("waiting", "running"):
            return a
        time.sleep(0.1)
    raise AssertionError(a)


def finished(web, colour, **more):
    a = wait(web, upload(web, colour, **more).json()["audit_id"])
    assert a["status"] == "done", a
    return a


def test_seed_is_exact_and_adds_nothing_twice(world, tmp_path):
    from audit.brands import load_brand
    store = Store(tmp_path / "a.sqlite3")
    assert seed(store)["brands"] == 3 and not any(seed(store).values())
    for name in ("atog", "moi_soi", "tanishq"):
        assert store.brand(name) == load_brand(name)


def test_upload_report_message_and_files(world):
    first = upload(world, "red")
    assert first.status_code == 202
    a = wait(world, first.json()["audit_id"])
    assert a["steps_done"] == a["steps_total"] == len(a["steps"]) and a["decision"]["decision"]
    report = world.get(f"{V}/audits/{a['id']}/report").json()
    assert report["input"]["original_name"] == "v.mp4" and len(report["results"]) == a["decision"]["checks_total"]
    assert len(report["areas"]) == 9 and all(p["why"] and p["done"] for x in report["areas"] for p in x["points"])
    assert "ATOG" in world.get(f"{V}/audits/{a['id']}/creator-message").text
    assert "Hello, this ring" in world.get(f"{V}/audits/{a['id']}/subtitles").text
    page = world.get(f"{V}/audits/{a['id']}/media/report.html")
    assert "text/html" in page.headers["content-type"] and world.get(f"{V}/audits/{a['id']}/media/frames/0000.jpg").content == b"picture"
    part = world.get(f"{V}/audits/{a['id']}/media/video.mp4", headers={"Range": "bytes=0-9"})
    assert part.status_code == 206 and len(part.content) == 10


def test_same_input_gives_the_saved_result_and_run_again_makes_a_new_one(world):
    a = finished(world, "red")
    again = upload(world, "red")
    assert again.status_code == 200 and again.json() == {"audit_id": a["id"], "saved_result": True}
    assert upload(world, "red", form={**FORM, "country": "US"}).json()["audit_id"] != a["id"]
    new = world.post(f"{V}/audits/{a['id']}/run-again").json()["audit_id"]
    assert new != a["id"] and wait(world, new)["status"] == "done"


def test_a_broken_audit_is_never_the_saved_result(world):
    fake_engine.install(world.patch.setattr, fail=("speech",))          # a reader fails: the audit goes on
    part = finished(world, "green")
    assert next(s for s in part["steps"] if s["name"] == "speech")["status"] == "failed"
    fake_engine.install(world.patch.setattr, fail=("timeline",))        # a needed stage fails: no decision
    bad = wait(world, upload(world, "blue").json()["audit_id"])
    fake_engine.install(world.patch.setattr)
    assert bad["status"] == "failed" and "timeline" in bad["error"] and bad["decision"] is None
    assert world.get(f"{V}/audits/{bad['id']}/report").status_code == 409
    for colour, old in (("green", part), ("blue", bad)):
        new = upload(world, colour).json()
        assert new["saved_result"] is False and new["audit_id"] != old["id"]
        wait(world, new["audit_id"])


def test_wrong_files_and_ids_are_refused(world):
    count = len(world.get(f"{V}/audits").json())
    assert upload(world, video=b"not a video").status_code == 400
    assert upload(world, name="v.exe").status_code == 400
    assert upload(world, video=b"").status_code in (400, 422)
    assert upload(world, form={**FORM, "platfrom": "x"}).status_code == 422
    assert upload(world, form={**FORM, "proof_files": ["C:/Windows/win.ini"]}).status_code == 422
    assert upload(world, brand="nobody").status_code == 404 and upload(world, brief="nothing").status_code == 404
    assert upload(world, files=[("music_files", ("page.html", b"<script>"))]).status_code == 400
    assert len(world.get(f"{V}/audits").json()) == count
    assert len(list((world.base / "data" / "videos").iterdir())) == len({r["file_path"] for r in jobs.store.rows("SELECT file_path FROM videos")})
    a = world.get(f"{V}/audits").json()[0]["id"]
    for name in ("input.json", "pack.json", "../../data/app.sqlite3", "..%2F..%2Fdata%2Fapp.sqlite3", "frames/../input.json", "C:/Windows/win.ini"):
        assert world.get(f"{V}/audits/{a}/media/{name}").status_code == 404, name
    assert world.get(f"{V}/audits/..%2Fx/report").status_code == 404 and world.get(f"{V}/audits/none").status_code == 404


def test_other_websites_cannot_use_the_api(world):
    for header in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}, {"X-Forwarded-Host": "evil.example:3000"}):
        assert world.get(f"{V}/brands", headers=header).status_code == 403
    assert world.get(f"{V}/brands", headers={"Host": "evil.example"}).status_code == 400
    assert world.get(f"{V}/brands", headers={"Origin": "http://localhost:3000"}).status_code == 200


def test_reviews_make_a_new_decision_and_sign_off_waits(world):
    a = finished(world, "white")
    url = f"{V}/audits/{a['id']}"
    ids = [r["rule_id"] for r in world.get(f"{url}/report").json()["results"]]
    assert world.post(f"{url}/sign-off", json={"person": "Tester", "watched": True}).status_code == 409
    assert world.post(f"{url}/reviews", json={"rule_ids": ids, "answer": "no_problem", "person": "T", "reason": " "}).status_code == 422
    assert world.post(f"{url}/reviews", json={"rule_ids": ["made-up"], "answer": "problem", **ME}).status_code == 404
    bad = world.post(f"{url}/reviews", json={"rule_ids": ["atog-no-medical"], "answer": "problem", **ME}).json()
    assert bad["decision"] == "Changes needed" and "atog-no-medical" in bad["creator_may_see"]
    good = world.post(f"{url}/reviews", json={"rule_ids": ids, "answer": "no_problem", **ME}).json()
    assert good["decision"] == "Ready for your sign-off" and good["waiting"] == 0
    report = world.get(f"{url}/report").json()
    assert report["decision"]["decision"] == good["decision"] and len(report["reviews"]) == len(ids) + 1
    assert "still checking" not in report["message"]
    assert world.post(f"{url}/sign-off", json={"person": "Tester"}).status_code == 422         # not watched
    assert world.post(f"{url}/sign-off", json={"person": "Tester", "watched": True}).status_code == 201
    assert world.post(f"{url}/sign-off", json={"person": "Tester", "watched": True}).status_code == 409
    assert world.get(url).json()["decision"]["signed_by"] == "Tester"
    world.post(f"{url}/reviews", json={"rule_ids": ids[:1], "answer": "problem", **ME})      # a later review removes the signature
    assert world.get(url).json()["decision"]["signed_by"] is None
    assert len(jobs.store.rows("SELECT id FROM decisions WHERE audit_id=?", a["id"])) == 5
    with pytest.raises(sqlite3.IntegrityError), jobs.store.open(write=True) as db:
        db.execute("UPDATE decisions SET decision='x'")


def test_a_changed_fact_marks_old_audits(world):
    a = finished(world, "gray")
    fact = {"key": "never_say", "value": ["cheap"], "trust": "client", "source": "invented email", "person": "Tester"}
    assert world.post(f"{V}/brands/atog/facts", json={**fact, "value": []}).status_code == 422
    saved = world.post(f"{V}/brands/atog/facts", json=fact)
    assert saved.status_code == 201 and saved.json()["version"] == 2 and saved.json()["note"]
    assert world.get(f"{V}/brands/atog").json()["never_say"] == "cheap"
    assert world.get(f"{V}/audits/{a['id']}").json()["recheck_needed"]
    assert upload(world, "gray").json()["saved_result"] is False
    assert not [x for x in world.get(f"{V}/audits").json() if x["brand_id"] != "atog" and x["recheck_needed"]]


def test_a_new_rule_is_used_and_law_rules_are_safe(world):
    rule = {"id": "atog-cheap", "area": "brief", "check": "banned_word", "words": ["lovely"], "brand": "atog", "source": "invented", "status": "confirmed"}
    assert world.post(f"{V}/brands/atog/rules", json=rule).status_code == 201
    a = finished(world, "black")
    assert "atog-cheap" in [r["rule_id"] for r in world.get(f"{V}/audits/{a['id']}/report").json()["results"]]
    assert world.post(f"{V}/brands/atog/rules", json={**rule, "id": "in-asci-label"}).status_code == 409
    assert world.post(f"{V}/brands/atog/rules", json={**rule, "brand": "all"}).status_code == 422
    assert world.post(f"{V}/brands/tanishq/rules", json={**rule, "brand": "tanishq"}).status_code == 409


def test_brand_files_questions_and_briefs(world):
    import cv2
    import numpy as np
    photo = cv2.imencode(".png", np.zeros((20, 20, 3), np.uint8))[1].tobytes()
    url = f"{V}/brands/atog"
    assert world.post(f"{url}/files", data={"kind": "product_photo", "product": "Halo"}, files={"file": ("a.png", photo)}).status_code == 201
    assert world.post(f"{url}/files", data={"kind": "product_photo", "product": "Halo"}, files={"file": ("a.png", b"no")}).status_code == 400
    assert world.post(f"{url}/files", data={"kind": "product_photo"}, files={"file": ("a.png", photo)}).status_code == 422
    a = finished(world, "pink", form={**FORM, "product": "Halo"}, files=[("music_files", ("licence.pdf", b"%PDF"))])
    assert len(list((world.base / "runs" / a["id"] / "brand_photos" / "atog" / "halo").iterdir())) == 1
    [proof] = world.get(f"{V}/audits/{a['id']}/report").json()["proof_files"]
    assert "attachment" in world.get(f"{V}/audits/{a['id']}/media/{proof}").headers["content-disposition"]
    q = world.get(url).json()["questions"][0]["id"]
    assert world.post(f"{url}/questions/{q}/answer", json={"answer": "Yes", "person": "Tester"}).status_code == 200
    assert world.post(f"{V}/brands/tanishq/questions/{q}/answer", json={"answer": "Yes", "person": "T"}).status_code == 404
    brief = {"id": "new_brief", "name": "New", "brand": "atog", "status": "live", "products": ["Halo"], "rules": [
        {"id": "new-code", "area": "brief", "check": "exact_code", "expected": "NEW10", "brand": "atog", "campaign": "new_brief", "source": "x"}]}
    assert [world.post(f"{url}/briefs", json=brief).json()["version"] for _ in range(2)] == [1, 2]
    assert world.post(f"{V}/brands/tanishq/briefs", json=brief).status_code == 422
    b = finished(world, "pink", brief="new_brief")
    assert "new-code" in [r["rule_id"] for r in world.get(f"{V}/audits/{b['id']}/report").json()["results"]]


def test_second_draft_is_compared(world):
    form = {**FORM, "caption": "Our ring", "music": {"track": "Test song"}}
    one = finished(world, "navy", form=form, files=[("music_files", ("licence.pdf", b"%PDF"))])
    url, film2 = f"{V}/audits/{one['id']}", film(world.base / "teal.mp4", "teal")
    def draft(name="draft 2.mp4", video=film2, **data):
        return world.post(f"{url}/drafts", data=data, files=[("video", (name, video))])
    assert world.get(f"{url}/compare").status_code == 404 and one["draft_number"] == 1
    same = draft("v.mp4", (world.base / "navy.mp4").read_bytes())
    assert same.status_code == 409 and "same file" in same.json()["detail"]
    assert world.post(f"{V}/audits/none/drafts", files=[("video", ("a.mp4", film2))]).status_code == 404
    first = draft()
    assert first.status_code == 202 and first.json()["audit_id"] == draft().json()["audit_id"]       # a second click makes no second audit
    two = wait(world, first.json()["audit_id"])
    assert (two["previous_audit_id"], two["draft_number"], two["brief_id"]) == (one["id"], 2, one["brief_id"])
    assert world.get(url).json()["next_drafts"][0]["id"] == two["id"]
    report = world.get(f"{V}/audits/{two['id']}/report").json()
    assert report["form"]["caption"] == "Our ring" and len(report["proof_files"]) == 1               # the answers and proof files stay
    seen = world.get(f"{V}/audits/{two['id']}/compare").json()
    by = {x["rule_id"]: x for x in seen["links"]}
    assert by["atog-no-cure"]["old"]["quote"] == "cures" and by["atog-no-cure"]["status"] == "cannot_check"      # one speech reader is not enough
    assert by["atog-atria-not-vibrating"]["status"] == "new" and sum(seen["counts"].values()) == len(seen["links"])
    assert seen["old"]["number"] == 1 and any("cures" in x["text"] for x in seen["old"]["lines"]) and not seen["same_video"]
    saved = jobs.store.rows("SELECT status, old_result_id FROM draft_links WHERE new_audit_id=?", two["id"])
    assert len(saved) == len(by) and all((x["old_result_id"] is None) == (x["status"] == "new") or x["status"] == "new" for x in saved)
    say = lambda audit, answer, rule="atog-no-cure": world.post(f"{V}/audits/{audit}/reviews", json={"rule_ids": [rule], "answer": answer, **ME})
    status = lambda: {x["rule_id"]: x["status"] for x in world.get(f"{V}/audits/{two['id']}/compare").json()["links"]}
    assert say(two["id"], "no_problem").status_code == 201 and status()["atog-no-cure"] == "fixed"
    say(two["id"], "problem")
    assert status()["atog-no-cure"] == "still_open"
    say(two["id"], "no_problem")
    say(one["id"], "no_problem")                       # the old problem was no problem at all
    assert "atog-no-cure" not in status()
    say(one["id"], "problem")
    assert status()["atog-no-cure"] == "fixed"
    again = wait(world, world.post(f"{V}/audits/{two['id']}/run-again").json()["audit_id"])
    assert again["previous_audit_id"] == one["id"] and again["draft_number"] == 2
    three = wait(world, world.post(f"{V}/audits/{two['id']}/drafts", files=[("video", ("v.mp4", (world.base / "navy.mp4").read_bytes()))]).json()["audit_id"])
    assert three["draft_number"] == 3 and three["previous_audit_id"] == two["id"]
    world.patch.setattr("audit.compare.look", lambda *a: 1 / 0)                                      # a crash in the comparison: nothing is fixed
    bad = wait(world, world.post(f"{V}/audits/{again['id']}/run-again").json()["audit_id"])
    links = world.get(f"{V}/audits/{bad['id']}/compare").json()["links"]
    assert bad["status"] == "done" and links and {x["status"] for x in links} == {"cannot_check"}
    world.delete(f"{V}/videos/{one['video_id']}")
    assert draft().status_code == 409
    old = world.get(f"{V}/audits/{two['id']}/compare")
    assert old.status_code == 200 and old.json()["old"]["video_deleted"]


def test_delete_keeps_the_decision_but_no_media(world):
    a = finished(world, "yellow")
    assert a["video_deleted"] is False and world.get(f"{V}/audits/{a['id']}/media/video.mp4").headers["cache-control"] == "no-store"
    done = world.delete(f"{V}/videos/{a['video_id']}")
    assert done.status_code == 200 and a["id"] in done.json()["audits"]
    assert not (world.base / "runs" / a["id"]).exists() and world.get(f"{V}/audits/{a['id']}/media/video.mp4").status_code == 404
    assert world.get(f"{V}/audits/{a['id']}").json()["video_deleted"] is True
    assert world.get(f"{V}/audits/{a['id']}/report").status_code == 200 and world.get(f"{V}/audits/{a['id']}").json()["decision"]
    assert world.post(f"{V}/audits/{a['id']}/run-again").status_code == 409
    assert world.post(f"{V}/audits/{a['id']}/reviews", json={"rule_ids": ["atog-no-medical"], "answer": "problem", **ME}).status_code == 409
    assert upload(world, "yellow").json()["saved_result"] is False
    assert world.delete(f"{V}/videos/none").status_code == 404


def test_one_at_a_time_and_no_delete_while_running(world):
    fake_engine.install(world.patch.setattr, slow=0.08)
    one, two = upload(world, "orange").json()["audit_id"], upload(world, "purple").json()["audit_id"]
    assert upload(world, "purple").json() == {"audit_id": two, "saved_result": False}      # a second click makes no second audit
    video = world.get(f"{V}/audits/{two}").json()["video_id"]
    assert world.delete(f"{V}/videos/{video}").status_code == 409
    most = 0
    for _ in range(200):
        states = [x["status"] for x in world.get(f"{V}/audits").json() if x["id"] in (one, two)]
        most = max(most, states.count("running"))
        if set(states) == {"done"}:
            break
        time.sleep(0.05)
    fake_engine.install(world.patch.setattr)
    assert most == 1 and set(states) == {"done"}


@pytest.mark.parametrize("state, version, shown", [("MAX_RECOVERY_ATTEMPTS_EXCEEDED", None, "stuck"), ("PENDING", "old-version", "stuck"),
                                                    ("ERROR", None, "failed"), ("PENDING", None, "running")])
def test_an_audit_nobody_continues_is_never_shown_as_running(world, state, version, shown):
    from types import SimpleNamespace as N
    a = finished(world, "cyan")
    with jobs.store.open(write=True) as db:
        db.execute("UPDATE audits SET status='running', error=NULL WHERE id=?", (a["id"],))
    old = jobs.DBOS.get_workflow_status
    world.patch.setattr(jobs.DBOS, "get_workflow_status", lambda *x: N(status=state, app_version=version))
    seen = world.get(f"{V}/audits/{a['id']}").json()
    world.patch.setattr(jobs.DBOS, "get_workflow_status", old)
    with jobs.store.open(write=True) as db:
        db.execute("UPDATE audits SET status='done' WHERE id=?", (a["id"],))
    assert seen["status"] == shown and (shown == "running" or "Run again" in seen["error"])


def reach(web, audit_id, done):
    for _ in range(300):
        a = web.get(f"{V}/audits/{audit_id}").json()
        if a["steps_done"] >= done:
            return a
        time.sleep(0.02)
    raise AssertionError(a)


def test_pause_resume_and_stop(world):
    fake_engine.install(world.patch.setattr, slow=0.15)
    ran, real = [], jobs.run.run_stage
    world.patch.setattr(jobs.run, "run_stage", lambda stage, folder, limit, pass_no=1: (ran.append((Path(folder).name, stage, pass_no)), real(stage, folder, limit, pass_no))[1])
    try:
        one = upload(world, "teal").json()["audit_id"]
        reach(world, one, 3)
        assert world.post(f"{V}/audits/{one}/control/pause").json()["control"] == "paused" and world.post(f"{V}/audits/{one}/control/pause").status_code == 409
        two = upload(world, "navy").json()["audit_id"]
        assert wait(world, two)["status"] == "done"                  # a paused check does not block other videos
        a = world.get(f"{V}/audits/{one}").json()
        assert a["control"] == "paused" and a["status"] == "running" and 3 <= a["steps_done"] < a["steps_total"]
        assert next(x for x in world.get(f"{V}/audits").json() if x["id"] == one)["control"] == "paused"
        assert world.delete(f"{V}/videos/{a['video_id']}").status_code == 409
        assert world.post(f"{V}/audits/{one}/control/resume").json()["control"] == "go" and world.post(f"{V}/audits/{one}/control/resume").status_code == 409
        a = wait(world, one)
        mine = [x for x in ran if x[0] == one]
        assert a["status"] == "done" and a["decision"] and len(mine) == len(set(mine)) == a["steps_total"]        # no finished step ran twice
        assert world.post(f"{V}/audits/{one}/control/stop").status_code == 409                                            # a finished result cannot be stopped

        three = upload(world, "maroon").json()["audit_id"]
        reach(world, three, 2)
        assert world.post(f"{V}/audits/{three}/control/stop").json()["control"] == "stopped"
        a = world.get(f"{V}/audits/{three}").json()
        assert a["status"] == "failed" and a["error"] == jobs.STOPPED and not a["decision"]
        assert world.post(f"{V}/audits/{three}/control/resume").status_code == 409
        again = world.post(f"{V}/audits/{three}/run-again").json()["audit_id"]
        assert wait(world, again)["status"] == "done" and world.get(f"{V}/audits/{three}").json()["status"] == "failed"
        assert world.post(f"{V}/audits/{three}/control/explode").status_code == 422 and world.post(f"{V}/audits/none/control/stop").status_code == 404
    finally:
        fake_engine.install(world.patch.setattr)
