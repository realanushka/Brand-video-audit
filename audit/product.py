# audit/product.py
"""Find the moments that look most like the brand's own photos. It never says 'this is the right product'.
Photos go in brands/photos/BRAND/PRODUCT/ and logos in brands/photos/BRAND/logo/."""
import shutil
from pathlib import Path
from audit.models import StageResult
from audit.settings import ROOT, SETTINGS, read_input
from audit.stage import load, main

PHOTOS = ROOT / "brands" / "photos"
KINDS = {".jpg", ".jpeg", ".png", ".webp"}


def folder_name(text: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in text.lower()).strip("_")


def photos_of(brand: str, product: str, root: Path = PHOTOS) -> list[Path]:
    folder = root / brand / folder_name(product)
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in KINDS) if folder_name(product) and folder.is_dir() else []


def picture(path: Path):
    import cv2
    import numpy as np
    out = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if out is None:
        raise ValueError(f"cannot open the picture {path.name}")
    return out


def pieces(image) -> list:
    """The whole frame and five overlapping parts, so a small product is not lost."""
    h, w = image.shape[:2]
    a, b = int(h * 0.6), int(w * 0.6)
    return [image] + [image[y:y + a, x:x + b] for y, x in ((0, 0), (0, w - b), (h - a, 0), (h - a, w - b), ((h - a) // 2, (w - b) // 2))]


def vectors(session, images):
    import cv2
    import numpy as np
    out = []
    for image in images:
        x = cv2.cvtColor(cv2.resize(image, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        x = ((x / 255 - 0.5) / 0.5).astype(np.float32).transpose(2, 0, 1)[None]
        v = session.run(["pooler_output"], {"pixel_values": x})[0][0]
        out.append(v / np.linalg.norm(v))
    return np.stack(out)


def shot_frames(facts: dict, most: int) -> list[dict]:
    from audit.scene import choose
    return [f for _, _, f in choose(facts["frames"], facts["cuts"], facts["seconds"], most)[0]]


def closest(photos: list[Path], frames: list[dict], run_dir: Path) -> list[dict]:
    """For each photo, the three frames that look most like it. Order only: no limit was tested, so no yes or no."""
    import onnxruntime
    session = onnxruntime.InferenceSession(str(ROOT / SETTINGS["models"]["product_match"]), providers=["CPUExecutionProvider"])
    wanted = vectors(session, [picture(p) for p in photos])
    near = [(vectors(session, pieces(picture(run_dir / f["file"]))) @ wanted.T).max(axis=0) for f in frames]
    out = []
    for n, photo in enumerate(photos):
        order = sorted(range(len(frames)), key=lambda i: -near[i][n])[:3]
        out.append({"photo": photo, "moments": [{"time": frames[i]["time"], "frame": frames[i]["file"]} for i in order]})
    return out


def logo_seen(logo, frame, sift=None) -> int:
    """How many small details of the logo sit in the right places in the frame (OpenCV SIFT)."""
    import cv2
    import numpy as np
    sift = sift or cv2.SIFT_create()
    k1, d1 = sift.detectAndCompute(cv2.cvtColor(logo, cv2.COLOR_BGR2GRAY), None)
    k2, d2 = sift.detectAndCompute(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None)
    if d1 is None or d2 is None or len(k2) < 2 or len(k1) < 4:
        return 0
    good = [p[0] for p in cv2.BFMatcher().knnMatch(d1, d2, k=2) if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
    if len(good) < 4:
        return 0
    a = np.float32([k1[m.queryIdx].pt for m in good])
    b = np.float32([k2[m.trainIdx].pt for m in good])
    place, right = cv2.estimateAffinePartial2D(a, b, ransacReprojThreshold=4)
    if place is None or not 0.05 < float(np.hypot(place[0, 0], place[0, 1])) < 20:
        return 0
    return int(right.sum())


def work(run_dir, pass_no):
    run_dir, given = Path(run_dir), read_input(run_dir)
    product, facts = given["form"]["product"], load(run_dir, "prepare").data
    root = run_dir / "brand_photos" if (run_dir / "pack.json").exists() else PHOTOS   # the API copies them from the database
    photos = photos_of(given["brand"], product, root) if product != "unknown" else []
    logos = photos_of(given["brand"], "logo", root)
    data = {"product": product, "photos": len(photos), "logos": len(logos), "closest": [], "logo_at": []}
    keep = run_dir / "photos"
    if photos:
        for m in closest(photos, shot_frames(facts, SETTINGS["product"]["most_frames"]), run_dir):
            keep.mkdir(exist_ok=True)
            copy = keep / f"{len(data['closest'])}{m['photo'].suffix.lower()}"
            shutil.copyfile(m["photo"], copy)
            data["closest"].append({"photo": f"photos/{copy.name}", "name": m["photo"].name, "moments": m["moments"]})
    for path in logos:
        logo = picture(path)
        for f in shot_frames(facts, SETTINGS["product"]["most_frames"]):
            if logo_seen(logo, picture(run_dir / f["file"])) >= SETTINGS["product"]["logo_points"]:
                data["logo_at"].append({"time": f["time"], "frame": f["file"], "name": path.name})
    return StageResult(status="done", data=data, versions={"photo_model": "siglip2-base-patch16-224, small copy"} if photos else {})


if __name__ == "__main__":
    main("product", work)
