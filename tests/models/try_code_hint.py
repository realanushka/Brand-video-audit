from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
for said in ("LOVE51", "LOVE15", "LOVE50"):
    for hint in (None, "LOVE51"):
        s, _ = m.transcribe(f"tests/media/code_{said}.wav", language="en", temperature=0.0, vad_filter=True, word_timestamps=True, condition_on_previous_text=False, hotwords=hint)
        print(f"said {said} | hint {hint} | heard:", " ".join(x.text.strip() for x in s))
