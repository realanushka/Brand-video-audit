# audit/context.py (the part that picks rules)
import json
from datetime import date
from pathlib import Path
from audit.models import Form, Rule, StageResult
from audit.settings import read_input
from audit.stage import main

GROUP = {"instagram": "meta", "facebook": "meta"}      # a "meta" rule covers both


def applies(rule: Rule, brand: str, form: Form, today: date) -> str:
    """Return 'yes', 'no' or 'unknown'. Unknown keeps the rule and asks a person."""
    if rule.valid_from and today < rule.valid_from:
        return "no"
    if rule.valid_until and today > rule.valid_until:
        return "no"
    if rule.brand not in ("all", brand):
        return "no"
    unknown = False
    for field in ("product", "campaign", "platform", "country", "format"):
        wanted, actual = getattr(rule, field).lower(), getattr(form, field).lower()
        if wanted == "all":
            continue
        if "unknown" in (wanted, actual):
            unknown = True
        elif wanted != actual and not (field == "platform" and GROUP.get(actual) == wanted):
            return "no"
    if rule.boosted_only:
        if form.boosted is False:
            return "no"
        unknown = unknown or form.boosted is None
    if rule.needs_deal:
        if form.deal == "none":
            return "no"
        unknown = unknown or form.deal == "unknown"
    spoken = {x.lower() for x in form.speech_languages + form.text_languages}
    if rule.language != "all" and rule.language.lower() not in spoken:
        return "no"
    return "unknown" if unknown else "yes"


def pick_rules(rules, brand: str, form: Form, today: date):
    """Give back the rules to run, and what was left out."""
    used, left_out = [], []
    for rule in rules:
        answer = applies(rule, brand, form, today)
        if answer == "no":
            left_out.append(rule.id)
        else:
            used.append(rule if answer == "yes" else rule.model_copy(update={"needs_person": True}))
    return used, left_out


def saved_audience(*packs) -> dict | None:
    """The audience from the brief or the brand page. 'sure' only if a person or the client gave it. A fact marked "check" is not used."""
    for pack in reversed([p for p in packs if p]):
        f = pack.fact("audience")
        if f and f.value and f.use == "yes":
            return {"text": "; ".join(map(str, f.value)) if isinstance(f.value, list) else str(f.value), "sure": f.trust != "auto"}
    return None


def work(run_dir, pass_no):
    from audit.brands import Brand, Brief, load_brand, load_brief, rules_for
    given, saved, common = read_input(run_dir), Path(run_dir) / "pack.json", None
    if saved.exists():                        # started by the API: brand and rules from the database
        pack = json.loads(saved.read_text(encoding="utf-8"))
        brand, brief = Brand(**pack["brand"]), Brief(**pack["brief"]) if pack["brief"] else None
        common = [Rule(**r) for r in pack["common_rules"]]
    else:
        brand = load_brand(given["brand"])
        brief = load_brief(given["brief"]) if given["brief"] else None
    form = Form(**given["form"])
    rules, left_out = rules_for(brand, brief, form, date.fromisoformat(given["today"]), common=common)
    used = {r.id for r in rules}
    names = [brand.name] + [f.product for f in brand.facts if f.product != "all"]
    return StageResult(status="done", data={
        "form": form.model_dump(mode="json"),
        "rules": [r.model_dump(mode="json") for r in rules],
        "left_out": left_out,
        "questions": [q.model_dump() for p in (brand, brief) if p for q in p.questions
                      if q.holds_check is None or q.holds_check in used],
        "brand": brand.name, "brief": brief.name if brief else None,
        "never_say": brand.show("never_say"),
        "audience": saved_audience(brand, brief),
        "own_group": list(f.value) if (f := brand.fact("own_group")) and f.value else [],
        "hints": names + sorted({r.expected for r in rules if r.expected})})


if __name__ == "__main__":
    main("context", work)
