# api/db.py
"""Every read and write of the database. Facts, rules, briefs, reviews and decisions are add-only."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from audit.brands import Brand, Brief, Fact, Question
from audit.models import Rule

SCHEMA = Path(__file__).with_name("schema.sql")
CONTROLS = ("CREATE TABLE IF NOT EXISTS controls (audit_id TEXT PRIMARY KEY REFERENCES audits(id), state TEXT NOT NULL CHECK (state IN ('go','paused','stopped')), "
            "workflow_id TEXT NOT NULL, changed_at TEXT NOT NULL)")
LATEST_FACTS = ("SELECT * FROM facts f WHERE brand_id=? AND version=(SELECT MAX(version) FROM facts WHERE brand_id=f.brand_id "
                "AND fact_key=f.fact_key AND product=f.product) ORDER BY id")
LATEST_RULES = "SELECT rule_json FROM rules r WHERE brand_id IS ? AND version=(SELECT MAX(version) FROM rules WHERE id=r.id) ORDER BY rowid"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dump(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.open() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='brands'").fetchone():
                db.executescript("BEGIN;" + SCHEMA.read_text(encoding="utf-8").replace("PRAGMA", "-- PRAGMA") + "COMMIT;")
            db.execute(CONTROLS)              # a database from before 29 December 2026 does not have this table

    @contextmanager
    def open(self, write=False):
        """One short connection. With write=True: everything is saved, or nothing."""
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA recursive_triggers = ON")
        db.execute("PRAGMA journal_mode = WAL")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def rows(self, sql: str, *values) -> list[dict]:
        with self.open() as db:
            return [dict(r) for r in db.execute(sql, values)]

    def row(self, sql: str, *values) -> dict | None:
        return next(iter(self.rows(sql, *values)), None)

    # ---- brands, rules and briefs
    def brand(self, brand_id: str) -> Brand | None:
        """The newest version of everything. Answered questions are left out."""
        head = self.row("SELECT * FROM brands WHERE id=?", brand_id)
        if not head:
            return None
        rules = [Rule(**json.loads(r["rule_json"])) for r in self.rows(LATEST_RULES, brand_id)]
        kept = {r.id for r in rules}
        return Brand(id=brand_id, name=head["name"], rules=rules,
                     facts=[Fact(key=f["fact_key"], value=json.loads(f["value_json"]), state=f["state"], trust=f["trust"],
                                 product=f["product"], source=f["source"], use=f["use_it"], note=f["note"]) for f in self.rows(LATEST_FACTS, brand_id)],
                     questions=[Question(id=q["id"], question=q["question"], why=q["why"], holds_check=q["holds_check"] if q["holds_check"] in kept else None)
                                for q in self.rows("SELECT * FROM questions WHERE brand_id=? AND brief_id IS NULL AND answer IS NULL ORDER BY rowid", brand_id)])

    def common_rules(self) -> list[Rule]:
        return [Rule(**json.loads(r["rule_json"])) for r in self.rows(LATEST_RULES, None)]

    def brief(self, brief_id: str) -> tuple[Brief, int] | None:
        r = self.row("SELECT * FROM briefs WHERE id=? ORDER BY version DESC LIMIT 1", brief_id)
        if not r:
            return None
        brief = Brief(**json.loads(r["brief_json"]))
        done = {q["id"] for q in self.rows("SELECT id FROM questions WHERE brief_id=? AND answer IS NOT NULL", brief_id)}
        brief.questions = [q for q in brief.questions if q.id not in done]
        return brief, r["version"]


def next_version(db, table: str, **where) -> int:
    clause = " AND ".join(f"{k}=?" for k in where)
    return (db.execute(f"SELECT MAX(version) FROM {table} WHERE {clause}", tuple(where.values())).fetchone()[0] or 0) + 1


def add_fact(db, brand_id: str, f: Fact, person: str | None = None) -> int:
    version = next_version(db, "facts", brand_id=brand_id, fact_key=f.key, product=f.product)
    db.execute("INSERT INTO facts (brand_id,fact_key,version,value_json,state,trust,product,source,use_it,note,changed_by,created_at) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (brand_id, f.key, version, dump(f.value), f.state, f.trust, f.product, f.source, f.use, f.note, person, now()))
    return version


def add_rule(db, rule: Rule, brand_id: str | None) -> int:
    version = next_version(db, "rules", id=rule.id)
    data = rule.model_copy(update={"version": version}).model_dump(mode="json")
    db.execute("INSERT INTO rules VALUES (?,?,?,?,?)", (rule.id, version, brand_id, dump(data), now()))
    return version


def add_questions(db, brand_id: str, questions: list[Question], brief_id: str | None = None) -> None:
    for q in questions:
        old = db.execute("SELECT brand_id, brief_id FROM questions WHERE id=?", (q.id,)).fetchone()
        if old and tuple(old) != (brand_id, brief_id):
            raise ValueError(f"the question id {q.id} is already used")
        db.execute("INSERT OR IGNORE INTO questions (id,brand_id,brief_id,question,why,holds_check,created_at) VALUES (?,?,?,?,?,?,?)",
                   (q.id, brand_id, brief_id, q.question, q.why, q.holds_check, now()))


def add_brief(db, brief: Brief, approved_by: str | None = None) -> int:
    version = next_version(db, "briefs", id=brief.id)
    db.execute("INSERT INTO briefs VALUES (?,?,?,?,?,?)", (brief.id, version, brief.brand, brief.model_dump_json(), approved_by, now()))
    add_questions(db, brief.brand, brief.questions, brief.id)
    return version


def mark_recheck(db, reason: str, brand_id: str, brief_id: str | None = None) -> int:
    """Old audits are never rewritten. They only get a mark."""
    found = db.execute("SELECT id FROM audits WHERE brand_id=? AND (? IS NULL OR brief_id=?) AND status IN ('waiting','running','done')",
                       (brand_id, brief_id, brief_id)).fetchall()
    db.executemany("INSERT INTO rechecks (audit_id,reason,created_at) VALUES (?,?,?)", [(a["id"], reason, now()) for a in found])
    return len(found)
