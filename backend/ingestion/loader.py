"""
Repository loader — clone/extract repos and walk files.
Returns raw file contents as a list of dicts with metadata.
"""

import os
import base64
import zipfile
import tempfile
import logging
from typing import List
from pathlib import Path

from git import Repo

logger = logging.getLogger(__name__)

# ─── Constants from architecture.md §6 ────────────────────────────

SUPPORTED_EXTENSIONS = {
    # Code
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".cpp", ".c", ".h", ".go",
    ".rs", ".rb", ".php", ".cs", ".swift",
    # Config / Data
    ".json", ".yaml", ".yml", ".toml", ".env.example",
    # Docs
    ".md", ".txt", ".rst",
    # Web
    ".html", ".css", ".scss",
}

SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".pytest_cache",
    "dist", "build", ".next", "venv", "env", ".venv",
    ".idea", ".vscode", "coverage", ".nyc_output",
}

SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "Pipfile.lock", "poetry.lock", "composer.lock",
    ".DS_Store", "Thumbs.db",
}

EXTENSION_TO_LANGUAGE = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".jsx": "javascript", ".tsx": "typescript", ".java": "java",
    ".cpp": "cpp", ".c": "c", ".h": "c", ".go": "go", ".rs": "rust",
    ".rb": "ruby", ".php": "php", ".cs": "csharp", ".swift": "swift",
    ".md": "markdown", ".txt": "text", ".rst": "text",
    ".json": "json", ".yaml": "yaml", ".yml": "yaml",
    ".toml": "toml", ".env.example": "text",
    ".html": "html", ".css": "css", ".scss": "css",
}


def load_repository(
    source_type: str,
    source_value: str,
    repo_name: str,
    repo_id: str,
) -> List[dict]:
    """
    Clone or extract the repo, walk files, return raw file contents as a list of dicts.

    Returns:
        [
          {
            "file_path": "relative/path/to/file.py",
            "content": "...raw file text...",
            "language": "python"
          },
          ...
        ]
    """
    repos_dir = os.getenv("REPOS_DIR", "./storage/repos")
    repo_dir = os.path.join(repos_dir, repo_id)
    os.makedirs(repo_dir, exist_ok=True)

    # ── Clone or extract ──────────────────────────────────────────
    if source_type == "github_url":
        logger.info(f"Cloning {source_value} into {repo_dir}")
        Repo.clone_from(source_value, repo_dir)
    elif source_type == "local_zip":
        logger.info(f"Extracting ZIP for '{repo_name}' into {repo_dir}")
        zip_bytes = base64.b64decode(source_value)
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
            tmp.write(zip_bytes)
            tmp_path = tmp.name
        try:
            with zipfile.ZipFile(tmp_path, "r") as zf:
                zf.extractall(repo_dir)
        finally:
            os.unlink(tmp_path)
    else:
        raise ValueError(f"Unknown source_type: {source_type}")

    # ── Walk files ────────────────────────────────────────────────
    files = []
    skipped = 0

    for root, dirs, filenames in os.walk(repo_dir):
        # Filter out skip directories in-place (prevents os.walk from descending)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for filename in filenames:
            # Skip known noisy files
            if filename in SKIP_FILES:
                skipped += 1
                continue

            filepath = os.path.join(root, filename)
            ext = _get_extension(filename)

            if ext not in SUPPORTED_EXTENSIONS:
                skipped += 1
                continue

            # Read file as UTF-8, skip binary files
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
            except (UnicodeDecodeError, PermissionError):
                skipped += 1
                continue

            # Relative path from repo root
            rel_path = os.path.relpath(filepath, repo_dir)
            language = EXTENSION_TO_LANGUAGE.get(ext, "text")

            files.append({
                "file_path": rel_path,
                "content": content,
                "language": language,
            })

    logger.info(
        f"[{repo_name}] Loaded {len(files)} files, skipped {skipped}"
    )
    return files


def _get_extension(filename: str) -> str:
    """Get file extension, handling special cases like .env.example."""
    if filename.endswith(".env.example"):
        return ".env.example"
    return Path(filename).suffix.lower()
