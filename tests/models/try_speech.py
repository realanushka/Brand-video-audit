"""Tests 1 to 3: speech, music-only clip, language check. Usage: try_speech.py VIDEO [HOTWORDS]"""
import sys, time
import psutil
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

RATE, PIECE = 16000, 15 * 16000


def languages(model, audio):
    n = len(audio)
    starts = {0, max(0, n // 2 - PIECE // 2), max(0, n - PIECE)}
    return [(lang, round(chance, 2)) for lang, chance, _ in
            (model.detect_language(audio[s:s + PIECE], vad_filter=True) for s in sorted(starts))]


def words(model, audio, hotwords=None):
    segments, info = model.transcribe(
        audio, language="en", temperature=0.0, vad_filter=True, word_timestamps=True,
        condition_on_previous_text=False, hotwords=hotwords)
    return list(segments), info


if __name__ == "__main__":
    began = time.time()
    model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
    audio = decode_audio(sys.argv[1])
    print(f"== {sys.argv[1]} | loaded in {time.time() - began:.0f}s | hotwords: {sys.argv[2:] or 'none'}")
    print("language:", languages(model, audio))
    began = time.time()
    segments, info = words(model, audio, sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"speech kept {info.duration_after_vad:.1f} of {info.duration:.1f}s")
    for s in segments:
        print(f"{s.start:5.1f}-{s.end:5.1f} no_speech={s.no_speech_prob:.2f} {s.text.strip()}")
    print(f"time {time.time() - began:.0f}s | peak MB {psutil.Process().memory_info().peak_wset // 2**20}")
