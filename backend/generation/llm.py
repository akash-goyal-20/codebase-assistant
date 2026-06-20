"""
LLM utilities — Gemini model factory, context formatting,
confidence scoring, and response assembly helpers.

The prompt templates live in generation/prompts.py.
The LCEL chain that wires everything together lives in generation/chains.py.
"""

import os
import logging
from typing import List, Optional

from langchain_google_genai import ChatGoogleGenerativeAI

from retrieval.intent import should_include_code_snippet

logger = logging.getLogger(__name__)

# ─── Singleton LLM instance ──────────────────────────────────────

_llm = None


def get_llm() -> ChatGoogleGenerativeAI:
    """Configure and return the ChatGoogleGenerativeAI instance (singleton)."""
    global _llm
    if _llm is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_key_here":
            raise ValueError(
                "GEMINI_API_KEY not set in .env — "
                "get a free key at https://aistudio.google.com/app/apikey"
            )
        _llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=api_key,
            temperature=0.2,
            max_output_tokens=1500,
        )
        logger.info("ChatGoogleGenerativeAI initialized (gemini-2.5-flash)")
    return _llm


# ─── Context formatting ──────────────────────────────────────────

def format_chunks_as_context(chunks: List[dict], max_content_len: int = 800) -> str:
    """
    Formats retrieved chunks into a readable context block.
    Truncates individual chunk content to prevent prompt bloat.
    """
    parts = []
    for i, chunk in enumerate(chunks, 1):
        header = (
            f"--- CHUNK {i} | FILE: {chunk['file_path']} "
            f"| LINES: {chunk['start_line']}-{chunk['end_line']}"
        )
        if chunk.get("function_name"):
            header += f" | FUNCTION: {chunk['function_name']}"
        header += f" | LANGUAGE: {chunk['language']} ---"

        content = chunk["content"]
        if len(content) > max_content_len:
            content = content[:max_content_len] + "\n... (truncated)"

        parts.append(f"{header}\n{content}")

    return "\n\n".join(parts)


# ─── Confidence scoring ──────────────────────────────────────────

def compute_confidence(chunks: List[dict]) -> float:
    """
    Compute a confidence score (0.0-1.0) based on retrieval quality.
    """
    if not chunks:
        return 0.0

    scores = [c.get("relevance_score", 0) for c in chunks]
    avg_score = sum(scores) / len(scores)
    max_score = max(scores)
    chunk_count_factor = min(1.0, len(chunks) / 5)  # full confidence at 5+ chunks

    # Weighted combination
    confidence = (
        0.4 * max_score +
        0.3 * avg_score +
        0.3 * chunk_count_factor
    )

    return round(min(1.0, max(0.0, confidence)), 2)


# ─── Response helpers ─────────────────────────────────────────────

def extract_code_snippet(chunks: List[dict], intent: str) -> Optional[str]:
    """
    Extract a representative code snippet from chunks.
    Only included for implementation/api/database intents.
    """
    if not should_include_code_snippet(intent):
        return None

    for chunk in chunks:
        lang = chunk.get("language", "")
        if lang not in ("markdown", "text", "json", "yaml"):
            content = chunk.get("content", "")
            if len(content) < 2000:  # don't include huge blocks
                return content
    return None


def build_sources(chunks: List[dict]) -> List[dict]:
    """Build source reference dicts from retrieved chunks."""
    sources = []
    for chunk in chunks:
        sources.append({
            "file_path": chunk["file_path"],
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
            "function_name": chunk.get("function_name"),
            "language": chunk["language"],
            "relevance_score": round(chunk["relevance_score"], 2),
        })
    return sources
