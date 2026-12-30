# api/questions.py
"""One plain question for each check. Only words for the page: nothing here changes a result or the decision.

They are made when the page is opened, so an old audit gets them too, without running again."""
import json
import tomllib
from functools import lru_cache
from pathlib import Path

HEAR = {"Speech": "Someone says", "Screen text": "The screen shows", "Caption": "The caption says"}
WORDS = Path(__file__).with_name("questions.toml")


@lru_cache(maxsize=1)
def wording() -> dict:
    return tomllib.loads(WORDS.read_text(encoding="utf-8"))


def kind_of(rule: dict, quote: str, deal: str) -> str:
    check = rule["check"]
    if check == "paid_label" and deal == "unknown":
        return "paid_label_unknown_deal"
    if check == "banned_word" and not quote:
        return "competitors" if rule["id"] == f"{rule['brand']}-competitors" else "banned_word_not_found"
    if check == "claim" and rule["fix_type"] == "ask_brand":
        return "claim_needs_proof"
    if check == "music" and not quote:
        return "music_not_heard"
    if check == "other_brand" and not quote:
        return "other_brand_not_found"
    return check if check in wording()["kind"] else "other"


def noticed(rule: dict, row: dict) -> str:
    """What the tool saw, in plain words. An unknown case keeps the tool's own reason, so a failure is never hidden."""
    quote, reason = row["quote"], row["reason"]
    if quote and rule["check"] == "other_brand":
        return reason.split(". Small logo text", 1)[0].split(". Ask the brand", 1)[0].replace("AI noticed: ", "The tool noticed: ") + "."
    if quote and rule["check"] == "paid_label" and reason.startswith("Not found"):
        return f"The screen shows “{quote}”. The tool did not find a clear word such as “ad”."
    if quote and rule["check"] in ("banned_word", "required_word"):
        return f"{HEAR.get(row['proof_source'], 'The tool found')} “{quote}”."
    if reason == "A person must check this.":
        return "The tool cannot check this by itself."
    if not quote and (reason.startswith(("AI read", "Gemini read")) and "had no answer" not in reason or reason.startswith("Not found, but only one speech reader")):
        return "The tool did not notice this. It can miss things, so please check."
    return reason


def question(rule: dict, row: dict, brand: str, form: dict, listen_for=()) -> dict:
    words = wording()
    text = words["rule"].get(rule["id"]) or words["kind"][kind_of(rule, row["quote"], form.get("deal", "unknown"))]
    fill = {"brand": brand, "product": form.get("product", ""), "quote": "” and “".join(row.get("names") or [row["quote"]]), "claim": rule.get("claim", "").rstrip("."),
            "expected": rule.get("expected") or "", "text": rule["text"].rstrip(".")}
    out = {k: text.get(k, "").format_map(fill) for k in ("ask", "ok", "also_ok", "bad", "who", "help", "note")}
    if text.get("paid") and form.get("deal", "unknown") == "unknown":
        out["ok"] += ", or this is not a paid video"
    listen = rule["check"] == "banned_word" and not row["quote"]
    return {**out, "noticed": noticed(rule, row), "words": rule["words"] if listen else list(listen_for) if rule["check"] == "unread" else [],
            "read_lines": not row["quote"] and rule["check"] in ("claim", "banned_word", "other_brand", "required_word")}


def add_questions(report: dict, folder: Path) -> dict:
    """The rules come from the audit's own folder. If they are gone (video deleted), the page shows the old words."""
    try:
        rules = {r["id"]: r for r in json.loads((folder / "context.json").read_text(encoding="utf-8"))["data"]["rules"]}
    except (OSError, ValueError, KeyError, TypeError):
        return report
    # "Not all words were read" stands for every check that depends on those words
    listen_for = []
    for r in (rules[x["rule_id"]] for x in report["results"] if x.get("quiet") == "not_read" and x["rule_id"] in rules):
        listen_for += [r["claim"].rstrip(".")] if r.get("claim") else ["a competitor: " + ", ".join(r["words"])] if r["id"].endswith("-competitors") else r["words"]
    rows = [{**x, "ask": question(rules[x["rule_id"]], x, report["brand"], report["form"], listen_for)} if x["rule_id"] in rules else x for x in report["results"]]
    return {**report, "results": rows}
