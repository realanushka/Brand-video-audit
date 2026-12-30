"""Test engine for flow.mjs: the real API, a temporary folder, and invented answers in place of the AI models."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "unit")]
import fake_engine
import uvicorn
from contextlib import nullcontext
from api import main
from audit import gemini

folder = Path(sys.argv[1])
fake_engine.install(slow=0.25)
WATCHED = {"message": "An invented main message", "sections": [{"second": 0, "purpose": "hook", "what": "a test picture"}], "shots": [{"second": 0, "what": "a test picture", "sensitive": "no"}], "opening": "yes", "brands": [], "products": [{"second": 2, "what": "an invented moment"}],
           "speech": [{"second": 0.5, "text": "Hello, this ring is lovely"}], "hard_to_read": [], "music": "yes"}


def told(file, system, question, schema, wait=0, waits=None):
    if file is None:                          # the two small questions about the words
        return {"brands": []} if "brands" in schema["properties"] else {k: {"answer": "unrelated", "item_id": "", "quote": ""} for k in question["claims"]}
    return {**WATCHED, "claims": {k: {"answer": "no", "second": 0, "proof": ""} for k in question["claims"]}}


def no_answer(*a, **k):
    raise gemini.NoAnswer("invented")


gemini.opened, gemini.ask, gemini.areas = lambda film: nullcontext({}), told, no_answer      # nothing goes to Google
main.ollama_models = lambda: {}
uvicorn.run(main.create_app(folder / "data", folder / "runs"), host="127.0.0.1", port=int(sys.argv[2]), log_level="warning")
