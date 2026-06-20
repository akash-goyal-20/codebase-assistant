"""
Re-ranker — sorts by relevance score and deduplicates overlapping chunks
from the same file.
"""

import logging
from typing import List

logger = logging.getLogger(__name__)


def rerank(chunks: List[dict], top_k: int = 8) -> List[dict]:
    """
    Sorts chunks by relevance_score descending.
    Deduplicates chunks that come from the same file and overlapping line ranges.
    Returns top_k chunks.
    """
    # Sort by score descending
    sorted_chunks = sorted(chunks, key=lambda c: c["relevance_score"], reverse=True)

    # Deduplicate: skip a chunk if we already have one from the same file
    # with overlapping line range (overlap = their ranges intersect)
    seen = []
    deduplicated = []

    for chunk in sorted_chunks:
        is_duplicate = False
        for kept in seen:
            if kept["file_path"] == chunk["file_path"]:
                # Check line overlap
                overlap = (
                    chunk["start_line"] <= kept["end_line"] and
                    chunk["end_line"] >= kept["start_line"]
                )
                if overlap:
                    is_duplicate = True
                    break

        if not is_duplicate:
            deduplicated.append(chunk)
            seen.append(chunk)

        if len(deduplicated) >= top_k:
            break

    logger.info(
        f"[Reranker] {len(sorted_chunks)} → {len(deduplicated)} chunks "
        f"(removed {len(sorted_chunks) - len(deduplicated)} duplicates)"
    )
    return deduplicated
