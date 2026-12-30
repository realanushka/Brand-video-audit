# audit/sound.py
"""Where is music? Is the voice clear? It never says whether music is allowed."""
from pathlib import Path
from audit.models import Coverage, Item, StageResult
from audit.settings import ROOT, SETTINGS
from audit.stage import load, main

RATE = 16000
SOUND = SETTINGS["sound"]
MAYBE = "quiet music may be missed"
CURVES = {"background": (-0.13166888, 1.60915514, -0.39604546)}   # from Microsoft's DNSMOS P.835 code (MIT)


def stretches(marks: list[tuple[float, float, bool]]) -> list[tuple[float, float]]:
    """Join neighbouring windows with music into one stretch."""
    out = []
    for start, end, music in marks:
        if music and out and start <= out[-1][1]:
            out[-1] = (out[-1][0], end)
        elif music:
            out.append((start, end))
    return out


def music_marks(audio) -> list[tuple[float, float, bool, float]]:
    import sherpa_onnx
    folder = ROOT / SETTINGS["models"]["music"]
    tagger = sherpa_onnx.AudioTagging(sherpa_onnx.AudioTaggingConfig(
        model=sherpa_onnx.AudioTaggingModelConfig(ced=str(folder / "model.int8.onnx"), num_threads=4),
        labels=str(folder / "class_labels_indices.csv"), top_k=527))
    step, window, out = 2 * RATE, 4 * RATE, []
    for a in range(0, max(1, len(audio) - RATE), step):
        piece = audio[a:a + window]
        stream = tagger.create_stream()
        stream.accept_waveform(RATE, piece)
        chance = {x.name: x.prob for x in tagger.compute(stream)}
        most = max(chance.get("Music", 0), chance.get("Singing", 0))
        out.append((a / RATE, (a + len(piece)) / RATE, most >= SOUND["music_chance"], round(most, 2)))
    return out


def background(audio) -> float:
    """DNSMOS: 1 = very noisy behind the voice, 5 = clean. For our own limit only; never shown as a score."""
    import numpy as np
    import onnxruntime
    session = onnxruntime.InferenceSession(str(ROOT / SETTINGS["models"]["voice_score"]), providers=["CPUExecutionProvider"])
    size = int(9.01 * RATE)
    while len(audio) < size:
        audio = np.append(audio, audio)
    raw = [session.run(None, {"input_1": audio[None, a:a + size]})[0][0][1] for a in range(0, len(audio) - size + 1, 3 * RATE)]
    return round(float(np.polyval(CURVES["background"], np.mean(raw))), 2)


def work(run_dir, pass_no):
    facts = load(run_dir, "prepare").data
    if not facts["has_sound"]:
        return StageResult(status="done", data={"music": [], "voice": "not checked: the video has no sound"},
                           coverage=[Coverage(source="sound", status="nothing", note="the video has no sound")])
    import numpy as np
    import wave
    with wave.open(str(Path(run_dir) / "audio.wav")) as file:
        audio = np.frombuffer(file.readframes(file.getnframes()), np.int16).astype(np.float32) / 32768
    if len(audio) < RATE // 2:
        return StageResult(status="done", data={"music": [], "voice": "not checked: too short"},
                           coverage=[Coverage(source="sound", status="partial", note="the sound is too short to check")])
    marks = music_marks(audio)
    music = stretches([m[:3] for m in marks])
    spoken = [i for i in load(run_dir, "speech").items]
    data = {"music": music, "windows": marks}
    if not spoken:
        data["voice"] = "not checked: no speech was read"
    elif music:
        data["voice"] = "not checked: music plays too, and that confuses this check"   # seen on Tanishq2.mp4
    else:
        data["background"] = background(audio)
        data["voice"] = "noise behind the voice" if data["background"] < SOUND["noisy_background"] else "clear enough"
    items = [Item(source="sound", start=round(a, 2), end=round(min(b, facts["seconds"]), 2), text="Music") for a, b in music]
    note = f"{'music was heard' if music else 'no clear music found'}; {MAYBE}; voice: {data['voice']}"
    return StageResult(status="done", items=items, data=data, versions={"music_model": "ced-tiny 2024-04-19", "voice_model": "DNSMOS P.835"},
                       coverage=[Coverage(source="sound", status="partial", note=note)])


if __name__ == "__main__":
    main("sound", work)
