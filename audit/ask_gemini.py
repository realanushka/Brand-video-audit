# audit/ask_gemini.py
"""Gemini watches the whole video. It is the main viewer: with its answer, the Qwen steps do not run.

This step only asks and keeps the answer. scene.py, parts.py, judge.py and tips.py use it, and watch.py compares it with our own readers.
No permission, no key, no answer or an incomplete answer: the step says so, and Qwen on this PC does the work instead."""
from pathlib import Path
from audit import gemini, story
from audit.models import Coverage, Item, Part, Rule, StageResult
from audit.settings import SETTINGS, read_input
from audit.stage import load, main
from audit.watch import SYSTEM, entries, lines, schema, words_of

PART = {"hook": "hook", "intro": "intro", "product": "product", "proof": "claim", "offer": "claim", "ending": "ending"}      # anything else: "other"


def claims_of(rules: list[Rule]) -> dict:
    return {f"c{n}": (r.id, r.claim.rstrip(".")) for n, r in enumerate((r for r in rules if r.check == "claim"), 1)}


def complete(said: dict, claims: dict, seconds: float) -> None:
    """Checked before Qwen is left out: with half an answer, Qwen must do the work."""
    for key in ("brands", "products", "speech", "hard_to_read"):
        entries(said, key)
    if not shots(said, seconds) or not lines(said, "sections", "what", seconds):
        raise gemini.NoAnswer("the answer does not describe the video")
    if claims and (not isinstance(said.get("claims"), dict) or not set(claims) <= set(said["claims"])):
        raise gemini.NoAnswer("not every claim was answered")


def work(run_dir, pass_no):
    run_dir, context = Path(run_dir), load(run_dir, "context").data
    form, seconds = context["form"], load(run_dir, "prepare").data["seconds"]
    if SETTINGS["story"]["provider"] != "gemini" or form.get("outside_ok") is not True:
        return StageResult(status="skipped")  # nobody allowed Google for this video, so it stays here
    claims, film = claims_of([Rule(**r) for r in context["rules"]]), run_dir / read_input(run_dir)["video"]
    try:
        with gemini.opened(film) as file:
            said = gemini.ask(file, SYSTEM, {"claims": {k: c for k, (_, c) in claims.items()}}, schema(claims))
            complete(said, claims, seconds)
            data = {"said": said}
            read = load(run_dir, "speech").items + load(run_dir, "screen_text").items
            audience, sure = story.audience_of(form, context.get("audience"))
            named = [o for o in [form["product"], context["brand"]] if o != "unknown"]
            try:
                data["areas"] = [a.model_dump() for a in gemini.areas(film, read, seconds, named, audience, sure, file, [words_of(x.get("text"), 500) for x in entries(said, "speech")])]
            except gemini.NoAnswer as problem:                       # then Qwen answers only these two areas
                print("Gemini gave no answer about the story:", problem, flush=True)
        return StageResult(status="done", data=data, versions={"gemini": SETTINGS["story"]["gemini_model"]})
    except gemini.NoAnswer as problem:
        print("Gemini gave no answer:", problem, flush=True)
        return StageResult(status="failed", error=f"Gemini gave no answer: {problem}")


# ---- what the other steps take from the answer
def answer(run_dir) -> dict | None:
    """What Gemini said, or None: then Qwen does the work."""
    result = load(run_dir, "ask_gemini")
    return result.data["said"] if result.status == "done" and "said" in result.data else None


def needs_qwen(stage: str, run_dir) -> bool:
    """For a step that can use Qwen: must it really run this time?"""
    asked = load(run_dir, "ask_gemini")
    if asked.status != "done":
        return True
    return "words" not in load(run_dir, "watch").data if stage == "judge" else "areas" not in asked.data if stage == "tips" else False


def shots(said: dict, seconds: float) -> list[dict]:
    return sorted((x for x in lines(said, "shots", "what", seconds) if x["start"] is not None), key=lambda x: x["start"])


def scene(said: dict, facts: dict) -> StageResult:
    """The pictures in words. The visual rules only use them to point a person to a moment."""
    some, items = shots(said, facts["seconds"]), []
    for x, following in zip(some, [*[s["start"] for s in some[1:]], facts["seconds"]]):
        text = x["what"] + (" (may show sensitive content; please look)" if x.get("sensitive") in ("yes", "unclear") else "")
        middle = (x["start"] + following) / 2
        frame = min(facts["frames"], key=lambda f: abs(f["time"] - middle))["file"] if facts["frames"] else None
        items.append(Item(source="visual", start=x["start"], end=max(x["start"], following), text=text, frame=frame))
    return StageResult(status="done", items=items, versions={"gemini": SETTINGS["story"]["gemini_model"]},
                       coverage=[Coverage(source="visual", status="partial", note="Gemini watched the whole video; a person must check pictures")])


def parts(said: dict, seconds: float) -> list[Part]:
    """Gemini's sections as parts that cover the whole video. Neighbours with the same name become one."""
    found = []
    for x in sorted((x for x in lines(said, "sections", "what", seconds) if x["start"] is not None), key=lambda x: x["start"]):
        name = PART.get(words_of(x.get("purpose"), 40).lower(), "other")
        if not found or found[-1][0] != name:
            found.append((name, x["start"] if found else 0.0))
    ends = [p[1] for p in found[1:]] + [seconds]
    return [Part(name=n, start=round(a, 2), end=round(b, 2)) for (n, a), b in zip(found, ends) if b > a]


if __name__ == "__main__":
    main("ask_gemini", work)
