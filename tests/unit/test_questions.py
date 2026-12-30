"""The plain questions on the result page: every check has one, and the words never hide a failure."""
import json
import pytest
from api.questions import add_questions, question, wording
from audit.brands import load_brand, load_brief, load_common_rules
from audit.models import Form

FORM = {"product": "Halo", "deal": "paid"}


def rule(**more):
    return {"id": "r", "brand": "atog", "check": "claim", "text": "A rule.", "words": [], "fix_type": "voice_over", "claim": "", "expected": None, **more}


def row(**more):
    return {"rule_id": "r", "quote": "", "reason": "A person must check this.", "proof_source": "", **more}


def test_every_rule_has_a_full_question():
    form = Form(state="draft", speech_languages=["en"], text_languages=["en"], product="Halo", deal="paid")
    rules = load_common_rules()
    for name in ("atog", "moi_soi", "tanishq"):
        rules = rules + load_brand(name).rules
    rules = rules + load_brief("atog_halo_valentine").rules
    assert len(rules) > 30
    for r in rules:
        for quote in ("", "Durex"):
            q = question(r.model_dump(mode="json"), row(quote=quote), "ATOG", form.model_dump())
            assert q["ask"].endswith("?") and q["ok"] and q["bad"] and q["who"] and q["noticed"] and q["ok"] != q["bad"]
            assert "{" not in json.dumps(q["ask"] + q["ok"] + q["bad"] + q["help"]) and "copyright" not in q["ok"].lower()


def test_wording_names_only_real_rules():
    real = {r.id for r in load_common_rules()} | {r.id for n in ("atog", "moi_soi", "tanishq") for r in load_brand(n).rules} | {r.id for r in load_brief("atog_halo_valentine").rules}
    assert set(wording()["rule"]) <= real


def test_an_unknown_deal_asks_first_if_it_is_paid():
    label = rule(id="in-asci-label", check="paid_label")
    q = question(label, row(), "ATOG", {"deal": "unknown"})
    assert q["ask"].startswith("Is this a paid video?") and q["ok"] == "It is not a paid video" and q["also_ok"]
    assert question(label, row(), "ATOG", FORM)["also_ok"] == ""


def test_the_listen_question_names_what_was_not_checked(tmp_path):
    rules = [rule(id="words-not-read", check="unread"), rule(id="a", claim="It cures pain."), rule(id="b", claim="Not this one.")]
    (tmp_path / "context.json").write_text(json.dumps({"data": {"rules": rules}}), encoding="utf-8")
    rows = [row(rule_id="words-not-read"), row(rule_id="a", quiet="not_read"), row(rule_id="b", quiet="nothing_found")]
    assert add_questions({"brand": "ATOG", "form": FORM, "results": rows}, tmp_path)["results"][0]["ask"]["words"] == ["It cures pain"]


@pytest.mark.parametrize("reason", ["This check failed: x. It is not a pass.", "Could not check speech: other language. It is not a pass.",
                                    "The proof could not be confirmed. A person must check.",
                                    "AI read 9 lines and noticed no other brand name. 2 questions had no answer. Logos were not checked. A person must confirm."])
def test_a_failure_is_shown_as_it_is(reason):
    assert question(rule(), row(reason=reason), "ATOG", FORM)["noticed"] == reason


def test_other_names_and_strange_text():
    q = question(rule(check="other_brand"), row(quote="Chanel", reason="AI noticed: Chanel (0:36). Small logo text, maybe misread: EFORCES (0:00). Ask the brand if this is allowed."), "Tanishq", FORM)
    assert q["ask"] == "Is Tanishq okay with “Chanel” being in this video?" and q["noticed"] == "The tool noticed: Chanel (0:36)."
    assert "{x}" in question(rule(check="banned_word"), row(quote="{x}"), "ATOG", FORM)["ask"]      # words from a video are never a template


def test_a_deleted_audit_still_opens(tmp_path):
    report = {"brand": "ATOG", "form": FORM, "results": [row()]}
    assert add_questions(report, tmp_path) == report
    (tmp_path / "context.json").write_text(json.dumps({"data": {"rules": [rule()]}}), encoding="utf-8")
    assert "ask" in add_questions(report, tmp_path)["results"][0] and "ask" not in report["results"][0]
