# audit/child.py
"""Run one stage as its own process, and stop everything it started."""
import os
import subprocess
import sys
import time
from pathlib import Path
from audit.models import StageResult
from audit.stage import file_for, load, save

ROOT = Path(__file__).resolve().parents[1]
LOOK_SECONDS = 0.5


class Halted(Exception):
    """A person pressed Pause or Stop."""


def halted(run_dir: Path) -> bool:
    """The website's queue replaces this (api/jobs.py). Without the website, use Ctrl+C."""
    return False

if sys.platform == "win32":
    import psutil
    import win32job

    def start(command, **options):
        job = win32job.CreateJobObject(None, "")
        kind = win32job.JobObjectExtendedLimitInformation
        info = win32job.QueryInformationJobObject(job, kind)
        info["BasicLimitInformation"]["LimitFlags"] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, kind, info)
        # Start paused, join the job, then continue: nothing can escape the job.
        process = subprocess.Popen(command, creationflags=0x00000004, **options)
        try:
            win32job.AssignProcessToJobObject(job, int(process._handle))
            psutil.Process(process.pid).resume()
        except Exception:
            process.kill()
            raise
        return process, lambda: win32job.TerminateJobObject(job, 1)
else:
    import signal

    def start(command, **options):
        process = subprocess.Popen(command, start_new_session=True, **options)

        def stop():
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        return process, stop


def run_stage(stage: str, run_dir, limit_seconds: float, pass_no: int = 1) -> StageResult:
    """A crash, a timeout or a bad file becomes a clear failure."""
    run_dir = Path(run_dir).resolve()
    out = file_for(run_dir, stage, pass_no)
    out.unlink(missing_ok=True)               # never read an old answer by mistake
    log = run_dir / "logs" / f"{out.stem}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", f"audit.{stage}", str(run_dir), "--pass-no", str(pass_no)]
    env = {**os.environ, "PYTHONUTF8": "1"}   # Hindi and Telugu are safe to print
    began, error = time.time(), ""
    with open(log, "wb") as output:           # a file, not a pipe: a pipe can block
        process, stop = start(command, cwd=ROOT, env=env, stdout=output, stderr=output)
        try:
            while True:
                try:
                    if process.wait(timeout=max(0.01, min(LOOK_SECONDS, began + limit_seconds - time.time()))) != 0:
                        error = "stage stopped with an error"
                    break
                except subprocess.TimeoutExpired:
                    if halted(run_dir):
                        raise Halted(stage)
                    if time.time() - began >= limit_seconds:
                        error = f"took longer than {limit_seconds} seconds"
                        break
        finally:
            stop()                            # also stops ffmpeg and other children
            process.wait()
    if not error:
        result = load(run_dir, stage, pass_no)
        if out.exists():
            return result
        error = "stage wrote no result"
    detail = log.read_text(encoding="utf-8", errors="replace").strip()[-400:]
    failed = StageResult(status="failed", error=f"{error}. {detail}".strip(),
                         seconds=round(time.time() - began, 1))
    save(run_dir, stage, failed, pass_no)
    return failed
