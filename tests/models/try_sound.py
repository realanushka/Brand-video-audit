"""Try CED-tiny (music and sounds) and DNSMOS (voice clarity). No other model. About 1 minute."""
import subprocess, sys, time
from pathlib import Path
import numpy as np
import onnxruntime
import sherpa_onnx
ROOT = Path(__file__).resolve().parents[2]
M = ROOT / "models"

def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

tag = sherpa_onnx.AudioTagging(sherpa_onnx.AudioTaggingConfig(
    model=sherpa_onnx.AudioTaggingModelConfig(ced=str(M / "ced-tiny/model.int8.onnx"), num_threads=4), labels=str(M / "ced-tiny/class_labels_indices.csv"), top_k=527))
dns = onnxruntime.InferenceSession(str(M / "dnsmos/sig_bak_ovr.onnx"), providers=["CPUExecutionProvider"])
for name in sys.argv[1:]:
    audio, t = read(name), time.time()
    print("==", Path(name).name, round(len(audio) / 16000, 1), "s")
    for a in range(0, len(audio) - 16000, 32000):
        s = tag.create_stream(); s.accept_waveform(16000, audio[a:a + 64000])
        r = {x.name: x.prob for x in tag.compute(s)}
        top = sorted(r.items(), key=lambda x: -x[1])[:4]
        print(f"  {a/16000:5.0f}s music {r['Music']:.2f} speech {r['Speech']:.2f} |", ", ".join(f"{k} {v:.2f}" for k, v in top))
    n = int(9.01 * 16000)
    x = audio
    while len(x) < n: x = np.append(x, x)
    v = np.mean([dns.run(None, {"input_1": x[None, a:a + n]})[0][0] for a in range(0, len(x) - n + 1, 48000)], axis=0)
    print("  voice", [round(float(np.polyval(c, y)), 2) for c, y in zip(([-0.08397278, 1.22083953, 0.0052439], [-0.13166888, 1.60915514, -0.39604546], [-0.06766283, 1.11546468, 0.04602535]), v)], "(speech, background, overall)", round(time.time() - t, 1), "s", flush=True)
