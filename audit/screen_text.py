# audit/screen_text.py
"""Read text in the saved frames and join the same text seen in several frames."""
import hashlib
import os
from collections import Counter
from pathlib import Path
import regex
from rapidfuzz import fuzz
from audit.models import Coverage, Item, StageResult
from audit.rules import clean
from audit.settings import SETTINGS
from audit.stage import load, main

GOOD, GAP = 0.5, 1.3                          # lowest score used; seconds a text may be missed


def digits(text: str) -> list[str]:
    return regex.findall(r"\d+", text)


def near(a, b) -> bool:
    """Is the box in about the same place? Boxes are [left, top, right, bottom]."""
    tall = max(a[3] - a[1], b[3] - b[1], 1)
    return abs((a[1] + a[3]) - (b[1] + b[3])) / 2 < 1.5 * tall and min(a[2], b[2]) > max(a[0], b[0])


def same(a: str, b: str) -> bool:
    """Texts with different numbers are never the same text."""
    return digits(a) == digits(b) and fuzz.ratio(a.lower(), b.lower()) >= 80


def join(readings: list[dict]) -> list[Item]:
    """readings: time, text, score, box, frame; in order of time."""
    tracks = []
    for r in readings:
        for track in reversed(tracks):
            last = track[-1]
            if 0 < r["time"] - last["time"] <= GAP and near(r["box"], last["box"]) \
                    and any(same(r["text"], x["text"]) for x in track[-3:]):
                track.append(r)
                break
        else:
            tracks.append([r])
    items = []
    for track in tracks:
        count = Counter(clean(x["text"]).lower() for x in track)
        top = max(count, key=lambda k: (count[k], max(x["score"] for x in track if clean(x["text"]).lower() == k)))
        for key, n in count.items():
            if key != top and n < 2:
                continue                      # a single odd reading of a text we already have
            mine = [x for x in track if clean(x["text"]).lower() == key]
            best = max(mine, key=lambda x: x["score"])
            shown = track if key == top else mine
            items.append(Item(source="screen", start=shown[0]["time"], end=shown[-1]["time"], text=clean(best["text"]),
                              readings=n, frame=best["frame"], box=best["box"]))
    return sorted(items, key=lambda i: i.start)


def beside(a, b) -> bool:
    """The same row with a small gap, or the next row of the same text block."""
    tall = min(a[3] - a[1], b[3] - b[1])
    row = abs((a[1] + a[3]) - (b[1] + b[3])) / 2 < 0.6 * tall
    if row:
        return max(a[0], b[0]) - min(a[2], b[2]) < 2 * tall
    return max(a[1], b[1]) - min(a[3], b[3]) < 1.2 * tall and min(a[2], b[2]) > max(a[0], b[0])


def reading_order(items: list[Item]) -> list[Item]:
    rows = []
    for i in sorted(items, key=lambda i: i.box[1] + i.box[3]):
        if rows and abs(sum(rows[-1][0].box[1::2]) - sum(i.box[1::2])) / 2 < 0.6 * (i.box[3] - i.box[1]):
            rows[-1].append(i)
        else:
            rows.append([i])
    return [i for row in rows for i in sorted(row, key=lambda i: i.box[0])]


def blocks(items: list[Item]) -> list[Item]:
    """Join neighbours on screen at the same time. 'premature' + 'ejaculation' must be found."""
    made = {}
    for t in sorted({i.start for i in items}):
        left = [n for n, i in enumerate(items) if i.start <= t <= i.end]
        while left:
            group, queue = [], [left.pop(0)]
            while queue:
                n = queue.pop()
                group.append(n)
                near_by = [m for m in left if beside(items[n].box, items[m].box)]
                left = [m for m in left if m not in near_by]
                queue += near_by
            if len(group) > 1:
                made[tuple(sorted(group))] = [items[n] for n in group]
    out = []
    for group in made.values():
        ordered = reading_order(group)
        out.append(Item(source="screen", block=True, start=max(i.start for i in group), end=min(i.end for i in group),
                        text=" ".join(i.text for i in ordered), readings=min(i.readings for i in group),
                        frame=max(group, key=lambda i: i.start).frame))
    return out


def fingerprint(folder: Path) -> str:
    file = folder / "inference.pdiparams"
    return hashlib.sha256(file.read_bytes()).hexdigest()[:12] if file.exists() else "unknown"


def work(run_dir, pass_no):
    run_dir = Path(run_dir)
    form, facts = load(run_dir, "context").data["form"], load(run_dir, "prepare").data
    others = [x for x in form["text_languages"] if x.lower() != "en"]

    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    import cv2
    import numpy as np
    import paddleocr
    names = SETTINGS["models"]
    reader = paddleocr.PaddleOCR(
        text_detection_model_name=names["text_detect"], text_recognition_model_name=names["text_read_en"],
        use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False,
        device="cpu", enable_mkldnn=True)
    readings, unread, before, still, lines = [], [], None, 0, []
    for frame in facts["frames"]:
        picture = cv2.imdecode(np.fromfile(run_dir / frame["file"], np.uint8), cv2.IMREAD_COLOR)
        small = cv2.resize(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), (270, 480)).astype(np.int16)
        still = still + 1 if before is not None and np.abs(small - before).max() < 12 else 0
        fresh = still < 3                     # a frozen picture: 3 readings are enough
        if fresh:
            result = reader.predict(picture)[0]
            lines = [(t, float(s), [int(v) for v in b]) for t, s, b in
                     zip(result["rec_texts"], result["rec_scores"], result["rec_boxes"]) if t.strip()]
            before = small
        for text, score, box in lines:
            row = {"time": frame["time"], "text": text, "score": score, "box": box, "frame": frame["file"]}
            if score >= GOOD:
                readings.append(row)
            elif box[2] - box[0] > 4 * (box[3] - box[1]):
                unread.append(row)            # a long line that could not be read, maybe another script
    notes = []
    if others:
        notes.append(f"the form lists {', '.join(others)}; Version 1 reads English text only")
    hard = [u for u in unread if sum(near(u["box"], v["box"]) and abs(u["time"] - v["time"]) <= GAP for v in unread) >= 2]
    if hard:
        notes.append(f"some text could not be read, first at {hard[0]['time']:.0f} s")
    if facts["scan_capped"]:
        notes.append("many fast changes: a very short text may be missed")
    if not facts["picture_complete"]:
        notes.append("the end of the picture could not be read")
    items = join(readings)
    items = sorted(items + blocks(items), key=lambda i: i.start)
    status = "partial" if notes else ("done" if items else "nothing")
    home = Path(os.environ.get("PADDLE_PDX_CACHE_HOME", Path.home() / ".paddlex")) / "official_models"
    return StageResult(
        status="done", items=items, coverage=[Coverage(source="screen", status=status, note="; ".join(notes))],
        data={"frames_read": len(facts["frames"])},
        versions={"paddleocr": paddleocr.__version__,
                  **{names[k]: fingerprint(home / names[k]) for k in ("text_detect", "text_read_en")}})


if __name__ == "__main__":
    main("screen_text", work)
