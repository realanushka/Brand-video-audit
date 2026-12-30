# tests/unit/fake_engine.py
"""Runs the real code stages, and gives invented answers in place of the AI models. Fast, and no Ollama."""
import importlib
import time
from pathlib import Path
from audit import gemini, run, story, tips
from audit.models import Coverage, Item, StageResult
from audit.settings import read_input
from audit.ask_gemini import needs_qwen
from audit.stage import save

CODE = {"context", "ask_gemini", "timeline", "watch", "rules", "tips", "verify", "decide", "report"}

REAL_WITH_GEMINI = {"scene", "parts", "judge"}      # with Gemini's answer these need no model


def done(items=(), source=None, **data):
    return StageResult(status="done", items=list(items), data=data, coverage=[Coverage(source=source, status="done")] if source else [])


def answer(stage, run_dir):
    second = "draft 2" in read_input(run_dir)["original_name"]      # the corrected video says other words
    if stage == "prepare":
        (Path(run_dir) / "frames").mkdir(exist_ok=True)
        (Path(run_dir) / "frames" / "0000.jpg").write_bytes(b"picture")
        return done(seconds=10.0, has_sound=True, silences=[], loudness=-14.0, cuts=[], frames=[{"time": 0.0, "file": "frames/0000.jpg"}])
    return {
        "speech": done([Item(source="speech", start=0.5, end=2, text="Hello, this ring is so quiet" if second else "Hello, this ring is lovely")], "speech"),
        "screen_text": done([Item(source="screen", start=3, end=6, text="soft and light", readings=4, frame="frames/0000.jpg"),
                             Item(source="screen", start=7, end=9, text="it can vibrate", readings=4, frame="frames/0000.jpg")] if second else
                            [Item(source="screen", start=3, end=6, text="this cures pain", readings=4, frame="frames/0000.jpg")], "screen"),
        "scene": done([], "visual"), "sound": done([], "sound", music=[], voice="clear enough"),
        "product": done(product="unknown", photos=0, logos=0, closest=[], logo_at=[]),
        "parts": done(parts=[{"name": "opening", "start": 0, "end": 10}], note="n"), "judge": done(results=[]),
        "close_look": done(),
    }[stage]


def fake(fail=(), slow=0.0):
    def run_stage(stage, run_dir, limit, pass_no=1):
        time.sleep(slow)
        result = StageResult(status="failed", error="invented") if stage in fail else \
            importlib.import_module(f"audit.{stage}").work(run_dir, pass_no) if stage in CODE or (stage in REAL_WITH_GEMINI and not needs_qwen(stage, run_dir)) else answer(stage, run_dir)
        save(run_dir, stage, result, pass_no)
        return result
    return run_stage


def no_google(*a, **k):
    raise gemini.NoAnswer("a test never talks to Google")


def install(patch=setattr, **options):
    patch(run, "run_stage", fake(**options))
    patch(tips, "ask", lambda *a, **k: None)
    patch(story, "ask", lambda *a, **k: None)     # never the real Qwen in a test
    patch(gemini, "send", no_google)
    patch(run, "unload", lambda: None)
    patch(run, "start_ollama", lambda *a: True)
