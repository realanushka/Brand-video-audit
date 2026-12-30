"""Test 2b: words in a song. Compare the voice filter on and off. Usage: try_song.py FILE [FILE ...]"""
import sys
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
for path in sys.argv[1:]:
    audio = decode_audio(path)
    for voice_filter in (True, False):
        segments, info = model.transcribe(audio, language="en", temperature=0.0, vad_filter=voice_filter,
                                          word_timestamps=True, condition_on_previous_text=False)
        print(f"== {path.split('/')[-1]} | voice filter {voice_filter} | kept {info.duration_after_vad:.1f} of {info.duration:.1f}s")
        for s in segments:
            print(f"   {s.start:5.1f}-{s.end:5.1f} no_speech={s.no_speech_prob:.2f} logprob={s.avg_logprob:.2f} words={len(s.words)} {s.text.strip()[:45]}")
