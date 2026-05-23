"""
Document text extraction.
Supports: PDF (pdfplumber), TXT, Markdown.
"""

import io
from pathlib import Path


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extract plain text from uploaded file bytes."""
    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        return _extract_pdf(file_bytes)
    elif suffix in (".txt", ".md", ".markdown"):
        return _extract_text(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Supported: PDF, TXT, MD.")


def _extract_pdf(file_bytes: bytes) -> str:
    import pdfplumber

    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())
    return "\n\n".join(text_parts)


def _extract_text(file_bytes: bytes) -> str:
    # Try common encodings
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode text file — unknown encoding.")
