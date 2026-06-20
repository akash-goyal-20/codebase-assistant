"""
Embedding engine — converts CodeChunk text into dense vectors
using sentence-transformers (all-MiniLM-L6-v2 by default, dim=384).
"""

import os
import time
import logging
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from models.schemas import CodeChunk

logger = logging.getLogger(__name__)

# ─── Singleton model loader ───────────────────────────────────────

_model = None


def get_embedding_model() -> SentenceTransformer:
    """Load the embedding model once and reuse across calls."""
    global _model
    if _model is None:
        model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        logger.info(f"Loading embedding model: {model_name}")
        _model = SentenceTransformer(model_name)
        logger.info(f"Embedding model loaded (dim={_model.get_sentence_embedding_dimension()})")
    return _model


def embed_chunks(chunks: List[CodeChunk]) -> np.ndarray:
    """
    Takes a list of CodeChunk objects.
    Returns a numpy array of shape (len(chunks), embedding_dim) as float32.
    """
    model = get_embedding_model()
    texts = [chunk.content for chunk in chunks]

    logger.info(f"Embedding {len(texts)} chunks...")
    start_time = time.time()

    # Batch embed — sentence_transformers handles batching internally
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=32)

    elapsed = time.time() - start_time
    result = np.array(embeddings).astype("float32")

    logger.info(
        f"Embedded {len(texts)} chunks in {elapsed:.1f}s "
        f"(shape: {result.shape})"
    )
    return result
