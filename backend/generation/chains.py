"""
LCEL query chain — declarative pipeline for intent-aware RAG over code
repositories.

Chain flow:
    Input {question, repo_id, filters}
    → RunnableBranch: scope gate (out-of-scope → static response)
    → RunnablePassthrough.assign: detect intent
    → RunnablePassthrough.assign: retrieve context
    → RunnablePassthrough.assign: format context + compute confidence
    → RunnableBranch: route prompt by intent
    → ChatGoogleGenerativeAI (gemini-2.5-flash)
    → StrOutputParser
    → RunnableLambda: assemble final response dict

Every step is independently testable via .invoke().
"""

import os
import logging

from langchain_core.runnables import (
    RunnableBranch,
    RunnableLambda,
    RunnablePassthrough,
)
from langchain_core.output_parsers import StrOutputParser

from generation.llm import (
    get_llm,
    format_chunks_as_context,
    compute_confidence,
    build_sources,
    extract_code_snippet,
)
from generation.prompts import INTENT_PROMPTS
from retrieval.intent import (
    detect_intent,
    is_out_of_scope,
    OUT_OF_SCOPE_RESPONSE,
)
from retrieval.retriever import retrieve
from storage.index_store import load_index

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────
# Chain step functions
# ──────────────────────────────────────────────────────────────────

def _detect_intent(state: dict) -> str:
    """Classify the question into an intent."""
    intent = detect_intent(state["question"])
    logger.info(f"[Chain] Detected intent: {intent}")
    return intent


def _retrieve_context(state: dict) -> dict:
    """Run the full retrieval pipeline (vector search + boost + filter +
    expand + rerank)."""
    top_k = int(os.getenv("TOP_K_RESULTS", 8))
    return retrieve(
        repo_id=state["repo_id"],
        question=state["question"],
        intent=state["intent"],
        filters=state.get("filters", {}),
        top_k=top_k,
    )


def _format_context(state: dict) -> str:
    """Format retrieved chunks into a single context string for the prompt."""
    chunks = state["retrieval_result"]["chunks"]
    if chunks:
        return format_chunks_as_context(chunks)
    return "(no code chunks available)"


def _out_of_scope_response(state: dict) -> dict:
    """Return a static out-of-scope response."""
    return {
        "answer": OUT_OF_SCOPE_RESPONSE["answer"],
        "code_snippet": None,
        "sources": [],
        "total_chunks_searched": 0,
        "confidence": 0.0,
    }


def _no_results_message(_state: dict) -> str:
    """Static message when retrieval returned zero chunks."""
    return (
        "I could not find relevant information in the indexed "
        "repository to answer this question."
    )


# ──────────────────────────────────────────────────────────────────
# Prompt routing (RunnableBranch)
# ──────────────────────────────────────────────────────────────────

def _make_prompt_formatter(intent_key: str, extra_mappings: dict = None):
    """
    Factory that returns a RunnableLambda formatting the given prompt
    template with the correct variables from the chain state dict.

    extra_mappings: {state_key: (prompt_var_name, default_value)}
    """
    prompt_template = INTENT_PROMPTS[intent_key]

    def _format(state: dict):
        kwargs = {
            "context": state["context"],
            "question": state["question"],
        }
        if extra_mappings:
            for state_key, (prompt_key, default) in extra_mappings.items():
                value = state.get(state_key)
                kwargs[prompt_key] = value if value else default
        return prompt_template.format_messages(**kwargs)

    return RunnableLambda(_format)


prompt_router = RunnableBranch(
    (lambda x: x["intent"] == "project_overview",
     _make_prompt_formatter("project_overview")),

    (lambda x: x["intent"] == "folder_structure",
     _make_prompt_formatter("folder_structure", extra_mappings={
         "folder_structure": ("folder_structure", "(folder tree not available)"),
         "file_paths_str":   ("file_paths",       "(no files indexed)"),
     })),

    (lambda x: x["intent"] == "architecture",
     _make_prompt_formatter("architecture")),

    (lambda x: x["intent"] == "api_endpoints",
     _make_prompt_formatter("api_endpoints")),

    (lambda x: x["intent"] == "database",
     _make_prompt_formatter("database")),

    # Default — implementation
    _make_prompt_formatter("implementation"),
)


# ──────────────────────────────────────────────────────────────────
# Response assembly (post-processing)
# ──────────────────────────────────────────────────────────────────

def _assemble_response(state: dict) -> dict:
    """
    Post-process the LLM output into a final response dict that matches
    the QueryResponse schema.

    Handles:
    - Contradiction check ("could not find" despite having sources)
    - Code snippet extraction
    - Source reference building
    - Total chunks count
    """
    answer_text = state["answer_text"]
    chunks = state.get("chunks", [])
    intent = state.get("intent", "implementation")
    confidence = state.get("confidence", 0.0)

    # ── Contradiction guard ───────────────────────────────────────
    # If the LLM says "could not find" despite having source chunks,
    # re-prompt with a simpler fallback.
    if chunks and "could not find" in answer_text.lower():
        logger.warning(
            "[Chain] LLM returned 'could not find' despite having "
            "sources — regenerating with fallback prompt"
        )
        llm = get_llm()
        file_list = ", ".join(set(c["file_path"] for c in chunks[:5]))
        fallback_prompt = (
            f"Based on these files from a code repository, answer "
            f"this question concisely:\n\n"
            f"Files: {file_list}\n\n"
            f"Question: {state['question']}\n\n"
            f"Context:\n{state['context']}\n\nAnswer:"
        )
        try:
            response = llm.invoke(fallback_prompt)
            answer_text = response.content.strip()
        except Exception:
            answer_text = (
                f"Based on the indexed repository, the relevant files "
                f"include: {file_list}. These files contain code "
                f"related to your question."
            )

    # ── Code snippet ──────────────────────────────────────────────
    code_snippet = extract_code_snippet(chunks, intent)

    # ── Source references ─────────────────────────────────────────
    sources = build_sources(chunks)

    # ── Total chunks in index ─────────────────────────────────────
    try:
        _, meta = load_index(state["repo_id"])
        total_chunks_searched = len(meta)
    except Exception:
        total_chunks_searched = 0

    logger.info(
        f"[Chain] Response assembled ({len(answer_text)} chars) | "
        f"intent={intent} | confidence={confidence} | "
        f"sources={len(sources)}"
    )

    return {
        "answer": answer_text,
        "code_snippet": code_snippet,
        "sources": sources,
        "total_chunks_searched": total_chunks_searched,
        "confidence": confidence,
    }


# ──────────────────────────────────────────────────────────────────
# Chain builder
# ──────────────────────────────────────────────────────────────────

def build_query_chain():
    """
    Construct the complete LCEL query chain.

    Returns a Runnable that accepts::

        {"question": str, "repo_id": str, "filters": dict}

    and returns::

        {"answer": str, "code_snippet": str | None,
         "sources": list[dict], "total_chunks_searched": int,
         "confidence": float}
    """
    llm = get_llm()

    # ── Generation sub-chain ──────────────────────────────────────
    # Guards against empty retrieval results before calling the LLM.
    generate_step = RunnableBranch(
        # No chunks & not a folder-structure question → skip LLM
        (lambda x: not x.get("chunks") and x.get("intent") != "folder_structure",
         RunnableLambda(_no_results_message)),
        # Default: route to the correct prompt, call LLM, parse output
        prompt_router | llm | StrOutputParser(),
    )

    # ── Main RAG pipeline ─────────────────────────────────────────
    rag_chain = (
        # Step 1 — Classify intent
        RunnablePassthrough.assign(
            intent=RunnableLambda(_detect_intent),
        )
        # Step 2 — Retrieve context (vector search + boost + rerank)
        | RunnablePassthrough.assign(
            retrieval_result=RunnableLambda(_retrieve_context),
        )
        # Step 3 — Prepare context string & metadata for prompt
        | RunnablePassthrough.assign(
            context=RunnableLambda(_format_context),
            confidence=RunnableLambda(
                lambda x: compute_confidence(
                    x["retrieval_result"]["chunks"]
                )
            ),
            chunks=RunnableLambda(
                lambda x: x["retrieval_result"]["chunks"]
            ),
            folder_structure=RunnableLambda(
                lambda x: x["retrieval_result"].get(
                    "folder_structure", ""
                )
            ),
            file_paths_str=RunnableLambda(
                lambda x: "\n".join(
                    x["retrieval_result"].get("file_paths", [])
                )
            ),
        )
        # Step 4 — Generate answer (prompt routing → LLM → parse)
        | RunnablePassthrough.assign(
            answer_text=generate_step,
        )
        # Step 5 — Assemble final response dict
        | RunnableLambda(_assemble_response)
    )

    # ── Top-level scope gate ──────────────────────────────────────
    query_chain = RunnableBranch(
        (lambda x: is_out_of_scope(x["question"]),
         RunnableLambda(_out_of_scope_response)),
        rag_chain,
    )

    return query_chain
