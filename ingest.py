"""Turn a bounded, text-based PDF into page-aware passages."""
import re
import pymupdf
from fastapi import HTTPException

MAX_BYTES = 10 * 1024 * 1024


def extract(raw):
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Choose a PDF smaller than 10 MB.")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(400, "File is not a real PDF.")
    try:
        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            if pdf.needs_pass or not 1 <= len(pdf) <= 100:
                raise HTTPException(422, "Choose an unlocked PDF with 1–100 pages.")
            pages = []
            total = 0
            for page in pdf:
                text = page.get_text(sort=True)
                total += len(text)
                if total > 500000:
                    raise HTTPException(413, "Please upload a shorter chapter.")
                text = re.sub(r"(?<=\w)-\s*\n(?=\w)", "", text)
                pages.append(re.sub(r"(?m)^\s*\d+\s*$", "", text))
    except (RuntimeError, ValueError, pymupdf.FileDataError) as exc:
        raise HTTPException(400, "Cannot read this PDF.") from exc
    if not any(re.search(r"[a-zA-Z]{2}", page) for page in pages):
        raise HTTPException(422, "No selectable English text found. Try OCR first.")
    return pages
