"""
Retrieval engine — intent-aware retrieval with priority file boosting,
noise filtering, metadata filtering, context expansion, and folder
structure generation.
"""

import os
import logging
from typing import List
from pathlib import Path

import numpy as np

from ingestion.embedder import get_embedding_model
from storage.index_store import load_index
from retrieval.reranker import rerank
from retrieval.intent import (
    detect_intent,
    get_priority_files,
    is_noise_file,
)

logger = logging.getLogger(__name__)


def embed_query(question: str) -> np.ndarray:
    """
    Embed a single user question using the same model used for indexing.
    Returns shape (1, 384) float32 array.
    """
    model = get_embedding_model()
    embedding = model.encode([question])
    return np.array(embedding).astype("float32")


def vector_search(repo_id: str, query_embedding: np.ndarray, top_k: int = 8) -> List[dict]:
    """
    Loads the FAISS index for this repo.
    Searches for top_k nearest neighbors.
    Returns list of chunk dicts with relevance_score added.
    """
    index, meta = load_index(repo_id)

    distances, indices = index.search(query_embedding, top_k)

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1:  # FAISS returns -1 for empty slots
            continue
        chunk = dict(meta[idx])
        # Convert L2 distance to a 0-1 similarity score
        chunk["relevance_score"] = float(1 / (1 + dist))
        results.append(chunk)

    return results


def apply_metadata_filter(chunks: List[dict], filters: dict) -> List[dict]:
    """
    Filters chunk list based on optional metadata filters.
    """
    if not filters:
        return chunks

    filtered = chunks

    if "file_extension" in filters and filters["file_extension"]:
        ext = filters["file_extension"]
        filtered = [c for c in filtered if c["file_path"].endswith(ext)]

    if "path_contains" in filters and filters["path_contains"]:
        substr = filters["path_contains"].lower()
        filtered = [c for c in filtered if substr in c["file_path"].lower()]

    return filtered


def boost_priority_chunks(chunks: List[dict], intent: str) -> List[dict]:
    """
    Boost relevance scores for chunks from priority files based on intent.
    Also deprioritize noise files for high-level questions.
    """
    priority_files = get_priority_files(intent)
    is_high_level = intent in ("project_overview", "folder_structure", "architecture")

    boosted = []
    for chunk in chunks:
        chunk = dict(chunk)  # don't mutate original
        file_basename = os.path.basename(chunk["file_path"]).lower()

        # Boost priority files
        if any(pf in file_basename for pf in priority_files):
            chunk["relevance_score"] = min(1.0, chunk["relevance_score"] * 1.5)

        # Deprioritize noise files for high-level questions
        if is_high_level and is_noise_file(chunk["file_path"]):
            chunk["relevance_score"] *= 0.3

        boosted.append(chunk)

    return boosted


def get_priority_chunks_from_metadata(repo_id: str, intent: str) -> List[dict]:
    """
    Directly fetch chunks from priority files by scanning metadata.
    Used to supplement vector search for high-level questions where
    the vector query ("what does this project do?") may not match
    the actual README content well.
    """
    priority_files = get_priority_files(intent)
    if not priority_files:
        return []

    _, meta = load_index(repo_id)

    priority_chunks = []
    for chunk_dict in meta:
        file_basename = os.path.basename(chunk_dict["file_path"]).lower()
        if any(pf in file_basename for pf in priority_files):
            chunk = dict(chunk_dict)
            chunk["relevance_score"] = 0.70  # high baseline for priority files
            priority_chunks.append(chunk)

    logger.info(f"[Retriever] Found {len(priority_chunks)} priority file chunks for intent '{intent}'")
    return priority_chunks


def get_folder_structure(repo_id: str) -> str:
    """
    Generate a folder tree string by scanning the cloned repo on disk.
    Returns a formatted tree string.
    """
    repo_dir = os.path.join(os.getenv("REPOS_DIR", "./storage/repos"), repo_id)

    if not os.path.exists(repo_dir):
        return ""

    skip_dirs = {
        "node_modules", ".git", "__pycache__", ".pytest_cache",
        "dist", "build", ".next", "venv", "env", ".venv",
        ".idea", ".vscode", "coverage", ".nyc_output",
    }

    tree_lines = []
    repo_path = Path(repo_dir)

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted([d for d in dirs if d not in skip_dirs])

        level = len(Path(root).relative_to(repo_path).parts)
        indent = "│   " * (level - 1) + "├── " if level > 0 else ""
        folder_name = os.path.basename(root)

        if level == 0:
            tree_lines.append(f"{folder_name}/")
        else:
            tree_lines.append(f"{indent}{folder_name}/")

        # Only show files at the first 3 levels to keep it manageable
        if level < 3:
            sub_indent = "│   " * level + "├── "
            for f in sorted(files)[:15]:  # cap files per dir
                tree_lines.append(f"{sub_indent}{f}")
            if len(files) > 15:
                tree_lines.append(f"{sub_indent}... ({len(files) - 15} more files)")

    return "\n".join(tree_lines[:80])  # cap total lines


def get_all_file_paths(repo_id: str) -> List[str]:
    """Return all unique file paths from the index metadata."""
    _, meta = load_index(repo_id)
    paths = sorted(set(chunk["file_path"] for chunk in meta))
    return paths


def expand_context(chunks: List[dict], repo_id: str, window_lines: int = 5) -> List[dict]:
    """
    For each retrieved chunk, try to fetch ±window_lines of surrounding lines
    from the actual file on disk to give the LLM more context.
    """
    repo_dir = os.path.join(os.getenv("REPOS_DIR", "./storage/repos"), repo_id)

    expanded = []
    for chunk in chunks:
        file_full_path = os.path.join(repo_dir, chunk["file_path"])
        if not os.path.exists(file_full_path):
            expanded.append(chunk)
            continue

        try:
            with open(file_full_path, "r", encoding="utf-8", errors="ignore") as f:
                all_lines = f.readlines()

            start = max(0, chunk["start_line"] - 1 - window_lines)
            end = min(len(all_lines), chunk["end_line"] + window_lines)

            expanded_text = "".join(all_lines[start:end])
            chunk = dict(chunk)
            chunk["content"] = expanded_text
            chunk["start_line"] = start + 1
            chunk["end_line"] = end
        except Exception:
            pass

        expanded.append(chunk)

    return expanded


def retrieve(
    repo_id: str,
    question: str,
    intent: str,
    filters: dict = {},
    top_k: int = 8,
) -> dict:
    """
    Full intent-aware retrieval pipeline.

    Returns dict with:
      - chunks: ranked list of chunk dicts
      - folder_structure: str (for folder_structure intent)
      - file_paths: list of all file paths (for folder_structure intent)
    """
    logger.info(f"[Retriever] Query: '{question}' | intent: {intent} | repo: {repo_id}")

    result = {
        "chunks": [],
        "folder_structure": "",
        "file_paths": [],
    }

    # For folder structure, generate the tree from disk
    if intent == "folder_structure":
        result["folder_structure"] = get_folder_structure(repo_id)
        result["file_paths"] = get_all_file_paths(repo_id)

    # Vector search
    query_embedding = embed_query(question)
    raw_results = vector_search(repo_id, query_embedding, top_k=top_k * 3)
    logger.info(f"[Retriever] Vector search returned {len(raw_results)} results")

    # For high-level intents, supplement with priority file chunks
    if intent in ("project_overview", "folder_structure", "architecture"):
        priority_chunks = get_priority_chunks_from_metadata(repo_id, intent)
        # Merge: priority chunks first, then vector results (dedup by chunk_id)
        seen_ids = set()
        merged = []
        for chunk in priority_chunks + raw_results:
            cid = chunk.get("chunk_id", f"{chunk['file_path']}:{chunk['start_line']}")
            if cid not in seen_ids:
                seen_ids.add(cid)
                merged.append(chunk)
        raw_results = merged
        logger.info(f"[Retriever] After priority merge: {len(raw_results)} results")

    # Boost priority files, deprioritize noise
    boosted = boost_priority_chunks(raw_results, intent)

    # Apply user filters
    filtered = apply_metadata_filter(boosted, filters)
    logger.info(f"[Retriever] After metadata filter: {len(filtered)} results")

    # Expand context
    expanded = expand_context(filtered, repo_id)

    # Re-rank and return top_k
    reranked = rerank(expanded, top_k=top_k)
    logger.info(f"[Retriever] After reranking: {len(reranked)} results")

    result["chunks"] = reranked
    return result
