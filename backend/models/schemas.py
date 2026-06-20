"""
Pydantic request/response models.
Matches architecture.md section 3 exactly.
"""

from typing import List, Literal, Optional
from pydantic import BaseModel


# ─── Request Models ───────────────────────────────────────────────

class IngestRequest(BaseModel):
    source_type: Literal["github_url", "local_zip"]
    source_value: str
    repo_name: str


class QueryRequest(BaseModel):
    repo_id: str
    question: str
    filters: Optional[dict] = {}


# ─── Core Data Unit ───────────────────────────────────────────────

class CodeChunk(BaseModel):
    """One chunk of code — the fundamental indexing unit."""
    chunk_id: str           # uuid
    repo_id: str
    content: str            # the actual code text
    file_path: str          # relative path in repo
    language: str           # python, javascript, markdown, etc.
    chunk_type: str         # function, class, module, text
    function_name: Optional[str] = None
    start_line: int
    end_line: int
    embedding: Optional[List[float]] = None  # not serialized to disk


# ─── Response Models ──────────────────────────────────────────────

class SourceReference(BaseModel):
    """One source reference in a query response."""
    file_path: str
    start_line: int
    end_line: int
    function_name: Optional[str] = None
    language: str
    relevance_score: float


class QueryResponse(BaseModel):
    """Final query response returned to the frontend."""
    answer: str
    code_snippet: Optional[str] = None
    sources: List[SourceReference]
    total_chunks_searched: int
    confidence: float = 0.0
