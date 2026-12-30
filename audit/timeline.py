# audit/timeline.py
from difflib import SequenceMatcher
import regex
from rapidfuzz import fuzz
from audit.models import Coverage, Item, StageResult
from audit.stage import load, main

READERS = {"speech": "speech", "screen_text": "screen", "scene": "visual", "sound": "sound"}
LETTER = {"speech": "S", "screen": "T", "visual": "V", "caption": "C", "sound": "A"}


def _words(text: str) -> list[str]:
    return regex.findall(r"[\p{L}\p{M}\p{N}']+", text.lower().replace("\u2019", "'"))


def only_spelling(a: str, b: str) -> bool:
    """recognize / recognise. Never for numbers or for can / can't."""
    return (not regex.search(r"\d|n't", a + b) and a[:3] == b[:3]
            and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.85)


def logos(items, seconds: float) -> set[str]:
    """IDs of small text that stays in one place, such as a logo, and its wrong readings.
    Only for showing and comparing: the rules still search this text."""
    pieces = [i for i in items if i.source == "screen" and i.box and not i.block]
    out = set()
    for a in pieces:
        if len(a.text) < 4:
            continue
        x1, y1, x2, y2 = a.box
        tall = y2 - y1
        here = [b for b in pieces if abs(b.box[1] + b.box[3] - y1 - y2) / 2 < 0.7 * tall
                and min(b.box[2], x2) > max(b.box[0], x1)]
        like = [b for b in here if fuzz.ratio(a.text.lower(), b.text.lower()) >= 70]
        if sum(b.end - b.start + 0.5 for b in like) >= seconds / 3 and len({round(b.start) for b in like}) >= 3:
            out |= {b.id for b in here if b.box[2] - b.box[0] <= 1.5 * (x2 - x1)}
    return out


def differences(items, skip=frozenset()) -> list[dict]:
    """Places where speech and subtitles are almost the same, but one or two words differ."""
    out = []
    for s in (i for i in items if i.source == "speech"):
        near = sorted((i for i in items if i.source == "screen" and not i.block and i.id not in skip and i.start is not None
                       and i.end >= s.start - 0.5 and i.start <= s.end + 0.5), key=lambda i: i.start)
        said = _words(s.text)
        lines = [i for i in near if len(_words(i.text)) >= 2 and
                 sum(w in said for w in _words(i.text)) >= 0.5 * len(_words(i.text))]
        shown = [next((x for x in said if only_spelling(x, w)), w) for i in lines for w in _words(i.text)]
        match = SequenceMatcher(None, said, shown, autojunk=False)
        for kind, a, b, c, d in match.get_opcodes():
            if kind == "replace" and b - a <= 3 and d - c <= 3 and "".join(said[a:b]) != "".join(shown[c:d]) \
                    and not only_spelling(" ".join(said[a:b]), " ".join(shown[c:d])):
                out.append({"start": s.start, "speech_id": s.id, "heard": " ".join(said[a:b]),
                            "shown": " ".join(shown[c:d])})
    return out


def build(readers: dict, form: dict, seconds: float = 0) -> StageResult:
    """One sorted list. A reader that failed is marked, never forgotten."""
    items, coverage = [], []
    for stage, source in READERS.items():
        result = readers.get(stage)
        if result is not None and result.status == "skipped":
            coverage += result.coverage or [Coverage(source=source, status="partial", note="not built yet")]
            continue
        if result is None or result.status != "done":
            coverage.append(Coverage(source=source, status="failed",
                                     note=result.error[:200] if result else "did not run"))
            continue
        items += result.items
        coverage += result.coverage or [Coverage(source=source, status="partial",
                                                 note="the reader did not say what it read")]
    words = " ".join([form.get("caption") or "", *form.get("hashtags", []), *form.get("tags", [])]).strip()
    if words:
        items.append(Item(source="caption", text=words))
        coverage.append(Coverage(source="caption", status="done"))
    else:
        status = "not_given" if form.get("state") == "draft" else "failed"
        coverage.append(Coverage(source="caption", status=status, note="caption not given"))
    items.sort(key=lambda i: (i.start is None, i.start or 0))
    count = {}
    for item in items:
        count[item.source] = count.get(item.source, 0) + 1
        item.id = f"{LETTER[item.source]}{count[item.source]}"
    steady = logos(items, seconds) if seconds else set()
    return StageResult(status="done", items=items, coverage=coverage,
                       data={"differences": differences(items, steady), "logo_ids": sorted(steady)})


def work(run_dir, pass_no):
    form = load(run_dir, "context").data["form"]
    return build({name: load(run_dir, name) for name in READERS}, form,
                 load(run_dir, "prepare").data.get("seconds", 0))


if __name__ == "__main__":
    main("timeline", work)
