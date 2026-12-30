# api/main.py
"""The door between the website and the engine. It listens on this PC only.

    python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
"""
import hashlib
import json
import os
import re
import shutil
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.parse import urlparse
from fastapi import APIRouter, FastAPI, File, HTTPException, Request
from fastapi import Form as Field_
from fastapi import UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from pydantic import Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from audit import gemini, run
from audit.brands import Brief, Fact, rules_for
from audit.cache import cache_key, reusable
from audit.decide import settle
from audit.models import Form, Rule, Strict
from audit.prepare import probe
from audit.product import KINDS, folder_name, picture
from audit.settings import ROOT, SETTINGS
from api import jobs
from api.db import Store, add_brief, add_fact, add_rule, dump, mark_recheck, now
from api.questions import add_questions
from api.seed import seed
from api.uploads import DOCUMENTS, PROOF, BadFile, keep

LOCAL = ["127.0.0.1", "localhost"]
KIND_FILES = {"product_photo": KINDS, "logo": KINDS, "claim_proof": PROOF, "music_licence": PROOF, "consent": PROOF, "brand_document": DOCUMENTS}
SMALL_MB = 25


class FactIn(Strict):
    key: str = Field(min_length=1, max_length=80)
    value: Any = None
    state: Literal["provided", "not_provided", "confirmed_none", "not_applicable"] = "provided"
    trust: Literal["client", "person"] = "person"
    product: str = "all"
    source: str = Field(min_length=1)
    use: Literal["yes", "no", "check"] = "yes"
    note: str = ""
    person: str = Field(min_length=1)


class AnswerIn(Strict):
    answer: str = Field(min_length=1)
    person: str = Field(min_length=1)


class ReviewIn(Strict):
    rule_ids: list[str] = Field(min_length=1)
    answer: Literal["problem", "no_problem"]
    reason: str = Field(min_length=1)
    person: str = Field(min_length=1)


class SignIn(Strict):
    person: str = Field(min_length=1)
    watched: bool = False                     # "I watched the whole video with sound"


def refuse(code: int, text: str):
    raise HTTPException(code, text)


def filled(*texts: str) -> None:
    if not all(t.strip() for t in texts):
        refuse(422, "A name and a reason cannot be empty.")


@lru_cache
def _file_print(path: str, size: int, changed: int) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prints(*patterns: str) -> dict:
    out = {}
    for pattern in patterns:
        for p in sorted(ROOT.glob(pattern)):
            if p.is_file():
                s = p.stat()
                out[p.relative_to(ROOT).as_posix()] = _file_print(str(p), s.st_size, s.st_mtime_ns)
    return out


def ollama_models() -> dict:
    from audit.ollama_client import client
    try:
        return {m.model: m.digest for m in client().list().models}
    except Exception:
        return {}


def model_prints() -> dict:
    wanted = (SETTINGS["models"]["scene"], SETTINGS["models"]["judge"])
    have = ollama_models()
    return {**{m: have.get(m, "not known: Ollama was not running") for m in wanted}, **prints("models/**/*.onnx"),
            "packages": prints("requirements.lock"), **{k: SETTINGS["models"][k] for k in ("speech_en", "text_detect", "text_read_en")}}


class Service:
    """The work behind the addresses. One place for all rules about what may be saved."""

    def __init__(self, data: Path, runs: Path):
        self.data, self.runs = Path(data), Path(runs)
        self.store = Store(self.data / "app.sqlite3")
        self.files, self.videos = self.data / "files", self.data / "videos"

    def brand(self, brand_id: str):
        return self.store.brand(brand_id) or refuse(404, "There is no such brand.")

    def audit(self, audit_id: str) -> dict:
        a = self.store.row("SELECT * FROM audits WHERE id=?", audit_id) or refuse(404, "There is no such audit.")
        if a["status"] in ("waiting", "running"):
            jobs.check_stuck(audit_id)
            a = self.store.row("SELECT * FROM audits WHERE id=?", audit_id)
        return a

    def finished(self, audit_id: str) -> dict:
        a = self.audit(audit_id)
        if a["status"] != "done":
            refuse(409, f"There is no report: this audit is {a['status']}. {a['error'] or ''}".strip())
        return a

    def folder(self, audit_id: str) -> Path:
        """Only for IDs that are in the database, so nobody can point at another folder."""
        self.audit(audit_id)
        return self.runs / audit_id

    def save_video(self, upload) -> dict:
        saved = keep(upload, self.videos, {f".{t}" for t in SETTINGS["upload"]["types"]}, SETTINGS["upload"]["max_mb"])
        same = self.store.row("SELECT * FROM videos WHERE sha256=? AND deleted_at IS NULL", saved["sha256"])
        if same and (self.videos / same["file_path"]).is_file():
            saved["path"].unlink()
            return same
        try:
            facts = probe(saved["path"])
        except ValueError as problem:
            saved["path"].unlink(missing_ok=True)
            raise BadFile(str(problem))
        except Exception:
            saved["path"].unlink(missing_ok=True)
            raise BadFile("This file is not a video that the tool can read.")
        days = SETTINGS["keep"]["delete_videos_after_days"]
        until = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds") if days else None
        with self.store.open(write=True) as db:
            db.execute("INSERT INTO videos (id,file_path,original_name,sha256,seconds,has_sound,delete_after,created_at) VALUES (?,?,?,?,?,?,?,?)",
                       (saved["id"], saved["path"].name, saved["name"], saved["sha256"], facts["seconds"], facts["has_sound"], until, now()))
        return self.store.row("SELECT * FROM videos WHERE id=?", saved["id"])

    def new_audit(self, video: dict, brand_id: str, brief_id: str | None, form: Form, proofs: list[dict], again: bool, previous: str | None = None) -> tuple[str, bool]:
        """Returns (audit id, is it an old saved result?). proofs: kind, path, name, sha256. previous: the audit of the draft before this one."""
        brand, today = self.brand(brand_id), date.today()
        found = (self.store.brief(brief_id) or refuse(404, "There is no such brief.")) if brief_id else (None, None)
        brief, brief_version = found
        common = self.store.common_rules()
        used, _ = rules_for(brand, brief, form, today, common=common)
        wanted = {folder_name(form.product), "logo"} if form.product != "unknown" else {"logo"}
        photos = [f for f in self.store.rows("SELECT * FROM files WHERE brand_id=? AND kind IN ('product_photo','logo') AND deleted_at IS NULL", brand_id)
                  if (("logo" if f["kind"] == "logo" else folder_name(f["product"] or "")) in wanted) and not (f["valid_until"] and f["valid_until"] < today.isoformat())]
        models = model_prints()
        again_about = sorted(r.rule_id for r in jobs.with_reviews(previous) if settle(r) == "proven") if previous else []   # "nothing found" is not enough for these
        key = cache_key(
            video_hash=video["sha256"], brand=brand_id, brief=[brief_id, brief_version], form=form.model_dump(mode="json", exclude={"proof_files"}),
            rules=[r.model_dump(mode="json") for r in used], facts=[f.model_dump() for f in brand.facts] + [q.id for q in brand.questions + (brief.questions if brief else [])],
            proof_hashes=sorted([p["kind"], p["sha256"]] for p in proofs) + sorted([f["kind"], f["product"], f["sha256"]] for f in photos), models=models,
            settings={**prints("settings.toml", "audit/*.py", "templates/**/*.toml"),
                      "today": today.isoformat() if form.music.dates else "", **({"ask_again": again_about} if again_about else {})})   # music dates are compared with today
        if not again:
            for old in self.store.rows("SELECT a.id FROM audits a JOIN videos v ON v.id=a.video_id WHERE a.cache_key=? AND (? IS NULL OR a.previous_audit_id=?) AND v.deleted_at IS NULL ORDER BY a.created_at DESC", key, previous, previous):
                a = self.audit(old["id"])
                marks = bool(self.store.row("SELECT 1 FROM rechecks WHERE audit_id=?", a["id"]))
                if a["status"] in ("waiting", "running") and not marks:
                    return a["id"], False     # the same check is already open
                if reusable(a["status"], [s["status"] for s in self.store.rows("SELECT status FROM stages WHERE audit_id=?", a["id"])], marks):
                    return a["id"], True
        audit_id = f"{datetime.now():%Y%m%d-%H%M%S}-{brand_id}-{uuid.uuid4().hex[:4]}"
        folder = self.runs / audit_id
        try:
            form = form.model_copy(update={"proof_files": [p["name"] for p in proofs if p["kind"] == "music_licence"]})
            run.make_folder(folder, self.videos / video["file_path"], video["original_name"], video["sha256"], brand_id, brief_id, form, today,
                            pack={"brand": brand.model_dump(mode="json"), "brief": brief.model_dump(mode="json") if brief else None,
                                  "common_rules": [r.model_dump(mode="json") for r in common]}, ask_again=again_about)
            for n, p in enumerate(proofs, 1):
                (folder / "proof").mkdir(exist_ok=True)
                shutil.copyfile(p["path"], folder / "proof" / f"{n}_{p['kind']}_{p['name']}")
            for f in photos:
                place = folder / "brand_photos" / brand_id / ("logo" if f["kind"] == "logo" else folder_name(f["product"]))
                place.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.files / f["file_path"], place / f["file_path"])
            with self.store.open(write=True) as db:
                db.execute("INSERT INTO audits (id,brand_id,video_id,brief_id,brief_version,previous_audit_id,form_json,versions_json,cache_key,status,created_at) "
                           "VALUES (?,?,?,?,?,?,?,?,?,'waiting',?)", (audit_id, brand_id, video["id"], brief_id, brief_version, previous, form.model_dump_json(),
                           dump({"models": models, "rules": {r.id: r.version for r in used}, "application": SETTINGS["jobs"]["application_version"]}), key, now()))
                for p in proofs:
                    db.execute("INSERT INTO files (id,brand_id,audit_id,kind,file_path,original_name,sha256,created_at) VALUES (?,?,?,?,?,?,?,?)",
                               (uuid.uuid4().hex, brand_id, audit_id, p["kind"], p["path"].name, p["name"], p["sha256"], now()))
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        jobs.enqueue(audit_id)
        return audit_id, False

    def draft_number(self, audit_id: str) -> int:
        number = 1
        while before := self.store.row("SELECT previous_audit_id FROM audits WHERE id=?", audit_id)["previous_audit_id"]:
            audit_id, number = before, number + 1
        return number

    def old_proofs(self, audit_id: str) -> list[dict]:
        return [{"kind": f["kind"], "path": self.files / f["file_path"], "name": f["original_name"], "sha256": f["sha256"]}
                for f in self.store.rows("SELECT * FROM files WHERE audit_id=? AND deleted_at IS NULL", audit_id)]

    def delete_video(self, video_id: str) -> dict:
        """The video, sound, pictures and logs go. The report text, reviews and decisions stay in the database."""
        video = self.store.row("SELECT * FROM videos WHERE id=?", video_id) or refuse(404, "There is no such video.")
        audits = self.store.rows("SELECT id FROM audits WHERE video_id=?", video_id)
        if any(self.audit(a["id"])["status"] in ("waiting", "running") for a in audits):
            refuse(409, "This video is being checked now. Stop the check first, or delete it after the audit is finished.")
        if any(a["id"] in jobs.working for a in audits):
            refuse(409, "The check is still closing. Try again in a few seconds.")
        for a in audits:
            if (self.runs / a["id"]).exists():
                shutil.rmtree(self.runs / a["id"])
        (self.videos / video["file_path"]).unlink(missing_ok=True)
        with self.store.open(write=True) as db:
            db.execute("UPDATE videos SET deleted_at=COALESCE(deleted_at,?) WHERE id=?", (now(), video_id))
        return {"deleted": video_id, "audits": [a["id"] for a in audits]}

    def delete_old_videos(self) -> None:
        for v in self.store.rows("SELECT id FROM videos WHERE deleted_at IS NULL AND delete_after IS NOT NULL AND delete_after<?", now()):
            try:
                self.delete_video(v["id"])
            except (HTTPException, OSError) as problem:
                print("could not delete an old video:", problem)


api = APIRouter(prefix="/api/v1")


def svc(request: Request) -> Service:
    return request.app.state.service


@api.get("/health")
def health(request: Request):
    s, have = svc(request), ollama_models()
    checks = {
        "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "ollama": bool(have),
        "qwen_models": all(SETTINGS["models"][k] in have for k in ("scene", "judge")),
        "model_files": all((ROOT / p).exists() for p in (SETTINGS["models"]["product_match"], SETTINGS["models"]["voice_score"], SETTINGS["models"]["music"] + "/model.int8.onnx")),
        "disk_space": shutil.disk_usage(s.data).free > 5 * 1024 ** 3, "brands": bool(s.store.row("SELECT 1 FROM brands"))}
    return {"ready": all(checks.values()), "checks": checks, "story_ai": SETTINGS["story"]["provider"], "gemini_key": bool(gemini.key()), "note": "" if checks["ollama"] else "Ollama is started by the first audit."}


# ---- brands
@api.get("/brands")
def brands(request: Request):
    return svc(request).store.rows("SELECT id, name FROM brands ORDER BY name")


@api.get("/brands/{brand_id}")
def brand(request: Request, brand_id: str):
    s = svc(request)
    b = s.brand(brand_id)
    return {**b.model_dump(mode="json"), "never_say": b.show("never_say"), "off_limits": b.show("off_limits"),
            "questions": s.store.rows("SELECT id, brief_id, question, why, holds_check, answer, answered_by FROM questions WHERE brand_id=? ORDER BY rowid", brand_id),
            "briefs": [{**x, "products": json.loads(x["products"])} for x in s.store.rows("SELECT id, MAX(version) AS version, json_extract(brief_json,'$.name') AS name, json_extract(brief_json,'$.status') AS status, json_extract(brief_json,'$.products') AS products "
                                   "FROM briefs WHERE brand_id=? GROUP BY id", brand_id)],
            "files": s.store.rows("SELECT id, kind, product, original_name, valid_until, created_at FROM files WHERE brand_id=? AND deleted_at IS NULL", brand_id)}


@api.post("/brands/{brand_id}/facts", status_code=201)
def new_fact(request: Request, brand_id: str, body: FactIn):
    s = svc(request)
    old = s.brand(brand_id)
    filled(body.person, body.source)
    fact = Fact(**body.model_dump(exclude={"person"}))
    old.model_validate({**old.model_dump(), "facts": [f.model_dump() for f in old.facts if (f.key, f.product) != (fact.key, fact.product)] + [fact.model_dump()]})
    with s.store.open(write=True) as db:
        version = add_fact(db, brand_id, fact, body.person)
        marked = mark_recheck(db, f"The brand fact '{fact.key}' changed.", brand_id)
    note = "The report shows this list. Add rules too, so that the tool also searches for these words." if fact.key == "never_say" and fact.value else ""
    return {"key": fact.key, "version": version, "audits_to_check_again": marked, "note": note}


@api.post("/brands/{brand_id}/rules", status_code=201)
def new_rule(request: Request, brand_id: str, rule: Rule):
    s = svc(request)
    s.brand(brand_id)
    if rule.brand != brand_id or rule.campaign != "all":
        refuse(422, "The rule must name this brand, and no campaign. Rules for a campaign belong in a brief.")
    with s.store.open(write=True) as db:
        owner = db.execute("SELECT brand_id FROM rules WHERE id=?", (rule.id,)).fetchone()
        inside = any(rule.id == r["id"] for b in db.execute("SELECT brief_json FROM briefs") for r in json.loads(b["brief_json"])["rules"])
        if inside or (owner and owner["brand_id"] != brand_id):
            refuse(409, "This rule id is already used by another brand, a brief or a law rule.")
        version = add_rule(db, rule, brand_id)
        marked = mark_recheck(db, f"The rule '{rule.id}' changed.", brand_id)
    return {"id": rule.id, "version": version, "audits_to_check_again": marked}


@api.post("/brands/{brand_id}/files", status_code=201)
def new_file(request: Request, brand_id: str, file: UploadFile = File(), kind: str = Field_(), product: str = Field_(""), valid_until: Optional[date] = Field_(None)):
    s = svc(request)
    s.brand(brand_id)
    if kind not in KIND_FILES:
        refuse(422, f"kind must be one of: {', '.join(KIND_FILES)}")
    if kind == "product_photo" and (not folder_name(product) or folder_name(product) == "logo"):
        refuse(422, "A product photo needs the product name.")
    saved = keep(file, s.files, KIND_FILES[kind], SMALL_MB)
    draft = None
    try:
        if kind in ("product_photo", "logo"):
            picture(saved["path"])            # refuses a file that is not a picture
        if kind == "brand_document":
            from audit.brand_import import read_file
            draft = {**read_file(saved["path"]), "file": saved["name"]}
    except Exception as problem:
        saved["path"].unlink(missing_ok=True)
        raise BadFile(f"{saved['name']}: the tool cannot open this file.") from problem
    with s.store.open(write=True) as db:
        db.execute("INSERT INTO files (id,brand_id,kind,product,file_path,original_name,sha256,valid_until,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                   (saved["id"], brand_id, kind, product or None, saved["path"].name, saved["name"], saved["sha256"], valid_until and valid_until.isoformat(), now()))
        marked = mark_recheck(db, f"A new file was added: {kind.replace('_', ' ')}.", brand_id) if kind != "brand_document" else 0
    return {"id": saved["id"], "name": saved["name"], "audits_to_check_again": marked, "draft": draft}


@api.post("/brands/{brand_id}/questions/{question_id}/answer")
def answer(request: Request, brand_id: str, question_id: str, body: AnswerIn):
    s = svc(request)
    filled(body.answer, body.person)
    with s.store.open(write=True) as db:
        if not db.execute("UPDATE questions SET answer=?, answered_by=? WHERE id=? AND brand_id=?", (body.answer, body.person, question_id, brand_id)).rowcount:
            refuse(404, "There is no such question for this brand.")
    return {"id": question_id, "note": "Saved. If the answer changes a fact or a rule, change that too."}


@api.post("/brands/{brand_id}/briefs", status_code=201)
def new_brief(request: Request, brand_id: str, brief: Brief):
    s = svc(request)
    b = s.brand(brand_id)
    if brief.brand != brand_id:
        refuse(422, "The brief belongs to another brand.")
    if not re.fullmatch(r"[a-z0-9_-]{1,80}", brief.id):
        refuse(422, "Use only small letters, numbers, - and _ in the brief id.")
    old = s.store.row("SELECT brand_id FROM briefs WHERE id=?", brief.id)
    if old and old["brand_id"] != brand_id:
        refuse(409, "This brief id is already used by another brand.")
    rules_for(b, brief, Form(state="draft", speech_languages=["en"], text_languages=["en"]), date.today(), common=s.store.common_rules())   # ids must fit together
    with s.store.open(write=True) as db:
        version = add_brief(db, brief)
        marked = mark_recheck(db, f"The brief '{brief.id}' changed.", brand_id, brief.id)
    return {"id": brief.id, "version": version, "audits_to_check_again": marked}


# ---- audits
@api.post("/audits", status_code=202)
def new_audit(request: Request, response: Response, video: UploadFile = File(), brand: str = Field_(), form: str = Field_(""), brief: str = Field_(""),
              music_files: list[UploadFile] = File([]), claim_files: list[UploadFile] = File([]), consent_files: list[UploadFile] = File([])):
    svc(request).brand(brand)
    answers = Form.model_validate_json(form) if form.strip() else Form(state="draft", speech_languages=["en"], text_languages=["en"])
    return start_audit(svc(request), response, video, brand, brief or None, answers, music_files, claim_files, consent_files)


def start_audit(s: Service, response: Response, video: UploadFile, brand: str, brief: str | None, answers: Form, music_files, claim_files, consent_files, previous: str | None = None) -> dict:
    if answers.proof_files:
        refuse(422, "Upload proof files. A path inside the form is not allowed.")
    kept = s.old_proofs(previous) if previous else []            # the files of the last draft still count
    proofs, given = [], [(k, f) for k, fs in (("music_licence", music_files), ("claim_proof", claim_files), ("consent", consent_files)) for f in fs]
    if len(given) > 20:
        refuse(422, "At most 20 proof files.")
    try:
        for kind, f in given:
            proofs.append({"kind": kind, **keep(f, s.files, PROOF, SMALL_MB)})
        film = s.save_video(video)
        if previous:
            a = s.audit(previous)
            same = Form.model_validate_json(a["form_json"]).model_dump(exclude={"proof_files", "outside_ok"}) == answers.model_dump(exclude={"proof_files", "outside_ok"})   # the yes for Google is asked again each time
            if film["id"] == a["video_id"] and same and not proofs:
                refuse(409, "This is the same file as the last draft, with the same answers. Choose the new video, or change an answer.")
        audit_id, saved = s.new_audit(film, brand, brief, answers, kept + proofs, again=False, previous=previous)
    except BaseException:
        for p in proofs:
            p["path"].unlink(missing_ok=True)
        raise
    in_use = {r["file_path"] for r in s.store.rows("SELECT file_path FROM files WHERE audit_id=?", audit_id)}
    for p in proofs:                          # an old result was given back, so these copies are not needed
        if p["path"].name not in in_use:
            p["path"].unlink(missing_ok=True)
    if saved:
        response.status_code = 200
    return {"audit_id": audit_id, "saved_result": saved}


@api.post("/audits/{audit_id}/drafts", status_code=202)
def next_draft(request: Request, response: Response, audit_id: str, video: UploadFile = File(), form: str = Field_(""),
               music_files: list[UploadFile] = File([]), claim_files: list[UploadFile] = File([]), consent_files: list[UploadFile] = File([])):
    """The corrected video. The brand and brief stay the same; an empty form means the same answers."""
    s = svc(request)
    a = s.finished(audit_id)
    if s.store.row("SELECT 1 FROM videos WHERE id=? AND deleted_at IS NOT NULL", a["video_id"]) or not (s.runs / audit_id / "timeline.json").is_file():
        refuse(409, "The first video was deleted, so there is nothing to compare with. Use 'Check a video'.")
    answers = Form.model_validate_json(form) if form.strip() else Form.model_validate_json(a["form_json"]).model_copy(update={"proof_files": [], "outside_ok": None})      # a new video needs a new yes for Google
    return start_audit(s, response, video, a["brand_id"], a["brief_id"], answers, music_files, claim_files, consent_files, previous=audit_id)


@api.get("/audits/{audit_id}/compare")
def compare_drafts(request: Request, audit_id: str):
    """What happened to each problem of the last draft."""
    from audit.compare import lines_to_show
    s = svc(request)
    new = s.finished(audit_id)
    if not new["previous_audit_id"]:
        refuse(404, "This is a first draft. There is nothing to compare with.")
    old = s.finished(new["previous_audit_id"])
    if (s.runs / audit_id / "timeline.json").is_file() and not (s.runs / audit_id / "compare.json").is_file():
        jobs.link_drafts(audit_id)            # the PC stopped at that moment, or the page asked too early
    reports = {a["id"]: json.loads(a["report_json"]) for a in (old, new)}
    rules = {r["rule_id"]: r for a in (old, new) for r in reports[a["id"]]["results"]}
    links = [json.loads(x["proof_json"]) for x in s.store.rows("SELECT proof_json FROM draft_links WHERE new_audit_id=? ORDER BY id", audit_id)]
    done = {x["rule_id"] for x in links}
    answered = [r["rule_id"] for r in reports[old["id"]]["results"] if r["group"] != "good" and r["rule_id"] not in done]

    def draft(a: dict) -> dict:
        data = reports[a["id"]]
        return {"id": a["id"], "number": s.draft_number(a["id"]), "name": data["input"]["original_name"], "video": data["input"]["video"], "seconds": data["seconds"], "decision": data["decision"]["decision"],
                "video_deleted": not (s.runs / a["id"] / "timeline.json").is_file(), "lines": lines_to_show(data["timeline"])}
    return {"old": draft(old), "new": draft(new), "same_video": any(x["same_video"] for x in links),
            "counts": {k: sum(x["status"] == k for x in links) for k in ("fixed", "still_open", "cannot_check", "new")},
            "links": [{**{k: v for k, v in x.items() if k != "same_video"}, "rule": rules[x["rule_id"]]["rule"], "area": rules[x["rule_id"]]["area"]} for x in links],
            "answered": [{"rule_id": i, "rule": rules[i]["rule"]} for i in answered]}


@api.post("/audits/{audit_id}/run-again", status_code=202)
def run_again(request: Request, audit_id: str):
    s = svc(request)
    a = s.audit(audit_id)
    if a["status"] in ("waiting", "running"):
        refuse(409, "This audit is not finished yet.")
    video = s.store.row("SELECT * FROM videos WHERE id=?", a["video_id"])
    if video["deleted_at"]:
        refuse(409, "The video was deleted. Upload it again.")
    form = Form.model_validate_json(a["form_json"]).model_copy(update={"proof_files": []})
    new, _ = s.new_audit(video, a["brand_id"], a["brief_id"], form, s.old_proofs(audit_id), again=True, previous=a["previous_audit_id"])
    return {"audit_id": new, "saved_result": False}


@api.post("/audits/{audit_id}/control/{action}")
def control(request: Request, audit_id: str, action: Literal["pause", "resume", "stop"]):
    """Pause ends the step that is running now; Resume starts that step again. Stop ends the audit."""
    svc(request).audit(audit_id)
    if not {"pause": jobs.pause, "resume": jobs.resume, "stop": jobs.stop_audit}[action](audit_id):
        refuse(409, "This is not possible now: the check has already ended, or somebody clicked first. Reload the page.")
    return {"audit_id": audit_id, "control": jobs.control(audit_id)}


@api.get("/audits")
def audits(request: Request, limit: int = 50):
    s = svc(request)
    for a in s.store.rows("SELECT id FROM audits WHERE status IN ('waiting','running')"):
        jobs.check_stuck(a["id"])
    return s.store.rows(
        "SELECT a.id, a.brand_id, a.previous_audit_id, a.status, a.created_at, v.original_name AS video, v.deleted_at IS NOT NULL AS video_deleted, "
        "(SELECT decision FROM decisions WHERE audit_id=a.id ORDER BY id DESC LIMIT 1) AS decision, "
        "(SELECT signed_by FROM decisions WHERE audit_id=a.id ORDER BY id DESC LIMIT 1) AS signed_by, "
        "EXISTS (SELECT 1 FROM rechecks WHERE audit_id=a.id) AS recheck_needed, "
        "COALESCE((SELECT state FROM controls WHERE audit_id=a.id),'go') AS control "
        "FROM audits a JOIN videos v ON v.id=a.video_id ORDER BY a.created_at DESC, a.rowid DESC LIMIT ?", max(1, min(limit, 200)))


@api.get("/audits/{audit_id}")
def one_audit(request: Request, audit_id: str):
    s = svc(request)
    a = s.audit(audit_id)
    seen = {(r["name"], r["pass_no"]): r for r in s.store.rows("SELECT * FROM stages WHERE audit_id=?", audit_id)}
    steps = [{"name": n, "pass_no": p, "status": "waiting", "seconds": None, "error": "", **{k: v for k, v in seen.get((n, p), {}).items() if k in ("status", "seconds", "error")}}
             for n, p in run.STEPS]
    last = s.store.row("SELECT * FROM decisions WHERE audit_id=? ORDER BY id DESC LIMIT 1", audit_id)
    ahead = s.store.row("SELECT COUNT(*) AS n FROM audits WHERE status IN ('waiting','running') AND rowid<(SELECT rowid FROM audits WHERE id=?) AND id NOT IN (SELECT audit_id FROM controls WHERE state='paused')", audit_id)["n"]
    return {**{k: a[k] for k in ("id", "brand_id", "brief_id", "video_id", "previous_audit_id", "status", "error", "created_at")},
            "draft_number": s.draft_number(audit_id), "next_drafts": s.store.rows("SELECT id, status FROM audits WHERE previous_audit_id=? ORDER BY rowid", audit_id),
            "video_deleted": bool(s.store.row("SELECT 1 FROM videos WHERE id=? AND deleted_at IS NOT NULL", a["video_id"])),
            "control": jobs.control(audit_id), "steps": steps, "steps_done": sum(x["status"] in ("done", "failed", "skipped") for x in steps), "steps_total": len(steps),
            "audits_ahead": ahead if a["status"] == "waiting" else 0,
            "decision": last and {"decision": last["decision"], **json.loads(last["counts_json"]), "signed_by": last["signed_by"], "at": last["created_at"]},
            "recheck_needed": [r["reason"] for r in s.store.rows("SELECT DISTINCT reason FROM rechecks WHERE audit_id=?", audit_id)]}


@api.get("/audits/{audit_id}/report")
def report(request: Request, audit_id: str):
    s = svc(request)
    a = s.finished(audit_id)
    reviews = s.store.rows("SELECT r.rule_id, v.answer, v.reason, v.person, v.created_at FROM reviews v JOIN results r ON r.id=v.result_id WHERE r.audit_id=? ORDER BY v.id", audit_id)
    return {**add_questions(json.loads(a["report_json"]), s.folder(audit_id)), "reviews": reviews,
            "recheck_needed": [r["reason"] for r in s.store.rows("SELECT DISTINCT reason FROM rechecks WHERE audit_id=?", audit_id)]}


@api.get("/audits/{audit_id}/media/{name:path}")
def media(request: Request, audit_id: str, name: str):
    """Only files that are in this audit's own list. A made-up name is never joined to a path."""
    folder = svc(request).folder(audit_id)
    allowed = {p.relative_to(folder).as_posix(): p for part in ("frames", "photos", "proof") for p in (folder / part).glob("*") if p.is_file()}
    allowed |= {n: folder / n for n in ("video.mp4", "video.mov", "report.html", "subtitles.srt") if (folder / n).is_file()}
    path = allowed.get(name) or refuse(404, "There is no such file in this audit.")
    return FileResponse(path, content_disposition_type="attachment" if name.startswith("proof/") else "inline", filename=path.name,
                        headers={"Cache-Control": "no-store"})      # a deleted video must not live on in the browser


@api.get("/audits/{audit_id}/creator-message", response_class=PlainTextResponse)
def creator_message(request: Request, audit_id: str):
    return json.loads(svc(request).finished(audit_id)["report_json"])["message"]


@api.get("/audits/{audit_id}/subtitles")
def subtitles(request: Request, audit_id: str):
    s = svc(request)
    s.finished(audit_id)
    path = s.folder(audit_id) / "subtitles.srt"
    if not path.is_file():
        refuse(404, "There is no subtitle file: no speech was read, or the video was deleted.")
    return FileResponse(path, media_type="application/x-subrip", filename=f"{audit_id}.srt")


@api.post("/audits/{audit_id}/reviews", status_code=201)
def review(request: Request, audit_id: str, body: ReviewIn):
    s = svc(request)
    s.finished(audit_id)
    filled(body.reason, body.person)
    if not (s.runs / audit_id / "timeline.json").is_file():
        refuse(409, "The video was deleted, so this audit can no longer be reviewed.")
    known = {r["rule_id"]: r["id"] for r in s.store.rows("SELECT id, rule_id FROM results WHERE audit_id=? AND kind='rule'", audit_id)}
    lost = [r for r in body.rule_ids if r not in known]
    if lost:
        refuse(404, f"This audit has no check named: {', '.join(lost)}")
    with s.store.open(write=True) as db:
        db.executemany("INSERT INTO reviews (result_id,answer,reason,person,created_at) VALUES (?,?,?,?,?)",
                       [(known[r], body.answer, body.reason, body.person, now()) for r in dict.fromkeys(body.rule_ids)])
    return jobs.decide_again(audit_id)


@api.post("/audits/{audit_id}/sign-off", status_code=201)
def sign_off(request: Request, audit_id: str, body: SignIn):
    s = svc(request)
    s.finished(audit_id)
    filled(body.person)
    if not body.watched:
        refuse(422, "Watch the whole video with sound first, and confirm it. The tool can miss something.")
    with s.store.open(write=True) as db:
        last = db.execute("SELECT * FROM decisions WHERE audit_id=? ORDER BY id DESC LIMIT 1", (audit_id,)).fetchone()
        if last["decision"] != "Ready for your sign-off":
            refuse(409, f"This audit cannot be signed: the decision is '{last['decision']}'.")
        if db.execute("SELECT 1 FROM rechecks WHERE audit_id=?", (audit_id,)).fetchone():
            refuse(409, "A brand fact, rule or file changed after this audit. Run it again first.")
        if last["signed_by"]:
            refuse(409, f"This audit is already signed by {last['signed_by']}.")
        jobs.save_decision(db, audit_id, {"decision": last["decision"], **json.loads(last["counts_json"]), "watched": True}, signed_by=body.person.strip())
    return {"audit_id": audit_id, "signed_by": body.person.strip()}


@api.delete("/videos/{video_id}")
def delete_video(request: Request, video_id: str):
    return svc(request).delete_video(video_id)


def create_app(data: Path | None = None, runs: Path | None = None) -> FastAPI:
    data = Path(data or os.environ.get("AUDIT_DATA") or ROOT / SETTINGS["folders"]["data"])
    runs = Path(runs or os.environ.get("AUDIT_RUNS") or ROOT / SETTINGS["folders"]["runs"])

    @asynccontextmanager
    async def life(app: FastAPI):
        s = app.state.service = Service(data, runs)
        if not s.store.row("SELECT 1 FROM brands"):
            seed(s.store)                     # the first start copies brands/ and rules/
        await run_in_threadpool(jobs.start, s.store, runs)
        await run_in_threadpool(s.delete_old_videos)
        yield
        await run_in_threadpool(jobs.stop)

    app = FastAPI(title="Brand video audit", lifespan=life)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[*LOCAL, "testserver"])

    @app.middleware("http")
    async def only_this_pc(request: Request, call_next):
        """There is no login yet. So a web page from another site must not be able to use this API."""
        origin = request.headers.get("origin")
        through = request.headers.get("x-forwarded-host")      # the website passes on the name in the address bar
        if request.headers.get("sec-fetch-site") == "cross-site" or (through and urlparse(f"//{through}").hostname not in LOCAL) or (origin and urlparse(origin).hostname not in LOCAL):
            return JSONResponse({"detail": "Requests from other websites are not allowed."}, 403)
        size = request.headers.get("content-length", "0")
        if size.isdigit() and int(size) > (SETTINGS["upload"]["max_mb"] + 20 * SMALL_MB) * 1024 * 1024:
            return JSONResponse({"detail": "The upload is too large."}, 413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(ValidationError)
    async def wrong_fields(request: Request, problem: ValidationError):
        text = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'data'}: {e['msg']}" for e in problem.errors())
        return JSONResponse({"detail": text}, 422)

    @app.exception_handler(ValueError)
    async def wrong_value(request: Request, problem: ValueError):
        return JSONResponse({"detail": str(problem)}, 400)

    app.include_router(api)
    return app


app = create_app()
