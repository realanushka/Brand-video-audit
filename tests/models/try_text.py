"""Test 4: screen text. Usage: try_text.py IMAGE [IMAGE ...]"""
import sys, time
import cv2, psutil
from paddleocr import PaddleOCR

began = time.time()
reader = PaddleOCR(text_detection_model_name="PP-OCRv5_mobile_det",
                   text_recognition_model_name="en_PP-OCRv5_mobile_rec",
                   use_doc_orientation_classify=False, use_doc_unwarping=False,
                   use_textline_orientation=False, device="cpu", enable_mkldnn=True)
print(f"loaded in {time.time() - began:.0f}s", flush=True)
total = 0
for path in sys.argv[1:]:
    began = time.time()
    result = reader.predict(cv2.imread(path))[0]
    seconds = time.time() - began
    total += seconds
    print(path.replace("\\", "/").split("/")[-1], f"{seconds:.1f}s",
          [(t, round(float(s), 2)) for t, s in zip(result["rec_texts"], result["rec_scores"])], flush=True)
print(f"average {total / len(sys.argv[1:]):.1f}s a frame | peak MB {psutil.Process().memory_info().peak_wset // 2**20}")
