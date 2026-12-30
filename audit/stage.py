# audit/stage.py
"""Shared start and save code, so every stage behaves the same way."""
import argparse
import os
import time
from pathlib import Path
from audit.models import CheckResult, Item, StageResult


def file_for(run_dir, stage: str, pass_no: int = 1) -> Path:
    return Path(run_dir) / (f"{stage}.json" if pass_no == 1 else f"{stage}_{pass_no}.json")


def load(run_dir, stage: str, pass_no: int = 1) -> StageResult:
    """A missing or broken file is a failed stage, never an empty success."""
    try:
        return StageResult.model_validate_json(
            file_for(run_dir, stage, pass_no).read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        return StageResult(status="failed", error=f"no valid result: {problem}"[:500])


def save(run_dir, stage: str, result: StageResult, pass_no: int = 1) -> None:
    out = file_for(run_dir, stage, pass_no)
    temp = out.with_suffix(".tmp")
    temp.write_text(result.model_dump_json(indent=1), encoding="utf-8")
    os.replace(temp, out)                     # never leaves half a file


def results_of(run_dir, stage: str, pass_no: int = 1) -> list[CheckResult]:
    return [CheckResult(**r) for r in load(run_dir, stage, pass_no).data.get("results", [])]


def all_items(run_dir, pass_no: int) -> list[Item]:
    """Pass 2 adds the close look. A closer reading replaces the older one."""
    closer = load(run_dir, "close_look").items if pass_no > 1 else []
    old = {i.replaces for i in closer if i.replaces}
    items = load(run_dir, "timeline").items
    changed = [(o, c) for c in closer for o in items if o.id == c.replaces and o.text != c.text]
    for block in (i for i in items if i.block):       # a joined block must not keep the older reading
        for first, now in changed:
            if first.start <= block.end and first.end >= block.start:
                block.text = block.text.replace(first.text, now.text)
    return [i for i in items if i.id not in old] + closer


def proof_items(run_dir, pass_no: int) -> list[Item]:
    """Everything a result may point at: our own readings, and what Gemini reported (watch.py).
    The rules use all_items, so an answer from Gemini can never pass or fail a rule by itself."""
    return all_items(run_dir, pass_no) + load(run_dir, "watch").items


def main(stage: str, work) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir")
    parser.add_argument("--pass-no", type=int, default=1)
    args = parser.parse_args()
    began = time.time()
    result = work(args.run_dir, args.pass_no)
    result.seconds = round(time.time() - began, 1)
    save(args.run_dir, stage, result, args.pass_no)
