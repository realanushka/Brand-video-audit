"""Test 3: only English may continue. Usage: try_language.py FILE [FILE ...]"""
import sys
from pathlib import Path
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from faster_whisper.vad import collect_chunks, get_speech_timestamps

import numpy as np
model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
for path in sys.argv[1:]:
    audio = decode_audio(path)
    spoken = [audio[c["start"]:c["end"]] for c in get_speech_timestamps(audio)]
    speech = np.concatenate(spoken) if spoken else audio[:0]
    n, piece = len(speech), 15 * 16000
    if n < 16000:
        print(f"{Path(path).name:25} no clear speech ({n / 16000:.1f}s) -> not checked for language")
        continue
    starts = sorted({0, max(0, n // 2 - piece // 2), max(0, n - piece)})
    found = [model.detect_language(speech[s:s + piece])[:2] for s in starts]
    ok = all(lang == "en" and chance >= 0.5 for lang, chance in found)
    print(f"{Path(path).name:25} {[(l, round(c, 2)) for l, c in found]} -> {'continue' if ok else 'wrong_language'}", flush=True)
