"""
FAISS index storage — save/load/list/delete indexes and metadata JSON.
Each repo gets two files: {repo_id}.faiss and {repo_id}_meta.json
"""

import os
import json
import shutil
import logging
from typing import List
from pathlib import Path
from datetime import datetime, timezone

import faiss
import numpy as np

from models.schemas import CodeChunk

logger = logging.getLogger(__name__)

FAISS_INDEX_DIR = os.getenv("FAISS_INDEX_DIR", "./storage/indexes")


def save_index(repo_id: str, embeddings: np.ndarray, chunks: List[CodeChunk]) -> None:
    """
    Creates a FAISS flat index, adds embeddings, saves to disk.
    Also saves chunk metadata as JSON (everything except the embedding field).
    """
    Path(FAISS_INDEX_DIR).mkdir(parents=True, exist_ok=True)

    # Create FAISS index — IndexFlatL2 (exact search, good for <100k chunks)
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    # Save FAISS index
    faiss_path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}.faiss")
    faiss.write_index(index, faiss_path)

    # Save metadata (chunk list without embeddings)
    meta_path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}_meta.json")
    meta = [chunk.model_dump(exclude={"embedding"}) for chunk in chunks]
    with open(meta_path, "w") as f:
        json.dump(meta, f)

    logger.info(f"[IndexStore] Saved {index.ntotal} vectors to {faiss_path}")


def save_repo_info(repo_id: str, repo_name: str, indexed_at: str) -> None:
    """Persist repo_name and indexed_at alongside the FAISS index."""
    info_path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}_info.json")
    with open(info_path, "w") as f:
        json.dump({"repo_id": repo_id, "repo_name": repo_name, "indexed_at": indexed_at}, f)
    logger.info(f"[IndexStore] Saved repo info for {repo_id} ({repo_name})")


def load_index(repo_id: str) -> tuple:
    """
    Loads FAISS index and metadata from disk.
    Returns (faiss_index, list_of_chunk_dicts).
    Raises FileNotFoundError if index doesn't exist.
    """
    faiss_path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}.faiss")
    meta_path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}_meta.json")

    if not os.path.exists(faiss_path):
        raise FileNotFoundError(f"No index found for repo_id: {repo_id}")

    index = faiss.read_index(faiss_path)
    with open(meta_path) as f:
        meta = json.load(f)

    logger.info(f"[IndexStore] Loaded {index.ntotal} vectors for {repo_id}")
    return index, meta


def list_repos() -> List[dict]:
    """
    Scans FAISS_INDEX_DIR for *.faiss files.
    Reads _info.json for repo_name/indexed_at; falls back to file mtime.
    """
    Path(FAISS_INDEX_DIR).mkdir(parents=True, exist_ok=True)
    repos = []

    for f in Path(FAISS_INDEX_DIR).glob("*.faiss"):
        repo_id = f.stem
        meta_path = f.parent / f"{repo_id}_meta.json"
        info_path = f.parent / f"{repo_id}_info.json"

        if not meta_path.exists():
            continue

        with open(meta_path) as mf:
            meta = json.load(mf)

        # Prefer _info.json, fall back to file mtime
        repo_name = repo_id
        indexed_at = datetime.fromtimestamp(
            f.stat().st_mtime, tz=timezone.utc
        ).isoformat()

        if info_path.exists():
            with open(info_path) as inf:
                info = json.load(inf)
                repo_name = info.get("repo_name", repo_id)
                indexed_at = info.get("indexed_at", indexed_at)

        repos.append({
            "repo_id": repo_id,
            "repo_name": repo_name,
            "total_chunks": len(meta),
            "indexed_at": indexed_at,
            "status": "complete",
        })

    return repos


def delete_index(repo_id: str) -> None:
    """Delete all index files for a repo (faiss, meta, info) and the repository directory."""
    # 1. Delete index and metadata files
    for suffix in [".faiss", "_meta.json", "_info.json"]:
        path = os.path.join(FAISS_INDEX_DIR, f"{repo_id}{suffix}")
        try:
            if os.path.exists(path):
                os.remove(path)
                logger.info(f"[IndexStore] Deleted index file: {path}")
            else:
                logger.info(f"[IndexStore] Index file not found for deletion (skipped): {path}")
        except Exception as e:
            logger.error(f"[IndexStore] Failed to delete index file {path}: {e}", exc_info=True)

    # 2. Delete source repository directory
    repos_dir = os.getenv("REPOS_DIR", "./storage/repos")
    repo_dir = os.path.join(repos_dir, repo_id)
    try:
        if os.path.exists(repo_dir):
            if os.path.isdir(repo_dir):
                shutil.rmtree(repo_dir)
                logger.info(f"[IndexStore] Recursively deleted repository directory: {repo_dir}")
            else:
                os.remove(repo_dir)
                logger.info(f"[IndexStore] Deleted repository file (non-directory): {repo_dir}")
        else:
            logger.info(f"[IndexStore] Repository directory not found for deletion (skipped): {repo_dir}")
    except Exception as e:
        logger.error(f"[IndexStore] Failed to delete repository directory {repo_dir}: {e}", exc_info=True)
