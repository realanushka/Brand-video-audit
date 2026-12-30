"""Phase 7: the program is killed inside every step, one audit for each step. After a restart, the audit must finish,
and no finished step may run again. Uses invented answers in place of the AI models. About 1 to 2 minutes."""
import json, os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[1] / "unit")]


def worker(folder: Path, stop_at: int):
    import fake_engine
    from audit import run
    from api import jobs, main
    from api.db import Store
    fake_engine.install()
    main.ollama_models = lambda: {}
    real, crashed = run.run_step, folder / "crashed"

    def step(n, *rest):
        with open(folder / "steps.txt", "a") as f:
            f.write(f"{n}\n")
        if n == stop_at and not crashed.exists():
            crashed.touch()
            os._exit(9)                       # like a power cut
        return real(n, *rest)
    run.run_step = step
    if stop_at == len(run.STEPS):             # the last step: saving the result
        save = jobs.save_decision

        def stop(*a, **k):
            save(*a, **k)
            if not crashed.exists():
                crashed.touch()
                os._exit(9)
        jobs.save_decision = stop
    from fastapi.testclient import TestClient
    with TestClient(main.create_app(folder / "data", folder / "runs")) as web:
        known = web.get("/api/v1/audits").json()
        if not known:
            clip = folder / "v.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=180x320:d=1:r=10", str(clip)], check=True)
            form = {"state": "draft", "speech_languages": ["en"], "text_languages": ["en"]}
            web.post("/api/v1/audits", data={"brand": "atog", "form": json.dumps(form)}, files={"video": ("v.mp4", clip.read_bytes())}).raise_for_status()
        for _ in range(400):
            [a] = web.get("/api/v1/audits").json()
            if a["status"] not in ("waiting", "running"):
                break
            time.sleep(0.1)
        rows = jobs.store.rows("SELECT COUNT(*) AS n FROM decisions")[0]["n"]
        (folder / "end.json").write_text(json.dumps([a["status"], rows]))


def one(stop_at: int) -> tuple[bool, str]:
    from audit.run import STEPS
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        codes, text = [], ""
        for _ in range(2):
            p = subprocess.run([sys.executable, str(HERE), d, str(stop_at)], capture_output=True, text=True, timeout=120)
            codes.append(p.returncode)
            text = p.stderr[-800:]
        steps = [int(x) for x in (Path(d) / "steps.txt").read_text().split()]
        want = sorted([*range(len(STEPS)), *([stop_at] if stop_at < len(STEPS) else [])])
        end = json.loads((Path(d) / "end.json").read_text()) if (Path(d) / "end.json").exists() else None
        good = codes == [9, 0] and steps == want and end == ["done", 1]
        name = STEPS[stop_at] if stop_at < len(STEPS) else "saving the result"
        return good, f"{'PASS' if good else 'FAIL'} stopped in {name}" + ("" if good else f" {codes} {steps} {end}\n{text}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        worker(Path(sys.argv[1]), int(sys.argv[2]))
        sys.exit()
    from audit.run import STEPS
    began = time.time()
    with ThreadPoolExecutor(3) as pool:       # three at a time, to keep memory free
        answers = list(pool.map(one, range(len(STEPS) + 1)))
    print("\n".join(text for _, text in answers))
    print(f"{sum(g for g, _ in answers)} of {len(answers)} passed, {time.time() - began:.0f} s")
    sys.exit(not all(g for g, _ in answers))
