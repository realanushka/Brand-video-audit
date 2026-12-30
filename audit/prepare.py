# audit/prepare.py
"""Check the video, then take out sound, cuts and frames with their real times."""
import json
import re
import subprocess
from pathlib import Path
import cv2
import numpy as np
from audit.models import StageResult
from audit.settings import SETTINGS, read_input
from audit.stage import main

FRAMES, UPLOAD = SETTINGS["frames"], SETTINGS["upload"]


def command(*args) -> str:
    done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(f"{args[0]} failed: {done.stderr.strip()[-300:]}")
    return done.stdout + done.stderr


def probe(video: Path) -> dict:
    data = json.loads(command("ffprobe", "-v", "quiet", "-print_format", "json",
                              "-show_format", "-show_streams", str(video)))
    kinds = [s["codec_type"] for s in data["streams"] if not s.get("disposition", {}).get("attached_pic")]
    if "video" not in kinds:
        raise ValueError("this file has no picture")
    seconds = float(data["format"].get("duration") or 0)
    if not 0 < seconds <= UPLOAD["max_seconds"]:
        raise ValueError(f"the video is {seconds:.0f} s long; the limit is {UPLOAD['max_seconds']} s")
    if video.stat().st_size > UPLOAD["max_mb"] * 1024 * 1024:
        raise ValueError(f"the file is larger than {UPLOAD['max_mb']} MB")
    return {"seconds": seconds, "has_sound": "audio" in kinds}


def sound(video: Path, wav: Path, seconds: float) -> dict:
    command("ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", "0:a:0", "-vn", "-ac", "1",
            "-ar", "16000", str(wav))
    log = command("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0", "-af",
                  f"silencedetect=n=-35dB:d={SETTINGS['tips']['silence_seconds']},ebur128", "-f", "null", "-")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", log)] + [seconds]
    loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return {"silences": [[max(0.0, a), min(b, seconds)] for a, b in zip(starts, ends)],
            "loudness": float(loud[-1]) if loud else None}


def find_cuts(video: Path) -> list[float]:
    from scenedetect import ContentDetector, detect
    scenes = detect(str(video), ContentDetector())
    return [round(a.seconds, 3) for a, _ in scenes[1:]]


def wanted_times(seconds: float, cuts: list[float]) -> list[float]:
    early = FRAMES["opening_seconds"]
    times = {round(i / FRAMES["opening_per_second"], 3) for i in range(int(early * FRAMES["opening_per_second"]))}
    times |= {round(i / FRAMES["per_second"], 3) for i in range(int(seconds * FRAMES["per_second"]) + 1)}
    times |= {round(c + 0.1, 3) for c in cuts}
    return sorted(t for t in times if t < seconds)


def edges(small) -> np.ndarray:
    """How much sharp detail is in each of 16 x 9 fields. New text makes it jump."""
    strong = (np.abs(cv2.Sobel(small, cv2.CV_16S, 1, 0)) > 120).astype(np.float32)
    return cv2.resize(strong, (9, 16), interpolation=cv2.INTER_AREA)


def take_frames(video: Path, folder: Path, seconds: float, cuts: list[float]):
    """Read every picture once. Save the planned ones, and any with sudden new detail."""
    folder.mkdir(exist_ok=True)
    plan, saved, alerts, capped = wanted_times(seconds, cuts), [], [], False
    most = max(3, int(seconds * FRAMES["scan_extra_per_second"]))
    film = cv2.VideoCapture(str(video))
    base = before = None
    steady = np.zeros((16, 9), int)
    index, first = 0, None
    while True:
        ok, picture = film.read()
        if not ok:
            break
        t = film.get(cv2.CAP_PROP_POS_MSEC) / 1000
        first = t if first is None else first
        t -= first
        now = edges(cv2.resize(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), (270, 480)))
        due = False
        while index < len(plan) and plan[index] <= t + 0.001:
            due, index = True, index + 1
        alert = False
        if base is not None and not due:
            new = (now - base > 0.10) & (np.abs(now - before) < 0.03)
            steady = np.where(new, steady + 1, 0)
            if (steady >= 3).sum() >= 2:
                alert, capped = len(alerts) < most, capped or len(alerts) >= most
        if due or alert or not saved:
            side = max(picture.shape[:2])
            if side > FRAMES["longest_side"]:
                k = FRAMES["longest_side"] / side
                picture = cv2.resize(picture, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            name = f"{len(saved):04d}.jpg"
            good, data = cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if not good:
                raise RuntimeError("could not save a frame")
            data.tofile(folder / name)        # works with any letters in the path
            saved.append({"time": round(t, 3), "file": f"frames/{name}"})
            if alert:
                alerts.append(round(t, 3))
            base, steady = now, np.zeros((16, 9), int)
        before = now
    film.release()
    if not saved:
        raise RuntimeError("no picture could be read from this video")
    return saved, alerts, capped


def work(run_dir, pass_no):
    run_dir = Path(run_dir)
    video = run_dir / read_input(run_dir)["video"]
    facts = probe(video)
    if facts["has_sound"]:
        facts |= sound(video, run_dir / "audio.wav", facts["seconds"])
    else:
        facts |= {"silences": [], "loudness": None}
    facts["cuts"] = find_cuts(video)
    frames, alerts, capped = take_frames(video, run_dir / "frames", facts["seconds"], facts["cuts"])
    read_to = frames[-1]["time"]
    return StageResult(status="done", data={**facts, "frames": frames, "scan_alerts": alerts, "scan_capped": capped,
                                            "picture_complete": read_to >= facts["seconds"] - 1.5})


if __name__ == "__main__":
    main("prepare", work)
