"""
Ayurvedic Intelligence System — Embedding Engine
─────────────────────────────────────────────────
Wraps a sentence-transformers model to produce dense vector
embeddings for Ayurvedic text chunks.

Model: paraphrase-multilingual-MiniLM-L12-v2  (384-dim, multilingual)
"""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer

from config import settings

logger = logging.getLogger(__name__)

# ╔══════════════════════════════════════════════════════════════════╗
# ║  Singleton Model Loader                                        ║
# ╚══════════════════════════════════════════════════════════════════╝

_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    """
    Lazily load and cache the sentence-transformer model.
    First call downloads the model (~120 MB) if not already cached.
    """
    global _model
    if _model is None:
        logger.info("Loading embedding model: %s", settings.embedding_model_name)
        try:
            _model = SentenceTransformer(
                settings.embedding_model_name,
                local_files_only=True,
            )
            logger.info("Loaded embedding model from local cache.")
        except Exception as local_exc:
            logger.warning("Local embedding cache unavailable: %s", local_exc)
            _model = SentenceTransformer(settings.embedding_model_name)
        logger.info(
            "Model loaded — dimension=%d, max_seq_length=%d",
            _model.get_sentence_embedding_dimension(),
            _model.max_seq_length,
        )
    return _model


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Embedding Functions                                           ║
# ╚══════════════════════════════════════════════════════════════════╝

def embed_text(text: str) -> np.ndarray:
    """
    Embed a single string into a dense vector.

    Returns:
        1-D numpy array of shape (384,)
    """
    model = get_model()
    embedding = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    return embedding.astype(np.float32)


def embed_texts(texts: list[str], batch_size: int = 64) -> np.ndarray:
    """
    Embed a batch of strings.

    Args:
        texts:      List of text strings to embed.
        batch_size: Batch size for the transformer forward pass.

    Returns:
        2-D numpy array of shape (len(texts), 384)
    """
    model = get_model()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=len(texts) > 100,
    )
    return embeddings.astype(np.float32)


def get_embedding_dimension() -> int:
    """Return the dimensionality of the embedding vectors (384)."""
    return get_model().get_sentence_embedding_dimension()
