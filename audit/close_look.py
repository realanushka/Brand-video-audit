# audit/close_look.py
"""Read key screen text again: larger, and from more pictures of the video."""
import os
from collections import Counter
from pathlib import Path
import regex
from rapidfuzz import fuzz
from audit.models import Item, StageResult
from audit.rules import clean
from audit.settings import SETTINGS, read_input
from audit.stage import load, main, results_of

MOST, PICTURES = 8, 5                         # moments in one video; pictures for each


def key_items(items: list[Item], answers, logo_ids) -> list[Item]:
    """Proof first, then codes, prices and offers."""
    pieces = [i for i in items if i.source == "screen" and i.box and not i.block]
    by_id = {i.id: i for i in items}
    out = []
    for a in answers:
        proof = by_id.get(a.proof_id or "")
        if proof is not None and proof.source == "screen":
            out += [proof] if proof in pieces else [
                p for p in pieces if len(p.text) >= 3 and p.text in proof.text and p.start <= proof.end and p.end >= proof.start]
    out += [p for p in pieces if p.id not in logo_ids
            and regex.search(r"(?=\w*\d)(?=\w*\p{L})\w{5,}|[%₹$]|\d{3}", p.text)]
    return list({i.id: i for i in out}.values())


def times_for(item: Item, seconds: float) -> list[float]:
    """Inside the time it was seen, plus up to 1 second on both sides for very short text."""
    more = SETTINGS["frames"]["close_look_seconds"] if item.end - item.start < 1 else 0
    a, b = max(0.0, item.start - more), min(max(0.0, seconds - 0.05), item.end + more)
    return sorted({round(a + (b - a) * n / (PICTURES + 1), 3) for n in range(1, PICTURES + 1)} | {item.start})


def settle(item: Item, readings: list[dict], number: int):
    """One new item, or None: then the first reading stays."""
    good = [r for r in readings if r["score"] >= 0.5 and fuzz.ratio(r["text"].lower(), item.text.lower()) >= 60]
    if len(good) < 2:
        return None
    count = Counter(clean(r["text"]).lower() for r in good)
    key, n = count.most_common(1)[0]
    if len(key) < 0.8 * len(clean(item.text)):
        return None                           # only a part of the line was read
    if n < 2 or n * 2 <= len(good):
        return None                           # the closer readings do not agree with each other
    best = max((r for r in good if clean(r["text"]).lower() == key), key=lambda r: r["score"])
    agrees = key == clean(item.text).lower()
    return Item(id=f"K{number}", source="screen", start=item.start, end=item.end, text=clean(best["text"]),
                readings=item.readings + n if agrees else 1,      # two different readings: a person looks
                frame=item.frame, box=item.box, replaces=item.id)


def work(run_dir, pass_no):
    run_dir = Path(run_dir)
    timeline, facts = load(run_dir, "timeline"), load(run_dir, "prepare").data
    chosen = key_items(timeline.items, results_of(run_dir, "verify"), set(timeline.data.get("logo_ids", [])))
    left, chosen = chosen[MOST:], chosen[:MOST]
    if not chosen:
        return StageResult(status="done", data={"moments": [], "left": 0})

    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    import cv2
    import paddleocr
    names = SETTINGS["models"]
    reader = paddleocr.PaddleOCR(
        text_detection_model_name=names["text_detect"], text_recognition_model_name=names["text_read_en"],
        use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False,
        device="cpu", enable_mkldnn=True)
    film = cv2.VideoCapture(str(run_dir / read_input(run_dir)["video"]))
    items, moments = [], []
    for item in chosen:
        readings = []
        for t in times_for(item, facts["seconds"]):
            film.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, picture = film.read()
            if not ok:
                continue
            high, wide = picture.shape[:2]
            k = max(1.0, max(high, wide) / SETTINGS["frames"]["longest_side"])   # the box is from the smaller saved frame
            x1, y1, x2, y2 = (v * k for v in item.box)
            tall = y2 - y1
            part = picture[int(max(0, y1 - tall)):int(min(high, y2 + tall)), int(max(0, x1 - 2 * tall)):int(min(wide, x2 + 2 * tall))]
            if part.size == 0:
                continue
            grow = min(4.0, max(1.0, 64 / max(tall, 1)), 1600 / max(part.shape[:2]))
            if grow > 1:
                part = cv2.resize(part, None, fx=grow, fy=grow, interpolation=cv2.INTER_CUBIC)
            result = reader.predict(part)[0]
            near = [(fuzz.ratio(x.lower(), item.text.lower()), x, float(s)) for x, s in zip(result["rec_texts"], result["rec_scores"])]
            if near:
                _, text, score = max(near)
                readings.append({"time": t, "text": text, "score": round(score, 2)})
        new = settle(item, readings, len(items) + 1)
        if new:
            items.append(new)
        moments.append({"id": item.id, "first": item.text, "closer": new.text if new else None, "readings": readings})
        print(item.id, item.text, "->", new.text if new else "no agreement, the first reading stays", flush=True)
    film.release()
    return StageResult(status="done", items=items, data={"moments": moments, "left": len(left)})


if __name__ == "__main__":
    main("close_look", work)
