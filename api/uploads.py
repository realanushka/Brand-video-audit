# api/uploads.py
"""Save an uploaded file safely: a new name, a size limit, known types only."""
import hashlib
import re
import uuid
from pathlib import Path, PurePosixPath

PROOF = {".pdf", ".png", ".jpg", ".jpeg", ".docx", ".txt"}
DOCUMENTS = {".pdf", ".docx", ".pptx", ".xlsx"}


class BadFile(ValueError):
    pass


def safe_name(name: str | None) -> str:
    """Only for showing. The stored file gets its own new name."""
    last = PurePosixPath((name or "file").replace("\\", "/")).name
    return re.sub(r"[^\w .()-]", "_", last).strip(" .")[-80:] or "file"


def keep(upload, folder: Path, kinds: set[str], most_mb: float) -> dict:
    name = safe_name(upload.filename)
    kind = Path(name).suffix.lower()
    if kind not in kinds:
        raise BadFile(f"{name}: use one of these file types: {', '.join(sorted(k[1:] for k in kinds))}")
    folder.mkdir(parents=True, exist_ok=True)
    key = uuid.uuid4().hex
    path, seen, total = folder / f"{key}{kind}", hashlib.sha256(), 0
    try:
        with open(path, "xb") as out:
            while piece := upload.file.read(1024 * 1024):
                total += len(piece)
                if total > most_mb * 1024 * 1024:
                    raise BadFile(f"{name}: the file is larger than {most_mb:g} MB")
                seen.update(piece)
                out.write(piece)
        if not total:
            raise BadFile(f"{name}: the file is empty")
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return {"id": key, "path": path, "name": name, "sha256": seen.hexdigest()}
