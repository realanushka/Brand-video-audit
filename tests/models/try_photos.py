"""Compare the small SigLIP 2 file with the full one, and try SIFT for a logo.
Usage: try_photos.py RUN_DIR [FULL_MODEL]. No brand photo is given yet, so parts of the video's own frames act as photos."""
import json, sys, time
from pathlib import Path
import cv2
import numpy as np
import onnxruntime
ROOT = Path(__file__).resolve().parents[2]

def load(p): return cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
def look(session, picture):
    x = cv2.cvtColor(cv2.resize(picture, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    x = ((x / 255 - 0.5) / 0.5).astype(np.float32).transpose(2, 0, 1)[None]
    v = session.run(["pooler_output"], {"pixel_values": x})[0][0]
    return v / np.linalg.norm(v)

run = Path(sys.argv[1])
data = json.loads((run / "prepare.json").read_text(encoding="utf-8"))["data"]
marks = [0, *data["cuts"], data["seconds"]]
frames = [min(data["frames"], key=lambda f: abs(f["time"] - (a + b) / 2)) for a, b in zip(marks, marks[1:])][:20]
pictures = [load(run / f["file"]) for f in frames]
files = [ROOT / "models/siglip2/vision_model_quantized.onnx"] + [Path(a) for a in sys.argv[2:]]
tables = []
for f in files:
    s = onnxruntime.InferenceSession(str(f), providers=["CPUExecutionProvider"])
    if f == files[0]: print([(o.name, o.shape) for o in s.get_outputs()], [i.name for i in s.get_inputs()])
    t = time.time(); vectors = np.stack([look(s, p) for p in pictures]); print(f.name, round((time.time() - t) / len(pictures), 3), "s a picture")
    # the "photo" is the middle of the picture, turned a little and made darker
    def photo(p):
        h, w = p.shape[:2]; c = p[h // 4:3 * h // 4, w // 6:5 * w // 6]
        m = cv2.getRotationMatrix2D((c.shape[1] / 2, c.shape[0] / 2), 8, 1)
        return (cv2.warpAffine(c, m, (c.shape[1], c.shape[0]), borderMode=cv2.BORDER_REPLICATE) * 0.8).astype(np.uint8)
    q = np.stack([look(s, photo(p)) for p in pictures]); table = q @ vectors.T; tables.append(table)
    order = (-table).argsort(1)
    print("  right frame first:", sum(o[0] == i for i, o in enumerate(order)), "in first 3:", sum(i in o[:3] for i, o in enumerate(order)), "of", len(order))
if len(tables) > 1:
    a, b = tables
    print("  same first frame in both files:", int((a.argmax(1) == b.argmax(1)).sum()), "of", len(a), "| rank agreement", round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 3))
