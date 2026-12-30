# audit/gemini.py (the only file that talks to Google)
"""Questions about the whole video, with sound. watch.py and story.py use it. Used only if settings.toml says so AND a person allowed it for this video.
Google's page of 25 December 2026: files are uploaded first, then asked about through /v1beta/interactions."""
import json
import os
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from audit.models import Area, Check, Item, Point
from audit.rules import clean, find_word
from audit.settings import ROOT, SETTINGS
from audit.words import say

HOST = "https://generativelanguage.googleapis.com"
BUSY_WAITS = (5, 15, 30, 60)                  # seconds between the tries when Google is busy
LEFT = "at_google.json"                       # in the audit folder, while the video is at Google
TYPES = {".mp4": "video/mp4", ".mov": "video/mov"}
NO_NAMES = ("Never write who a person is, also not if you think you know a famous face. Write what is seen, such as 'a woman in a black jacket'. "
            "A person's name is allowed only inside the exact words that are said or shown. ")
WEAK = ("weak: the real weak points of this video as a short video for this brand, at most 5, the most important first. Be strict and concrete, not polite. "
        "'measured' holds times that our own tools measured. They are correct: use them, and never write something that does not fit them. Said and shown are two different things. "
        "Look at least at these: how late the brand is first said compared with the length of the video, if a viewer can tell which product is from the brand, parts that are slow or do not fit, text that is hard to read, "
        "and an end that is too short. what: the fact that is seen or heard, in one short sentence. fix: what the creator can change, in one short sentence. second: the moment where the weak point can be seen or heard, for example when a late brand name is first said. Write numbers of seconds in the sentences. "
        "Do not write that there is no next step or call to action; that has its own question. If there is no real weak point, leave the list empty. ")
MOST_WEAK = 5
SILENT = ("Nobody speaks in this video, or almost nobody. That is a normal choice for a visual ad, so judge it as a visual ad: "
          "the missing voice is not a weak point, and never ask for a voiceover. ")
ANSWER = {"type": "string", "enum": ["yes", "no", "unclear"]}


class NoAnswer(Exception):
    pass


class Busy(NoAnswer):
    """Google has a short problem, so another try makes sense."""


def key() -> str:
    file = ROOT / SETTINGS["story"]["gemini_key_file"]
    return os.environ.get("GEMINI_API_KEY", "").strip() or (file.read_text(encoding="utf-8-sig").strip() if file.is_file() else "")


def send(method: str, url: str, body=None, headers=None, wait=60):
    """Returns (JSON answer, headers). The key goes in a header, so it is never in an address or a log."""
    if not url.startswith(HOST + "/"):
        raise NoAnswer("the address is not Google's")
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    ask = urllib.request.Request(url, data=data, method=method, headers={"x-goog-api-key": key(), "Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(ask, timeout=wait) as reply:
            text = reply.read()
            return (json.loads(text) if text.strip() else {}), reply.headers
    except urllib.error.HTTPError as problem:
        reason = {400: "Google refused the request or the key", 401: "the key is wrong", 403: "the key is not allowed", 404: "the model name is wrong",
                  429: "the free or paid limit is reached"}.get(problem.code, "Google has a problem")
        raise (Busy if problem.code >= 500 else NoAnswer)(f"{reason} ({problem.code})")
    except (OSError, ValueError) as problem:
        raise NoAnswer(f"no connection or a bad answer ({type(problem).__name__})")


def upload(video: Path) -> dict:
    kind, size = TYPES.get(video.suffix.lower(), "video/mp4"), video.stat().st_size
    _, headers = send("POST", f"{HOST}/upload/v1beta/files", {"file": {"display_name": "video"}},
                      {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start", "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": kind})
    place = headers.get("x-goog-upload-url")
    if not place:
        raise NoAnswer("Google gave no place for the video")
    answer, _ = send("POST", place, video.read_bytes(), {"Content-Type": kind, "X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"}, wait=180)
    if not answer.get("file", {}).get("name"):
        raise NoAnswer("the upload did not finish")
    return {**answer["file"], "kind": kind}


def ready(file: dict, wait=120) -> dict:
    end = time.time() + wait
    while file.get("state") != "ACTIVE":
        if file.get("state") == "FAILED" or time.time() > end:
            raise NoAnswer("Google could not read the video")
        time.sleep(2)
        file = {**file, **send("GET", f"{HOST}/v1beta/{file['name']}")[0]}
    return file


def patient(work, waits=None):
    """Try again when Google is busy, each time after a longer wait."""
    for wait in BUSY_WAITS if waits is None else waits:
        try:
            return work()
        except Busy as problem:
            print(f"Google is busy, next try in {wait} s:", problem, flush=True)
            time.sleep(wait)
    return work()


def forget(run_dir, name: str = "") -> None:
    """Delete the video at Google. Without a name: one that an interrupted step left there."""
    left = Path(run_dir) / LEFT
    if name or left.exists():
        try:
            send("DELETE", f"{HOST}/v1beta/{name or json.loads(left.read_text(encoding='utf-8'))['name']}", wait=20)
            left.unlink(missing_ok=True)
        except (NoAnswer, OSError, ValueError, KeyError) as problem:
            print("the video could not be deleted at Google now; it is deleted there after 48 hours:", problem, flush=True)


def text_of(answer: dict) -> str:
    if answer.get("status") != "completed":
        raise NoAnswer(f"the answer is {answer.get('status', 'empty')}")
    return "".join(c.get("text", "") for s in answer.get("steps", []) if s.get("type") == "model_output" for c in s.get("content", []) if c.get("type") == "text")


def to_check(area: str, name: str, said: dict, items: list[Item], seconds: float, want_no: bool) -> Check:
    """A yes needs a time inside the video. The words are compared with what our own reader read."""
    title, answer = say(f"{area}.{name}"), said.get("answer")
    start, words = said.get("second"), clean(str(said.get("proof", "")))[:200]
    good_time = isinstance(start, (int, float)) and 0 <= start <= seconds
    if answer not in ("yes", "no") or (answer == "yes" and not (good_time and words)):
        return Check(key=name, name=title, state="unsure")
    state = "missing" if (answer == "yes") == want_no else "found"
    if answer == "no":
        return Check(key=name, name=title, state=state)
    read = any(i.source in ("speech", "screen") and i.start <= start + 4 and i.end >= start - 4 and find_word(words, i.text) for i in items)
    return Check(key=name, name=title, state=state, quote=words, start=float(start), read=read)


@contextmanager
def opened(video):
    """The video at Google, ready for questions. It is deleted there afterwards, also after a mistake."""
    if not key():
        raise NoAnswer("there is no key")
    file = patient(lambda: upload(Path(video)))
    left = Path(video).parent / LEFT
    try:
        left.write_text(json.dumps({"name": file["name"]}), encoding="utf-8")
        yield ready(file)
    finally:
        forget(left.parent, file["name"])                   # Google also deletes it after 48 hours


def ask(file: dict | None, system: str, question: dict, schema: dict, wait=180, waits=None) -> dict:
    """One question about an opened video, or only about words (file=None). The answer has the asked form, or there is no answer."""
    body = {
        "model": SETTINGS["story"]["gemini_model"], "store": False, "system_instruction": system,
        "input": [*([{"type": "video", "uri": file["uri"], "mime_type": file["kind"]}] if file else []), {"type": "text", "text": json.dumps(question, ensure_ascii=False)}],
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema}}
    answer, _ = patient(lambda: send("POST", f"{HOST}/v1beta/interactions", body, wait=wait), waits)
    try:
        said = json.loads(text_of(answer))
    except ValueError as problem:
        raise NoAnswer(f"the answer has the wrong form ({type(problem).__name__})")
    if not isinstance(said, dict):
        raise NoAnswer("the answer has the wrong form")
    return said


def measured(items: list[Item], own: list[str], seconds: float) -> dict:
    """What our own readers know about the times, so that Gemini does not have to guess them."""
    def first(source):
        times = [i.start for i in items if i.source == source and any(find_word(o, i.text) for o in own)]
        return round(min(times), 1) if times else "not read by our tools"
    return {"video_seconds": round(seconds, 1), "brand_first_said_at_second": first("speech"), "brand_first_shown_at_second": first("screen")}


def weak_points(said, seconds: float) -> list[Point]:
    """Gemini's ideas about what is weak. An entry without a fact, a fix or a time inside the video is left out."""
    out = []
    for x in said if isinstance(said, list) else []:
        if not isinstance(x, dict):
            continue
        what, fix = (clean(x[k])[:300].strip() if isinstance(x.get(k), str) else "" for k in ("what", "fix"))
        start = x.get("second")
        if what and fix and isinstance(start, (int, float)) and not isinstance(start, bool) and 0 <= start <= seconds:
            out.append(Point(kind=f"story_weak_{len(out) + 1}", text=fix, why=what, done=say("story_note.weak_done"), start=float(start), by_ai=True))
    return out[:MOST_WEAK]


def by() -> str:
    return f"Google Gemini ({SETTINGS['story']['gemini_model']})"


def areas(video, items: list[Item], seconds: float, own: list[str], audience: str, sure: bool, file: dict | None = None, heard: list[str] = ()) -> list[Area]:
    """Storytelling and audience fit. file: the video is already at Google (ask_gemini.py), so it is not sent again.
    heard: the sentences that Gemini heard. Without speech, the questions for a visual ad are asked."""
    from audit.story import POINTS, RULES, VISUAL, WANT_NO, area_of, cannot, is_visual
    if file is None:
        with opened(video) as file:
            return areas(video, items, seconds, own, audience, sure, file, heard)
    wanted = {a: {k: q[1].replace("Is there a line", "Is there a moment").replace("one line", "one moment") for k, q in POINTS[a].items()} for a in ("story", "audience") if a == "story" or audience}
    if visual := is_visual(items, heard):
        wanted["story"] = VISUAL
    one = {"type": "object", "properties": {"answer": ANSWER, "second": {"type": "number"}, "proof": {"type": "string"}}, "required": ["answer", "second", "proof"]}
    schema = {"type": "object", "properties": {a: {"type": "object", "properties": {k: one for k in q}, "required": list(q)} for a, q in wanted.items()}, "required": [*wanted, "weak"]}
    schema["properties"]["weak"] = {"type": "array", "items": {"type": "object", "properties": {"second": {"type": "number"}, "what": {"type": "string"}, "fix": {"type": "string"}}, "required": ["second", "what", "fix"]}}
    question = {"brand": " / ".join(own), "questions": wanted, "measured": measured(items, own, seconds), **({"audience": audience} if audience else {})}
    said = ask(file, RULES.replace("lines", "video and its words") + "Watch the whole video with sound. Answer every question. For yes, give the second where it happens and, as proof, "
               "the exact words that are said or shown there; if there are no words, say in a few words what is seen. For no, use 0 and an empty proof. If you are not sure, say unclear. " + NO_NAMES + (SILENT if visual else "") + WEAK,
               question, schema)
    try:
        checks = {a: [to_check(a, k, said[a][k], items, seconds, k in WANT_NO) for k in q] for a, q in wanted.items()}
    except (ValueError, KeyError, TypeError, AttributeError) as problem:
        raise NoAnswer(f"the answer has the wrong form ({type(problem).__name__})")
    story, weak = area_of("story", checks["story"], by(), say("story_note.visual") if visual else ""), weak_points(said.get("weak"), seconds)
    out = [story.model_copy(update={"points": [*story.points, *weak], "state": "better"}) if weak else story]
    note = say("story_note.audience" if sure else "story_note.audience_saved", audience=audience) if audience else ""
    return [*out, area_of("audience", checks["audience"], by(), note) if audience else cannot("audience", "no_audience")]
