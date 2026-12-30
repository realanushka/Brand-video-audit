# tests/unit/test_brands.py
import json
from datetime import date
import pytest
from pydantic import ValidationError
from audit.brand_import import finished, read_file
from audit.brands import ROOT, Brand, Brief, Fact, load_brand, load_brief, load_common_rules, rules_for
from audit.decide import decide
from audit.models import Coverage, Form, Item, Rule
from audit.rules import check_rule

DAY = date(2027, 2, 1)
READ = [Coverage(source=s, status="done") for s in ("speech", "screen", "caption")]
real = pytest.mark.skipif(not (ROOT / "brands" / "atog.json").exists(), reason="brand files are not in git")
F = dict(trust="client", source="invented")


def form(**more):
    return Form(**{**dict(state="draft", speech_languages=["en"], text_languages=["en"], platform="instagram",
                          country="IN", format="reel", product="Halo", deal="paid", boosted=False), **more})


def brand(**more):
    base = dict(id="b", name="B", facts=[Fact(key="never_say", state="not_provided", **F),
                                         Fact(key="off_limits", state="not_provided", **F)])
    return Brand(**{**base, **more})


# ---- invented data: the safety of the files
def test_empty_list_is_never_all_allowed():
    assert brand().show("never_say") == "Not provided. Ask the brand."
    with pytest.raises(ValidationError):
        Fact(key="never_say", value=[], **F)                    # empty, but called "provided"
    with pytest.raises(ValidationError):
        brand(facts=[Fact(key="never_say", state="not_provided", **F)])          # off_limits forgotten
    with pytest.raises(ValidationError):
        Fact(key="never_say", state="confirmed_none", trust="auto", source="website")


@pytest.mark.parametrize("change", [{"neds_person": True}, {"brand": "other"}, {"check": "claim"}, {"words": []}])
def test_bad_rule_is_refused(change):
    good = dict(id="r", area="brief", check="banned_word", words=["x"], brand="b", source="s")
    assert brand(rules=[good])
    with pytest.raises(ValidationError):
        brand(rules=[{**good, **change}])


def test_sample_brief_cannot_be_confirmed():
    r = dict(id="r", area="brief", check="banned_word", words=["x"], brand="b", campaign="c", source="s")
    base = dict(id="c", name="C", brand="b", status="sample", products=[])
    assert Brief(**base, rules=[r]).rules[0].needs_person
    with pytest.raises(ValidationError):
        Brief(**base, rules=[{**r, "status": "confirmed"}])


# ---- the real files
@real
def test_all_files_load_and_every_fact_has_source_and_trust():
    for name in ("atog", "moi_soi", "tanishq"):
        b = load_brand(name)
        assert b.facts and b.questions and b.rules
        assert all(f.source and f.trust for f in b.facts) and all(r.source for r in b.rules)
    for name in ("moi_soi", "tanishq"):
        assert load_brand(name).show("never_say") == "Not provided. Ask the brand."
        assert all(r.needs_person for r in load_brand(name).rules)     # nothing here is client-confirmed
    assert load_brand("atog").fact("languages").value == ["Hindi", "Telugu", "English"]
    assert "CaratLane" not in load_brand("tanishq").fact("competitors").value


def ids(name="atog", brief="atog_halo_valentine", **more):
    used, left = rules_for(load_brand(name), load_brief(brief) if brief else None, form(**more), DAY)
    return {r.id: r for r in used}, left


@real
def test_scope():
    halo, _ = ids()
    atria, _ = ids(product="Atria", brief=None)
    unknown, _ = ids(product="unknown", brief=None)
    assert "atog-atria-not-vibrating" not in halo
    assert not atria["atog-atria-not-vibrating"].needs_person
    assert unknown["atog-atria-not-vibrating"].needs_person                # kept, and a person decides
    assert "halo-code" in halo and "halo-code" not in atria
    assert "halo-link-sticker" not in halo and "halo-link-sticker" in ids(format="story")[0]
    assert "atog-meta-words" not in halo                                   # a normal reel, not an ad
    assert "atog-meta-words" in ids(boosted=True)[0]
    assert ids(boosted=None)[0]["atog-meta-words"].needs_person
    assert "atog-meta-words" not in ids(boosted=True, platform="youtube")[0]
    assert "in-asci-label" in halo and "in-asci-label" not in ids(deal="none")[0]
    assert "in-asci-label" in ids(deal="unknown", country="unknown")[0]
    with pytest.raises(ValueError):
        ids(name="tanishq")                                                # ATOG brief, wrong brand


def answers(items, **more):
    used, _ = ids(**more)
    return {i: check_rule(r, items, READ, 30) for i, r in used.items()}


def screen(text, n=1):
    return Item(id=f"T{n}", source="screen", start=1, end=2, text=text, readings=2)


@real
def test_planted_mistakes_and_near_misses():
    bad = answers([screen("Halo cures it. Use code LOVE51. Durex is worse")])
    assert [bad[i].result for i in ("atog-no-cure", "halo-code", "halo-no-competitors")] == ["not_met"] * 3
    assert "LOVE51" in bad["halo-code"].quote
    good = answers([screen("A secure, dual vibrating ring in a plain box"), screen("Use code LOVE15 for 15% off", 2)])
    assert [good[i].result for i in ("atog-no-cure", "halo-code", "halo-offer", "halo-name", "halo-plain-box",
                                     "halo-no-competitors")] == ["met"] * 6
    atria = answers([screen("Atria vibrates softly")], product="Atria", brief=None)
    assert atria["atog-atria-not-vibrating"].result == "not_met"
    assert decide(list(good.values()))["decision"] == "Needs a person"     # sample brief, law and claims wait


def test_common_rules_wait_for_a_person():
    rules = load_common_rules()
    assert len(rules) == 9 and all(r.needs_person and r.brand == "all" for r in rules)


# ---- reading brand documents (invented files)
def test_import_keeps_place_and_finds_bans(tmp_path):
    import docx, openpyxl, pptx
    d = docx.Document()
    d.add_paragraph("Our ring is gold.")
    d.add_table(1, 2).rows[0].cells[1].text = "Never say cheap"
    d.sections[0].footer.paragraphs[0].text = "यह कभी मत बोलें"
    d.save(tmp_path / "a.docx")
    x = openpyxl.Workbook()
    x.active["B7"] = "Do not name rivals"
    x.create_sheet("old").sheet_state = "hidden"
    x["old"]["A1"] = "avoid discounts"
    x.save(tmp_path / "a.xlsx")
    p = pptx.Presentation()
    s = p.slides.add_slide(p.slide_layouts[5])
    s.shapes.title.text = "Tone: warm"
    s.notes_slide.notes_text_frame.text = "ఇది చెప్పకూడదు. Don’t shout"
    p.save(tmp_path / "a.pptx")
    word, excel, slides = (read_file(tmp_path / f"a.{e}") for e in ("docx", "xlsx", "pptx"))
    assert {(l["place"], l["maybe_ban"]) for l in word["lines"]} == {
        ("paragraph", False), ("table 1, row 1", True), ("footer, paragraph", True)}
    assert {l["place"] for l in excel["lines"] if l["maybe_ban"]} == {"sheet 'Sheet', cell B7", "sheet 'old', cell A1"}
    assert any("hidden" in w for w in excel["warnings"])
    assert slides["lines"][0]["place"] == "slide 1, notes" and slides["lines"][0]["maybe_ban"]


def test_import_marks_the_list_below_a_ban_heading(tmp_path):
    import docx
    d = docx.Document()
    for line in ("Founded in 2001", "Never say (client):", "cure", "sex toy brand"):
        d.add_paragraph(line)
    d.save(tmp_path / "a.docx")
    assert [l["text"] for l in read_file(tmp_path / "a.docx")["lines"] if l["maybe_ban"]] == [
        "Never say (client):", "cure", "sex toy brand"]


def test_import_needs_a_person_for_every_line(tmp_path):
    import openpyxl
    x = openpyxl.Workbook()
    x.active["A1"], x.active["A2"] = "Never say cheap", "Founded in 2001"
    x.save(tmp_path / "a.xlsx")
    draft = read_file(tmp_path / "a.xlsx")
    draft["lines"][0].update(decision="use", approved_by="invented person")
    with pytest.raises(ValueError):
        finished(draft)
    draft["lines"][1].update(decision="skip", approved_by="invented person")
    assert [l["text"] for l in finished(draft)] == ["Never say cheap"]
    with pytest.raises(ValueError):
        read_file(tmp_path / "a.txt")
