# api/seed.py
"""Copy brands/ and rules/ into the database once. After that, the database is the only source for the API.

    python -m api.seed          (running it again adds only what is new, and changes nothing)
"""
import hashlib
import shutil
import uuid
from pathlib import Path
from audit.brands import load_brand, load_brief, load_common_rules
from audit.product import KINDS
from audit.settings import ROOT, SETTINGS
from api.db import Store, add_brief, add_fact, add_questions, add_rule, now


def seed(store: Store, root: Path = ROOT) -> dict:
    new = {"brands": 0, "facts": 0, "rules": 0, "questions": 0, "briefs": 0, "photos": 0}
    known = {b["id"] for b in store.rows("SELECT id FROM brands")}
    brands = [load_brand(p.stem, root) for p in sorted((root / "brands").glob("*.json"))]
    briefs = [load_brief(p.stem, root) for p in sorted((root / "brands" / "briefs").glob("*.json"))]
    with store.open(write=True) as db:
        have = {r["id"] for r in db.execute("SELECT id FROM rules")}
        for rule in load_common_rules(root):
            if rule.id not in have:
                add_rule(db, rule, None)
                new["rules"] += 1
        for b in brands:
            if b.id in known:
                continue                      # people may have corrected it since; never overwrite
            db.execute("INSERT INTO brands VALUES (?,?,?,?)", (b.id, b.name, "IN", now()))
            for f in b.facts:
                add_fact(db, b.id, f)
            for r in b.rules:
                add_rule(db, r, b.id)
            add_questions(db, b.id, b.questions)
            new["brands"] += 1
            new["facts"] += len(b.facts)
            new["rules"] += len(b.rules)
            new["questions"] += len(b.questions)
            for photo in sorted((root / "brands" / "photos" / b.id).glob("*/*")):
                if photo.suffix.lower() in KINDS:
                    save_photo(db, store, b.id, photo)
                    new["photos"] += 1
        have = {r["id"] for r in db.execute("SELECT id FROM briefs")}
        for brief in briefs:
            if brief.id not in have:
                add_brief(db, brief)
                new["briefs"] += 1
                new["questions"] += len(brief.questions)
    return new


def save_photo(db, store: Store, brand_id: str, photo: Path) -> None:
    folder = store.path.parent / "files"
    folder.mkdir(exist_ok=True)
    key = uuid.uuid4().hex
    copy = folder / f"{key}{photo.suffix.lower()}"
    shutil.copyfile(photo, copy)
    product = photo.parent.name
    db.execute("INSERT INTO files (id,brand_id,kind,product,file_path,original_name,sha256,created_at) VALUES (?,?,?,?,?,?,?,?)",
               (key, brand_id, "logo" if product == "logo" else "product_photo", product, copy.name, photo.name,
                hashlib.sha256(copy.read_bytes()).hexdigest(), now()))


if __name__ == "__main__":
    added = seed(Store(ROOT / SETTINGS["folders"]["data"] / "app.sqlite3"))
    print("Added:", ", ".join(f"{n} {k}" for k, n in added.items()))
