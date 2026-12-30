# audit/cache.py
import hashlib
import json


def cache_key(**parts) -> str:
    """parts: video_hash, brand, brief, form, rules, facts, proof_hashes, models, settings.

    rules = the rules picked for today, with versions. So an expired rule changes the key."""
    needed = {"video_hash", "brand", "brief", "form", "rules", "facts",
              "proof_hashes", "models", "settings"}
    if set(parts) != needed:
        raise ValueError(f"cache key needs exactly: {sorted(needed)}")
    text = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def reusable(audit_status: str, stage_statuses: list[str], recheck_needed: bool) -> bool:
    """Never give back a broken or outdated audit as the saved result."""
    return (audit_status == "done" and bool(stage_statuses) and not recheck_needed
            and all(s in ("done", "skipped") for s in stage_statuses))
