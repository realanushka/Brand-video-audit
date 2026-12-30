# audit/run.py
"""Check one video:
    python -m audit.run --video VIDEO --brand atog --brief atog_halo_valentine --form form.json
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path
from audit import gemini
from audit.ask_gemini import needs_qwen
from audit.child import run_stage
from audit.models import Form
from audit.ollama_client import client, unload
from audit.settings import ROOT, SETTINGS
from audit.stage import load

ORDER = ["context", "prepare", "speech", "screen_text", "ask_gemini", "scene", "sound", "product", "timeline", "watch",
         "parts", "rules", "judge", "tips", "verify", "close_look"]
SECOND = ["rules", "judge", "verify"]         # again, after the close look
LAST = ["decide", "report"]
MUST_WORK = {"context", "prepare", "timeline", "rules", "verify", "decide", "report"}
USES_QWEN = {"scene", "parts", "judge", "tips", "close_look"}      # only when Gemini has not answered: see uses_qwen
STEPS = [(s, 1) for s in ORDER] + [(s, 2) for s in SECOND] + [(s, 1) for s in LAST]
KEEPS = {("parts", "judge"), ("judge", "tips")}   # the same model is needed again in a moment


def uses_qwen(stage: str, run_dir) -> bool:
    return stage in USES_QWEN and needs_qwen(stage, run_dir)


def run_step(n: int, run_dir, limits: dict):
    """Step n of STEPS. The website's queue uses this too, so both ways do the same work."""
    stage, pass_no = STEPS[n]
    result = None
    try:
        result = run_stage(stage, run_dir, limits.get(stage, limits["other"]), pass_no)
        return result
    finally:
        if stage == "ask_gemini":
            gemini.forget(run_dir)            # if the step was stopped in the middle, the video is still at Google
        fine = result is not None and result.status != "failed"
        if uses_qwen(stage, run_dir):
            following = next((s for s, _ in STEPS[n + 1:] if uses_qwen(s, run_dir)), "")
            if not (fine and pass_no == 1 and (stage, following) in KEEPS):
                unload()                      # also after a crash or timeout


def run_all(run_dir, limits: dict, stage_done=print, before_qwen=lambda: None) -> str:
    """Return 'done' or 'failed'. A failed reader does not stop the audit."""
    for n, (stage, pass_no) in enumerate(STEPS):
        if uses_qwen(stage, run_dir):
            before_qwen()                     # Ollama is started only when Qwen is really needed
        result = run_step(n, run_dir, limits)
        stage_done(stage, pass_no, result.status, result.error)
        if result.status == "failed" and stage in MUST_WORK:
            unload()
            return "failed"
    return "done"


def start_ollama(wait=120) -> bool:
    """The Ollama app does not always start its server, so we start it if needed."""
    def answers():
        try:
            client().list()
            return True
        except Exception:
            return False
    if answers():
        return True
    program = shutil.which("ollama")
    if not program:
        return False
    print("Starting Ollama. This can take 1 to 2 minutes.", flush=True)
    subprocess.Popen([program, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    end = time.time() + wait
    while time.time() < end:
        if answers():
            return True
        time.sleep(2)
    return False


def make_folder(run_dir: Path, video: Path, name: str, sha: str, brand: str, brief, form: Form, today: date, pack: dict | None = None, ask_again=()) -> None:
    """The folder that every audit starts with. pack = brand, brief and rules from the database, as they are now."""
    run_dir.mkdir(parents=True)
    copy = run_dir / f"video{video.suffix.lower()}"
    shutil.copyfile(video, copy)
    if pack is not None:
        (run_dir / "brand_photos").mkdir()
        (run_dir / "pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "input.json").write_text(json.dumps({
        "video": copy.name, "original_name": name, "sha256": sha, "brand": brand, "brief": brief,
        "form": form.model_dump(mode="json"), "today": today.isoformat(), "ask_again": list(ask_again)}, ensure_ascii=False, indent=1), encoding="utf-8")


def new_run(video: Path, brand: str, brief, form: Form, today: date) -> Path:
    """Copy the video and write input.json. Bad input stops here, before any slow work."""
    from audit.brands import load_brand, load_brief, rules_for
    if not video.is_file():
        raise ValueError(f"no video at {video}")
    if video.suffix.lower().lstrip(".") not in SETTINGS["upload"]["types"]:
        raise ValueError(f"use one of these file types: {', '.join(SETTINGS['upload']['types'])}")
    rules_for(load_brand(brand), load_brief(brief) if brief else None, form, today)
    proofs = [Path(p) for p in form.proof_files]
    lost = [p.name for p in proofs if not p.is_file()]
    if lost:
        raise ValueError(f"cannot find the proof file: {', '.join(lost)}")
    run_dir = ROOT / SETTINGS["folders"]["runs"] / f"{datetime.now():%Y%m%d-%H%M%S}-{brand}"
    with open(video, "rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    make_folder(run_dir, video, video.name, sha, brand, brief, form, today)
    for n, p in enumerate(proofs):            # kept for a person; the tool never reads them
        (run_dir / "proof").mkdir(exist_ok=True)
        shutil.copyfile(p, run_dir / "proof" / f"{n + 1}_{p.name}")
    return run_dir


def command_line() -> int:
    p = argparse.ArgumentParser(description="Check one creator video for one brand.")
    p.add_argument("--video", type=Path, required=True)
    p.add_argument("--brand", required=True, help="atog, moi_soi or tanishq")
    p.add_argument("--brief", help="name of a file in brands/briefs, without .json")
    p.add_argument("--form", type=Path, help="answers the video cannot show")
    args = p.parse_args()
    try:
        answers = json.loads(args.form.read_text(encoding="utf-8-sig")) if args.form else {
            "state": "draft", "speech_languages": ["en"], "text_languages": ["en"]}
        run_dir = new_run(args.video, args.brand, Path(args.brief).stem if args.brief else None,
                          Form(**answers), date.today())
    except (OSError, ValueError) as problem:
        print(f"Cannot start: {problem}")
        return 2
    ready = []

    def before_qwen():
        if not ready:
            ready.append(start_ollama())
            print("Qwen on this PC does this work." if ready[0] else "Ollama did not start. The AI checks of this PC will not work; the rest continues.", flush=True)
    print(f"Audit folder: {run_dir}", flush=True)
    began = last = time.time()

    def done(stage, pass_no, status, error):
        nonlocal last
        print(f"  {stage + (' (again)' if pass_no > 1 else ''):20} {status:8} {time.time() - last:5.0f} s"
              + (f"  {error[:200]}" if error else ""), flush=True)
        last = time.time()
    status = run_all(run_dir, SETTINGS["limits_seconds"], done, before_qwen)
    minutes = (time.time() - began) / 60
    if status != "done":
        print(f"The audit FAILED after {minutes:.1f} minutes. There is no decision. See {run_dir / 'logs'}")
        return 1
    answer = load(run_dir, "decide").data
    print(f"\nDecision: {answer['decision']} | must fix {answer['must_fix']} | waiting for a person "
          f"{answer['waiting']} | finished {answer['checks_done']} of {answer['checks_total']} checks | {minutes:.1f} minutes")
    print(f"Open this file: {run_dir / 'report.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(command_line())
