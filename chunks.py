"""Prepare extracted PDF pages for retrieval."""


def chunk_pages(pages, size=180, overlap=30):
    """Yield page-numbered passages, measuring size and overlap in words."""
    if not 0 <= overlap < size:
        raise ValueError("Require 0 <= overlap < size")
    for page, text in enumerate(pages, start=1):
        words = text.split()
        for start in range(0, len(words), size - overlap):
            yield {"page": page, "text": " ".join(words[start:start + size])}
            if start + size >= len(words):
                break
