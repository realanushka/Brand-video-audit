"""Test 8: a job is killed inside step 2. After a restart, step 1 must not run again."""
import os, subprocess, sys, tempfile, time
from pathlib import Path


def worker(folder: Path):
    from dbos import DBOS, DBOSConfig, SetWorkflowID
    DBOS(config=DBOSConfig(name="restart-test", application_version="flow-1",
                           system_database_url=f"sqlite:///{(folder / 'jobs.sqlite').as_posix()}",
                           run_admin_server=False))

    def note(text):
        with open(folder / "steps.txt", "a") as f:
            f.write(text + "\n")

    @DBOS.step()
    def step(n):
        note(f"start {n}")
        if n == 2 and not (folder / "crashed").exists():
            (folder / "crashed").touch()
            os._exit(9)                       # like a power cut
        note(f"end {n}")
        return n

    @DBOS.workflow(max_recovery_attempts=3)
    def audit():
        return [step(n) for n in (1, 2, 3)]

    DBOS.launch()
    with SetWorkflowID("audit-1"):
        print("result", DBOS.start_workflow(audit).get_result())
    DBOS.destroy()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        worker(Path(sys.argv[1]))
        sys.exit()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        began = time.time()
        codes = []
        for _ in range(2):
            p = subprocess.run([sys.executable, __file__, d], capture_output=True, text=True, timeout=100)
            codes.append(p.returncode)
        steps = (Path(d) / "steps.txt").read_text().splitlines()
        print("exit codes", codes, "| steps", steps, f"| {time.time() - began:.0f}s")
        good = codes == [9, 0] and steps == ["start 1", "end 1", "start 2", "start 2", "end 2", "start 3", "end 3"]
        print("PASS" if good else "FAIL\n" + p.stderr[-1500:])
