# audit/brand_import.py
"""Read a brand document into DRAFT lines, each with its page or cell. A person approves every line.

    python -m audit.brand_import brand.pdf draft.json
"""
import json
import logging
import sys
from pathlib import Path
import regex

# Lines that may hold a ban come first in the draft, so nobody overlooks them.
BAN = regex.compile(
    r"(?<![\p{L}\p{M}])(never|don'?t|do not|must not|mustn'?t|should not|shouldn'?t|cannot|can'?t|may not|not allowed|"
    r"avoid|forbidden|prohibited|banned|off.?limits|no|without approval|refrain|instead of|"
    r"mat|na|nahi|नहीं|मत|न)(?![\p{L}\p{M}])"
    r"|वर्जित|निषेध|వద్దు|కూడదు|కండి|నిషేధ", regex.IGNORECASE)   # Telugu joins these to the verb
LIST_AFTER = 10                               # lines after a "Never say:" heading that also count
INDIAN = regex.compile(r"[\p{Devanagari}\p{Telugu}]")


def _pdf(path, warn):
    import pdfplumber
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            if len(text.strip()) < 20:
                warn(f"page {n}: almost no text. It may be a scan. Read it by eye.")
            elif page.images:
                warn(f"page {n}: has a picture. Text inside it was not read.")
            if INDIAN.search(text):
                warn(f"page {n}: Hindi or Telugu text can be damaged in a PDF. Compare it with the page.")
            for line in text.splitlines():
                yield f"page {n}", line


def _docx(path, warn):
    import docx
    document = docx.Document(path)

    def blocks(part, name):
        from docx.table import Table
        count = 0
        for block in part.iter_inner_content():
            if isinstance(block, Table):
                count += 1
                for r, row in enumerate(block.rows, 1):
                    yield f"{name}table {count}, row {r}", " | ".join(dict.fromkeys(c.text.strip() for c in row.cells))
            else:
                yield f"{name}paragraph", block.text
    yield from blocks(document, "")
    for section in document.sections:
        yield from blocks(section.header, "header, ")
        yield from blocks(section.footer, "footer, ")
    xml = document.element.xml
    if "<w:txbxContent" in xml:
        warn("text boxes were not read. Check them by eye.")
    if "<pic:pic" in xml:
        warn("pictures were not read. Check them by eye.")
    if "<w:del " in xml or "<w:ins " in xml or "<w:commentReference" in xml:
        warn("the file has tracked changes or comments. Check them by eye.")


def _pptx(path, warn):
    import pptx

    def shapes(group):
        for shape in group:
            if shape.shape_type == 6:         # a group of shapes
                yield from shapes(shape.shapes)
            else:
                yield shape
    for n, slide in enumerate(pptx.Presentation(path).slides, 1):
        for shape in shapes(slide.shapes):
            if shape.has_text_frame:
                for line in shape.text_frame.text.splitlines():
                    yield f"slide {n}", line
            elif getattr(shape, "has_table", False) and shape.has_table:
                for r, row in enumerate(shape.table.rows, 1):
                    yield f"slide {n}, table row {r}", " | ".join(c.text.strip() for c in row.cells)
            else:
                warn(f"slide {n}: a picture, chart or drawing was not read.")
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            for line in slide.notes_slide.notes_text_frame.text.splitlines():
                yield f"slide {n}, notes", line


def _xlsx(path, warn):
    import openpyxl
    for sheet in openpyxl.load_workbook(path, data_only=True).worksheets:
        if sheet.sheet_state != "visible":
            warn(f"sheet '{sheet.title}' is hidden. Its text is included.")
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None:
                    yield f"sheet '{sheet.title}', cell {cell.coordinate}", str(cell.value)
                if cell.comment:
                    yield f"sheet '{sheet.title}', comment {cell.coordinate}", cell.comment.text


READERS = {".pdf": _pdf, ".docx": _docx, ".pptx": _pptx, ".xlsx": _xlsx}


def read_file(path) -> dict:
    path, warnings = Path(path), []
    if path.suffix.lower() not in READERS:
        raise ValueError(f"cannot read {path.suffix}. Use PDF, DOCX, PPTX or XLSX.")

    def warn(text):
        if text not in warnings:
            warnings.append(text)
    lines, heading = [], 0
    for place, text in READERS[path.suffix.lower()](path, warn):
        text = regex.sub(r"\s+", " ", text).strip()
        if text:
            ban = bool(BAN.search(text.replace("\u2019", "'")))
            heading = LIST_AFTER if ban and text.endswith(":") else heading - 1
            lines.append({"id": f"L{len(lines) + 1}", "place": place, "text": text,
                          "maybe_ban": ban or heading >= 0, "approved_by": None, "decision": None})
    if not lines:
        warnings.append("No text was found. This does not mean there are no rules.")
    lines.sort(key=lambda x: not x["maybe_ban"])   # possible bans first; order is kept inside
    return {"file": path.name, "status": "draft", "warnings": warnings, "lines": lines}


def finished(draft: dict) -> list[dict]:
    """Give back the approved lines, but only after a person has decided on every line."""
    open_lines = [x["id"] for x in draft["lines"] if x["decision"] not in ("use", "skip") or not x["approved_by"]]
    if open_lines:
        raise ValueError(f"{len(open_lines)} lines still need a person: {open_lines[:5]}")
    return [x for x in draft["lines"] if x["decision"] == "use"]


if __name__ == "__main__":
    draft = read_file(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(draft, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(draft['lines'])} lines, {sum(x['maybe_ban'] for x in draft['lines'])} may be a ban, "
          f"{len(draft['warnings'])} warnings")
    print("\n".join(draft["warnings"]))
