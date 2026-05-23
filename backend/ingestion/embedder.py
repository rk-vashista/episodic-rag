"""
SentenceTransformers embedding engine.
Singleton pattern so the model is loaded once per process.
"""

from functools import lru_cache
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from backend.config import get_settings


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    settings = get_settings()
    print(f"⏳ Loading embedding model: {settings.embedding_model} ...")
    model = SentenceTransformer(settings.embedding_model)
    print("✅ Embedding model loaded.")
    return model


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Generate 384-dim embeddings for a list of texts.
    Returns a list of Python float lists (compatible with pgvector).
    """
    model = _get_model()
    embeddings: np.ndarray = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        normalize_embeddings=True,  # cosine similarity = dot product
    )
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    return embed_texts([query])[0]
