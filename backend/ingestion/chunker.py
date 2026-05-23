"""
Sentence-aware text chunker.
Splits documents into semantically coherent chunks while preserving
adjacency metadata for the context continuity scorer.
"""

import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class Chunk:
    index: int
    text: str
    prev_index: int | None = None
    next_index: int | None = None


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences using NLTK with a regex fallback."""
    # Clean up whitespace
    text = re.sub(r"\s+", " ", text).strip()

    try:
        import nltk

        try:
            return nltk.sent_tokenize(text)
        except LookupError:
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
            return nltk.sent_tokenize(text)
    except Exception:
        # Fallback: split on sentence-ending punctuation
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return [s.strip() for s in sentences if s.strip()]


def chunk_text(
    text: str,
    chunk_size: int = 5,
    overlap: int = 1,
) -> List[Chunk]:
    """
    Split document text into overlapping sentence-aware chunks.

    Args:
        text:       Full document text.
        chunk_size: Number of sentences per chunk.
        overlap:    Number of sentences to overlap between consecutive chunks.

    Returns:
        List of Chunk objects with adjacency pointers.
    """
    sentences = _split_sentences(text)
    sentences = [s for s in sentences if len(s.strip()) > 10]  # skip trivial lines

    if not sentences:
        return []

    step = max(1, chunk_size - overlap)
    raw_chunks: List[str] = []

    i = 0
    while i < len(sentences):
        window = sentences[i : i + chunk_size]
        raw_chunks.append(" ".join(window))
        i += step

    chunks: List[Chunk] = []
    for idx, text_chunk in enumerate(raw_chunks):
        chunk = Chunk(
            index=idx,
            text=text_chunk,
            prev_index=idx - 1 if idx > 0 else None,
            next_index=idx + 1 if idx < len(raw_chunks) - 1 else None,
        )
        chunks.append(chunk)

    return chunks
