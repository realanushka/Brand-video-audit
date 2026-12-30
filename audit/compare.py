# audit/compare.py
"""Draft 1 against draft 2: fixed, still open, new or cannot check. Code decides this; no AI.
'Not found this time' is never enough for 'fixed'. The decision itself is made by decide.py, not here."""
from pathlib import Path
import regex
from rapidfuzz import fuzz
from audit import decide
from audit.models import CheckResult, Item, Rule, StageResult
from audit.rules import check_rule, clean, find_word
from audit.settings import read_input
from audit.stage import all_items, file_for, load, proof_items, save
from audit.timeline import _words
from audit.words import clock, say

ALIKE = 60            # line-up only: how alike two lines must be, 0 to 100. It never gives a status.
SAME_PICTURE = 0.9    # starting values, from tests/unit/test_compare.py
SAME_SOUND = 0.8
FAULT = {"banned_word", "claim", "other_brand", "exact_code"}      # here the quote itself is the problem
OUTSIDE = {"music", "other_brand", "paid_label"}      # may be solved by a licence, the brand or a post setting, with the same video
CODE = {"banned_word", "required_word", "exact_code"}
RATE = 16000


def settle(r: CheckResult) -> str:
    """Here 'nothing found' is an open check: it never proves that a problem is fixed."""
    state = decide.settle(r)
    return "waiting" if state == "quiet" else state


def quiet(r: CheckResult | None) -> bool:
    return r is not None and decide.settle(r) == "quiet"


class Draft:
    """One finished audit, as it was saved in its folder."""

    def __init__(self, folder, results: list[CheckResult]):
        self.folder, self.results = Path(folder), {r.rule_id: r for r in results}
        last = 2 if file_for(folder, "verify", 2).exists() else 1
        self.rules = {r["id"]: Rule(**r) for r in load(folder, "context").data["rules"]}
        self.coverage = load(folder, "timeline").coverage
        self.items = all_items(folder, last)
        self.by_id = {i.id: i for i in proof_items(folder, last)}      # also Gemini's proofs; self.items has only our own readings
        self.facts = load(folder, "prepare").data

    def proof(self, rule_id: str) -> Item | None:
        r = self.results.get(rule_id)
        return self.by_id.get(r.proof_id or "") if r else None


# ---- 1. line up: words, then sound, then picture
def same_line(old: Item, items: list[Item]) -> Item | None:
    """The line that says most nearly the same. A moved line is found too: time is not used."""
    here = [i for i in items if i.source == old.source and i.block == old.block] or [i for i in items if i.source == old.source]
    ranked = [(find_word(old.text, i.text) is not None, fuzz.ratio(clean(old.text).lower(), clean(i.text).lower()), n) for n, i in enumerate(here)]
    whole, alike, n = max(ranked, default=(False, 0, 0), key=lambda x: (x[0], x[1], -x[2]))
    return here[n] if whole or alike >= ALIKE else None


def read_sound(folder: Path):
    import wave
    import numpy as np
    if not (folder / "audio.wav").is_file():
        return None
    with wave.open(str(folder / "audio.wav")) as f:
        return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768


def same_sound(piece, whole) -> float | None:
    """The second where the same recording plays, or None. New words give no match, even in the same voice."""
    import numpy as np
    from scipy.signal import fftconvolve
    if piece is None or whole is None or len(piece) < RATE // 2 or len(whole) < len(piece) or float(np.abs(piece).max()) < 0.01:
        return None
    piece = piece - piece.mean()
    hits = fftconvolve(whole, piece[::-1], mode="valid")
    total = np.concatenate([[0.0], np.cumsum(whole.astype(np.float64) ** 2)])
    power = np.sqrt(np.maximum(total[len(piece):] - total[:-len(piece)], 1e-6)) * np.linalg.norm(piece)
    score = hits / power
    best = int(score.argmax())
    return best / RATE if score[best] >= SAME_SOUND else None


def small(path: Path, wide=None):
    import cv2
    from audit.product import picture
    image = cv2.cvtColor(picture(path), cv2.COLOR_BGR2GRAY)
    wide = wide or max(1, image.shape[1] // 2)
    return cv2.resize(image, (wide, max(1, round(image.shape[0] * wide / image.shape[1]))), interpolation=cv2.INTER_AREA)


def same_picture(old: Item, first: Path, frames: list[dict], second: Path) -> float | None:
    """The second where the same piece of picture (the text and its surroundings) is still on the screen, or None."""
    import cv2
    if not old.frame or not old.box or not (first / old.frame).is_file():
        return None
    page = small(first / old.frame)
    x1, y1, x2, y2 = (v // 2 for v in old.box)
    part = page[max(0, y1 - 2):y2 + 2, max(0, x1 - 2):x2 + 2]
    if min(part.shape, default=0) < 6 or part.std() < 4:
        return None
    for f in frames:
        image = small(second / f["file"], page.shape[1])
        if image.shape[0] < part.shape[0] or image.shape[1] < part.shape[1]:
            continue
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(image, part, cv2.TM_CCOEFF_NORMED))
        if score >= SAME_PICTURE and all_letters_same(part, image[y:y + part.shape[0], x:x + part.shape[1]]):
            return f["time"]
    return None


def all_letters_same(a, b) -> bool:
    """LOVE51 and LOVE15 look alike as a whole. So every piece, about as wide as it is high, must match too.
    One very small change may still be missed (LOVE51 and LOVE61). Then the answer is 'cannot check', never 'fixed'."""
    import numpy as np
    step = max(6, a.shape[0] // 2)
    for x in range(0, max(1, a.shape[1] - step // 2), step):
        p, q = a[:, x:x + step].astype(np.float32), b[:, x:x + step].astype(np.float32)
        if max(p.std(), q.std()) >= 8 and (min(p.std(), q.std()) < 2 or np.corrcoef(p.ravel(), q.ravel())[0, 1] < 0.7):
            return False
    return True


def same_video(old: Draft, new: Draft, sounds) -> bool:
    """The same video, exported again: same length, same pictures everywhere, same sound."""
    import numpy as np
    if read_input(old.folder)["sha256"] == read_input(new.folder)["sha256"]:
        return True
    if abs(old.facts["seconds"] - new.facts["seconds"]) > 0.3 or old.facts["has_sound"] != new.facts["has_sound"]:
        return False
    if old.facts["has_sound"]:
        if sounds[0] is None or sounds[1] is None:
            return False
        a, b = (s[:RATE * 60] for s in sounds)
        quiet = max(float(np.abs(a).max(initial=0)), float(np.abs(b).max(initial=0))) < 0.01
        if not quiet and same_sound(a[:int(len(a) * 0.95)], b) is None:
            return False
    theirs = {round(f["time"], 1): f["file"] for f in new.facts["frames"]}
    pairs = [(f["file"], theirs[round(f["time"], 1)]) for f in old.facts["frames"] if round(f["time"], 1) in theirs]
    if len(pairs) < 0.8 * len(old.facts["frames"]) or not pairs:
        return False
    different = 0
    for a, b in pairs:
        x = small(old.folder / a, 160).astype(np.float32)
        y = small(new.folder / b, 160).astype(np.float32)
        if x.shape != y.shape:
            return False
        h, w = (n // 8 * 8 for n in x.shape)
        blocks = np.abs(x - y)[:h, :w].reshape(h // 8, 8, w // 8, 8).mean(axis=(1, 3))
        different += float(blocks.max()) > 25     # one small part looks different, such as changed text
    return different <= 0.1 * len(pairs)          # a cut may fall one picture earlier


def look(old: Draft, new: Draft) -> dict:
    """The slow part, done once for two drafts: where is each old finding in the new video?"""
    sounds = (read_sound(old.folder), read_sound(new.folder))
    places = {}
    for rule_id in old.results:
        item = old.proof(rule_id)
        if item is None or item.start is None:
            continue
        place = {"line": None, "sound": None, "picture": None}
        line = same_line(item, new.items)
        place["line"] = line.id if line else None
        if item.source == "speech" and sounds[0] is not None:
            place["sound"] = same_sound(sounds[0][int(item.start * RATE):int(item.end * RATE)], sounds[1])
        if item.source == "screen":
            try:
                place["picture"] = same_picture(item, old.folder, new.facts["frames"], new.folder)
            except ValueError:
                pass                              # a picture that cannot be opened proves nothing
        places[rule_id] = place
    try:
        same = same_video(old, new, sounds)
    except ValueError:
        same = False
    return {"places": places, "same_video": same}


# ---- 2. one status for each old problem or open question
def readers_worked(rule: Rule, draft: Draft) -> bool:
    state = {c.source: c.status for c in draft.coverage}
    return all(state.get(s) in ("done", "nothing") or (s == "caption" and state.get(s) == "not_given" and rule.where != ["caption"]) for s in rule.where)


def in_caption(old: Draft, new: Draft, rule_id: str) -> bool:
    return any(i is not None and i.source == "caption" for i in (old.proof(rule_id), new.proof(rule_id)))


def near_words(quote: str, items: list[Item]) -> tuple[Item, str] | None:
    """'cures' became 'cure' or 'curing', or the reader made a small mistake."""
    for old in (w for w in _words(quote) if len(w) >= 4):
        for i in items:
            for w in _words(i.text):
                if len(w) >= 3 and (fuzz.ratio(old, w) >= 70 or w[:4] == old[:4] or (len(w) >= 5 and w[:3] == old[:3])):
                    return i, w
    return None


def changed_words(a: str, b: str) -> bool:
    return _words(a) != _words(b)


def side(draft: Draft, rule_id: str) -> dict:
    """What a person sees of one draft."""
    r, item = draft.results.get(rule_id), draft.proof(rule_id)
    if r is None:
        return {}
    return {"quote": r.quote, "start": r.start, "line": item.text if item else "", "source": item.source if item else "",
            "frame": item.frame if item else None, "state": settle(r), "result": r.result, "reason": r.reason, "review": r.review}


def status(rule_id: str, old: Draft, new: Draft, seen: dict, notes: dict) -> tuple[str, str] | None:
    """(status, reason), or None: an open question that was never a problem and is now answered."""
    a, b = old.results[rule_id], new.results.get(rule_id)
    rule, first = new.rules.get(rule_id), old.rules.get(rule_id)
    if b is None or rule is None:
        return "cannot_check", say("compare.no_rule")
    known, now = settle(a) == "proven", settle(b)
    if now == "ok" and rule.needs_person and not b.review:
        now = "waiting"                           # nobody approved this rule, so it cannot prove "fixed"
    place = seen["places"].get(rule_id, {})
    if now == "proven":
        gone = a.quote and not any(find_word(a.quote, i.text) for i in new.items if i.source in rule.where)
        return "still_open", say("compare.other_words", old=a.quote, new=b.quote, at=clock(b.start)) if gone and b.quote else b.reason

    is_fault = a.quote and a.result != "met" and (rule.check in FAULT or not known)
    still = next((i for i in new.items if i.source in rule.where and find_word(a.quote, i.text)), None) if is_fault else None
    seen_again = new.proof(rule_id)
    if is_fault and not still and seen_again and seen_again.source == "gemini" and find_word(a.quote, seen_again.text):
        still = seen_again                        # only Gemini can point at it, for example a logo
    if now == "waiting":
        if still:
            return "still_open", say("compare.same_words", quote=a.quote, at=clock(still.start))
        if a.quote and rule.check in FAULT and b.result == "met" and b.quote:
            return "cannot_check", say("compare.changed_ask", old=a.quote, new=b.quote, at=clock(b.start))
        if a.quote and rule.check in FAULT:
            return "cannot_check", say("compare.gone_ask", quote=a.quote, reason=b.reason)
        return "cannot_check", b.reason

    if not known and a.result != "not_met":
        return None                               # it was only a question
    same_place = place.get("picture") if place.get("picture") is not None else place.get("sound")
    if b.review == "no_problem":
        if not known:
            return None
        if still:
            return "cannot_check", say("compare.two_answers", quote=a.quote, at=clock(still.start))
        if rule.check in FAULT and a.quote and same_place is not None:
            return "cannot_check", say("compare.same_place_person", at=clock(same_place))
        if seen["same_video"] and rule.check not in OUTSIDE and not in_caption(old, new, rule_id):
            return "cannot_check", say("compare.same_video")
        return "fixed", say("compare.person", person=notes.get(rule_id, {}).get("person", "A person"), reason=notes.get(rule_id, {}).get("reason", ""))

    # The tool alone says that it is fine. Now it must prove it.
    if first is None or first.model_dump(exclude={"version", "source", "approved_by"}) != rule.model_dump(exclude={"version", "source", "approved_by"}):
        return "cannot_check", say("compare.rule_changed")
    if rule.check not in CODE or not readers_worked(rule, new):
        return "cannot_check", say("compare.not_read")
    again = check_rule(rule, old.items, old.coverage, old.facts["seconds"])
    if again.result != "not_met":
        return "cannot_check", say("compare.old_not_found")
    if a.quote and same_place is not None and rule.check in FAULT:
        return "cannot_check", say("compare.same_place", at=clock(same_place))
    if seen["same_video"] and not in_caption(old, new, rule_id):
        return "cannot_check", say("compare.same_video")
    if b.quote and b.result == "met":
        return "fixed", say("compare.right_words", quote=b.quote, at=clock(b.start))
    if not a.quote or b.result != "met":
        return "cannot_check", say("compare.not_read")
    here = [i for i in new.items if i.source in rule.where]
    if near := near_words(a.quote, here):
        return "cannot_check", say("compare.near", quote=a.quote, near=near[1], at=clock(near[0].start))
    line = new.by_id.get(place.get("line") or "")
    if line and changed_words(old.proof(rule_id).text, line.text) and (rule.area == "rules_safety" or rule.ban_type == "claim"):
        return "cannot_check", say("compare.changed", old=old.proof(rule_id).text, new=line.text)
    return "fixed", say("compare.gone", quote=a.quote)


def is_problem(r: CheckResult | None) -> bool:
    """Proven, or found and waiting for a person."""
    return r is not None and not quiet(r) and settle(r) != "ok" and (settle(r) == "proven" or r.result == "not_met" or (r.result != "met" and r.quote != ""))


def only_question(r: CheckResult) -> bool:
    """Open in the first draft, but nothing was found there."""
    return settle(r) == "waiting" and not is_problem(r)


def new_problems(old: Draft, new: Draft, linked: set[str]) -> list[tuple[str, str]]:
    """Problems of the new draft with no open match in the old one, and why they are new."""
    out = []
    for rule_id, r in new.results.items():
        if rule_id in linked or not is_problem(r):
            continue
        before, rule = old.results.get(rule_id), new.rules[rule_id]
        if before is None or old.rules[rule_id].version != rule.version:
            why = say("compare.new_rule")
        elif before.review == "no_problem" and r.quote and clean(before.quote).lower() != clean(r.quote).lower():
            why = say("compare.new_other", old=before.quote, new=r.quote)
        elif before.review == "no_problem":
            why = say("compare.new_answered")
        elif r.quote and any(find_word(r.quote, i.text) for i in old.items if i.source in rule.where):
            why = say("compare.new_missed")
        else:
            why = say("compare.new_edit")
        out.append((rule_id, why))
    return out


def compare(old: Draft, new: Draft, seen: dict, notes: dict) -> list[dict]:
    """notes: who answered what about the new draft. Every old open check gets a row, except answered questions."""
    out, linked = [], set()
    for rule_id, r in old.results.items():
        if settle(r) == "ok" or (quiet(r) and quiet(new.results.get(rule_id))) or (only_question(r) and is_problem(new.results.get(rule_id))):
            continue                              # the second case is a new problem, see below
        linked.add(rule_id)
        answer = status(rule_id, old, new, seen, notes)
        if answer:
            place = seen["places"].get(rule_id, {})
            line = new.by_id.get(place.get("line") or "")
            at = next((t for t in (line.start if line else None, place.get("sound"), place.get("picture")) if t is not None), None)
            out.append({"rule_id": rule_id, "status": answer[0], "reason": answer[1], "old": side(old, rule_id),
                        "new": side(new, rule_id), "place": {"start": at, "line": line.text if line else ""}})
    out += [{"rule_id": i, "status": "new", "reason": why, "old": side(old, i), "new": side(new, i), "place": {"start": None, "line": ""}}
            for i, why in new_problems(old, new, linked)]
    return out


def rows(old_folder, old_results, new_folder, new_results, notes: dict) -> tuple[list[dict], bool]:
    """Look once, save it as compare.json, then only the statuses are made again after a review."""
    old, new = Draft(old_folder, old_results), Draft(new_folder, new_results)
    saved = load(new_folder, "compare")
    if saved.status != "done":
        saved = StageResult(status="done", data=look(old, new))
        save(new_folder, "compare", saved)
    return compare(old, new, saved.data, notes), saved.data["same_video"]


# ---- 3. the lines of one draft, for the page
def lines_to_show(timeline: list[dict]) -> list[dict]:
    """Speech, caption and screen text. A screen line that is read ten times is shown once, with its best reading."""
    out = [i for i in timeline if i["source"] in ("speech", "caption")]
    kept: list[dict] = []
    for i in (i for i in timeline if i["source"] == "screen" and regex.search(r"\p{L}{2}|\d{2}", i["text"])):
        same = next((k for k in kept if fuzz.ratio(k["text"].lower(), i["text"].lower()) >= 85
                     and regex.findall(r"\d", k["text"]) == regex.findall(r"\d", i["text"])), None)
        if same is None:
            kept.append(dict(i))
        elif i["readings"] > same["readings"]:
            same.update(text=i["text"], readings=i["readings"])
    return [{k: i[k] for k in ("id", "source", "start", "text")} for i in out + kept]
