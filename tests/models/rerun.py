"""Run some stages again on an old audit. Usage: rerun.py RUN_DIR STAGE [STAGE:2 ...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from audit.child import run_stage
from audit.ollama_client import unload
for name in sys.argv[2:]:
    stage, _, n = name.partition(":")
    r = run_stage(stage, sys.argv[1], 1200, int(n or 1))
    print(name, r.status, r.seconds, r.error, flush=True)
    if stage in ("scene", "judge", "tips", "close_look"):
        unload()
    if r.status == "failed":
        sys.exit("stopped: later stages would work with missing results")
