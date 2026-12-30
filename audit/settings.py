# audit/settings.py
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = tomllib.loads((ROOT / "settings.toml").read_text(encoding="utf-8"))


def read_input(run_dir) -> dict:
    """input.json is written once by run.py: brand, brief, form, video, today, sha256."""
    return json.loads((Path(run_dir) / "input.json").read_text(encoding="utf-8"))
