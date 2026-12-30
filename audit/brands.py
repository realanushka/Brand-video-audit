# audit/brands.py
"""Brand facts, questions, briefs and rules. They are data files, checked when they load."""
import json
from pathlib import Path
from typing import Any, Literal, Optional
from pydantic import Field, model_validator
from audit.models import Form, Rule, Strict

ROOT = Path(__file__).resolve().parents[1]
MUST_ANSWER = ("never_say", "off_limits")     # a missing list must be said out loud


class Fact(Strict):
    key: str
    value: Any = None
    state: Literal["provided", "not_provided", "confirmed_none", "not_applicable"] = "provided"
    trust: Literal["client", "person", "auto"]
    product: str = "all"
    source: str
    use: Literal["yes", "no", "check"] = "yes"  # no: looks wrong; check: ask before relying on it
    note: str = ""

    @model_validator(mode="after")
    def honest(self):
        empty = self.value in (None, "", [], {})
        if self.state == "provided" and empty:
            raise ValueError(f"{self.key}: an empty value must say not_provided or confirmed_none")
        if self.state != "provided" and not empty:
            raise ValueError(f"{self.key}: has a value, but the state is {self.state}")
        if self.state == "confirmed_none" and self.trust == "auto":
            raise ValueError(f"{self.key}: only a person or the client can confirm 'none'")
        return self


class Question(Strict):
    id: str
    question: str
    why: str
    holds_check: Optional[str] = None         # the rule that waits for the answer


class Pack(Strict):
    """What a brand file and a brief file share."""
    id: str
    name: str
    facts: list[Fact] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    rules: list[Rule] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        ids = [r.id for r in self.rules]
        if len(ids) != len(set(ids)):
            raise ValueError("two rules have the same id")
        keys = [(f.key, f.product) for f in self.facts]
        if len(keys) != len(set(keys)):
            raise ValueError("two facts have the same key")
        lost = [q.holds_check for q in self.questions if q.holds_check and q.holds_check not in ids]
        if lost:
            raise ValueError(f"a question points to a rule that does not exist: {lost}")
        return self

    def fact(self, key: str, product: str = "all") -> Optional[Fact]:
        return next((f for f in self.facts if (f.key, f.product) == (key, product)), None)

    def show(self, key: str) -> str:
        """Text for the page. An empty list is never shown as 'all allowed'."""
        f = self.fact(key)
        if f is None or f.state == "not_provided":
            return "Not provided. Ask the brand."
        if f.state == "confirmed_none":
            return f"None (confirmed by the {f.trust})."
        if f.state == "not_applicable":
            return "Does not apply."
        return "; ".join(map(str, f.value)) if isinstance(f.value, list) else str(f.value)


class Brand(Pack):
    @model_validator(mode="after")
    def complete(self):
        for key in MUST_ANSWER:
            if self.fact(key) is None:
                raise ValueError(f"{key} is missing: give it, or say not_provided")
        if any(r.brand != self.id for r in self.rules):
            raise ValueError("every rule in a brand file must name this brand")
        return self


class Brief(Pack):
    brand: str
    status: Literal["sample", "live"]
    products: list[str]

    @model_validator(mode="after")
    def scoped(self):
        for r in self.rules:
            if (r.brand, r.campaign) != (self.brand, self.id):
                raise ValueError(f"{r.id} must name this brand and this campaign")
            if self.status == "sample" and r.status == "confirmed":
                raise ValueError(f"{r.id}: a sample brief cannot have confirmed rules")
        return self


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_brand(brand_id: str, root: Path = ROOT) -> Brand:
    brand = Brand(**_read(root / "brands" / f"{brand_id}.json"))
    if brand.id != brand_id:
        raise ValueError(f"file {brand_id}.json holds brand {brand.id}")
    return brand


def load_brief(brief_id: str, root: Path = ROOT) -> Brief:
    return Brief(**_read(root / "brands" / "briefs" / f"{brief_id}.json"))


def load_common_rules(root: Path = ROOT) -> list[Rule]:
    """Law and platform rules. A brand cannot switch these off."""
    return [Rule(**r) for path in sorted((root / "rules").glob("*.json")) for r in _read(path)]


def competitor_rule(brand: Brand, brief: Optional[Brief]) -> list[Rule]:
    """The saved competitor names become one check. No client said it is forbidden, so a person decides."""
    facts = [f for f in (brand.fact("competitors"), brand.fact("competitors_to_check")) if f and f.value and f.use != "no"]
    covered = {w for r in brand.rules + (brief.rules if brief else []) if r.check == "banned_word" for w in r.words}
    names = [n for f in facts for n in f.value if n not in covered]
    if not names:
        return []
    return [Rule(id=f"{brand.id}-competitors", area="brief", check="banned_word", words=names, ban_type="claim",
                 text="A competitor is named. Ask the brand if this is allowed.", brand=brand.id,
                 source=facts[0].source, status="unconfirmed", fix_type="ask_brand")]


def product_rule(brand: Brand, form: Form) -> list[Rule]:
    """The form names a product, so a person compares it with the brand's photos."""
    if form.product == "unknown" or form.product.strip().lower() == brand.name.lower():
        return []                             # the brand's name alone is not a product
    return [Rule(id=f"{brand.id}-right-product", area="product", check="product", text=f"The right product is shown: {form.product}.",
                 brand=brand.id, where=["visual"], source="Our own check: the form names this product", status="unconfirmed", fix_type="reshoot")]


UNREAD = Rule(id="words-not-read", area="rules_safety", check="unread", text="All words in the video must be read or heard.", where=["speech", "screen"],
              source="Our own check: a word that was not read is never a pass", status="confirmed", fix_type="voice_over")


def rules_for(brand: Brand, brief: Optional[Brief], form: Form, today, root: Path = ROOT, common=None):
    """All rules for this video. Returns (rules to run, ids left out)."""
    from audit.context import pick_rules
    if brief and brief.brand != brand.id:
        raise ValueError(f"brief {brief.id} belongs to {brief.brand}, not to {brand.id}")
    rules = (load_common_rules(root) if common is None else common) + brand.rules + (brief.rules if brief else []) + competitor_rule(brand, brief) + product_rule(brand, form) + [UNREAD.model_copy()]
    ids = [r.id for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("two rules have the same id")
    if brief:
        form = form.model_copy(update={"campaign": brief.id})
    return pick_rules(rules, brand.id, form, today)


def describe(pack: Pack) -> str:
    out = [f"== {pack.name}: {len(pack.facts)} facts, {len(pack.rules)} rules, {len(pack.questions)} questions", "", "FACTS"]
    for f in pack.facts:
        mark = {"yes": "", "no": "  [DO NOT USE]", "check": "  [ASK FIRST]"}[f.use]
        out.append(f"- {f.key}{'' if f.product == 'all' else ' ' + f.product} ({f.trust}): {pack.show(f.key) if f.product == 'all' else f.value}{mark}")
    out += ["", "RULES"] + [f"- {r.id} [{'a person decides' if r.needs_person else 'code can check'}]: {r.text}" for r in pack.rules]
    out += ["", "QUESTIONS FOR THE BRAND"] + [f"- {q.question} Why: {q.why}" for q in pack.questions]
    return "\n".join(out)


if __name__ == "__main__":                    # python -m audit.brands atog
    import sys
    name = sys.argv[1]
    print(describe(load_brief(name) if (ROOT / "brands" / "briefs" / f"{name}.json").exists() else load_brand(name)))
