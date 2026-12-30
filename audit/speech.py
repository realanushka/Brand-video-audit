# audit/speech.py
"""Write down what is said. English only in Version 1. One reader, so a person still listens."""
from pathlib import Path
import regex
from audit.models import Coverage, Item, StageResult
from audit.settings import SETTINGS
from audit.stage import load, main

RATE, PIECE = 16000, 15 * 16000
LIMIT = SETTINGS["speech"]["no_speech_limit"]


def join_spelling(text: str) -> str:
    """The model writes a spelled code as L-O-V-E-1-5. Make it LOVE15."""
    return regex.sub(r"(?<![\w-])(?:\w-){2,}\w(?![\w-])", lambda m: m.group().replace("-", ""), text)


def clock(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def languages(model, speech) -> list:
    n = len(speech)
    starts = sorted({0, max(0, n // 2 - PIECE // 2), max(0, n - PIECE)})
    return [(a, round(float(b), 2)) for a, b, _ in (model.detect_language(speech[s:s + PIECE]) for s in starts)]


def sentences(segments) -> list[Item]:
    """Short lines with exact times: a new line after . ? ! or a pause."""
    items, line = [], []

    def close():
        text = join_spelling("".join(w.word for w in line).strip())
        if text:
            items.append(Item(source="speech", start=round(float(line[0].start), 2),
                              end=round(float(line[-1].end), 2), text=text))
        line.clear()
    for s in segments:
        for w in s.words:
            if line and w.start - line[-1].end > 0.8:
                close()
            line.append(w)
            if w.word.strip().endswith((".", "?", "!")):
                close()
        if line:
            close()
    return items


def extra_words(second, first) -> list:
    """Words the second listen found where the first one heard nothing, for example in a song."""
    def known(t):
        return any(s.start - 0.3 <= t <= s.end + 0.3 for s in first)
    found = []
    for s in second:
        new = [w for w in s.words if not known((w.start + w.end) / 2)]
        if len(new) >= 3 and s.no_speech_prob < LIMIT:
            found.append({"start": round(float(new[0].start), 1), "end": round(float(new[-1].end), 1),
                          "text": "".join(w.word for w in new).strip()})
    return found


def answer(status, note="", items=(), **data):
    return StageResult(status="done", items=list(items), data=data,
                       coverage=[Coverage(source="speech", status=status, note=note)])


def work(run_dir, pass_no):
    context, facts = load(run_dir, "context").data, load(run_dir, "prepare").data
    if not facts["has_sound"]:
        return answer("nothing", "the video has no sound")
    others = [x for x in context["form"]["speech_languages"] if x.lower() != "en"]
    if others:
        return answer("wrong_language", f"the form lists {', '.join(others)}; Version 1 reads English only")

    import numpy as np
    from faster_whisper import WhisperModel, __version__
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import get_speech_timestamps
    size = SETTINGS["models"]["speech_en"]
    model = WhisperModel(size, device="cpu", compute_type="int8", local_files_only=True)
    audio = decode_audio(str(Path(run_dir) / "audio.wav"))
    pieces = [audio[c["start"]:c["end"]] for c in get_speech_timestamps(audio)]
    speech = np.concatenate(pieces) if pieces else audio[:0]
    found = languages(model, speech) if len(speech) >= RATE else []
    versions = {"faster-whisper": __version__, "speech_model": size}
    if any(lang != "en" or chance < SETTINGS["speech"]["language_chance"] for lang, chance in found):
        result = answer("wrong_language", f"the speech does not sound like clear English: {found}", languages=found)
        result.versions = versions
        return result

    def listen(voice_filter):
        segments, _ = model.transcribe(
            audio, language="en", temperature=0.0, vad_filter=voice_filter, word_timestamps=True,
            condition_on_previous_text=False, hotwords=", ".join(context["hints"]) or None)
        return [s for s in segments if s.text.strip()]
    heard = listen(True)
    first = [s for s in heard if s.no_speech_prob < LIMIT]
    doubtful = [{"start": round(float(s.start), 1), "text": s.text.strip()} for s in heard if s not in first]
    songs = extra_words(listen(False), first)
    items = sentences(first)
    notes = []
    if songs:
        notes.append("possible words in the music at " + ", ".join(clock(x["start"]) for x in songs) + "; please listen")
    if doubtful:
        notes.append("an unclear sound at " + ", ".join(clock(x["start"]) for x in doubtful))
    status = "partial" if notes else ("done" if items else "nothing")
    result = answer(status, "; ".join(notes) or ("" if items else "no speech was found"), items,
                    languages=found, possible_words=songs, doubtful=doubtful)
    result.versions = versions
    return result


if __name__ == "__main__":
    main("speech", work)
