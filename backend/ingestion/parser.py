"""
Code parser — splits files into CodeChunk objects using Tree-sitter (for Python/JS/TS)
and falls back to LangChain's RecursiveCharacterTextSplitter for everything else.
"""

import uuid
import logging
from typing import List

import tree_sitter_python
import tree_sitter_javascript
from tree_sitter import Language, Parser

from langchain.text_splitter import RecursiveCharacterTextSplitter

from models.schemas import CodeChunk

logger = logging.getLogger(__name__)

# ─── Tree-sitter setup ────────────────────────────────────────────

PY_LANGUAGE = Language(tree_sitter_python.language())
JS_LANGUAGE = Language(tree_sitter_javascript.language())

# Map of language name → (tree-sitter Language, node types to extract)
TREE_SITTER_LANGUAGES = {
    "python": {
        "language": PY_LANGUAGE,
        "function_types": {"function_definition"},
        "class_types": {"class_definition"},
        "name_field": "name",
    },
    "javascript": {
        "language": JS_LANGUAGE,
        "function_types": {
            "function_declaration",
            "arrow_function",
            "method_definition",
        },
        "class_types": {"class_declaration"},
        "name_field": "name",
    },
    "typescript": {
        "language": JS_LANGUAGE,   # JS parser handles TS well enough for extraction
        "function_types": {
            "function_declaration",
            "arrow_function",
            "method_definition",
        },
        "class_types": {"class_declaration"},
        "name_field": "name",
    },
}

# ─── Safety limits ─────────────────────────────────────────────────

MAX_FILE_SIZE = 500 * 1024     # 500KB
MAX_CHUNKS_PER_FILE = 200
MIN_CHUNK_LENGTH = 20

# ─── Fallback text splitter ───────────────────────────────────────

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=64,
    separators=["\n\n", "\n", " ", ""],
)


def parse_files(files: List[dict], repo_id: str) -> List[CodeChunk]:
    """
    Takes raw file dicts from loader, returns a flat list of CodeChunk objects.
    Uses Tree-sitter for Python/JS/TS, fallback text splitter for everything else.
    """
    all_chunks: List[CodeChunk] = []

    for file_dict in files:
        file_path = file_dict["file_path"]
        content = file_dict["content"]
        language = file_dict["language"]

        # Skip files that are too large
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            logger.warning(f"Skipping {file_path}: exceeds {MAX_FILE_SIZE} bytes")
            continue

        # Try Tree-sitter for supported languages
        if language in TREE_SITTER_LANGUAGES:
            chunks = _parse_with_tree_sitter(content, file_path, language, repo_id)
            if chunks:  # Tree-sitter succeeded
                all_chunks.extend(chunks)
                continue
            # If Tree-sitter returned nothing, fall through to text splitter
            logger.info(f"Tree-sitter returned no chunks for {file_path}, using fallback")

        # Fallback: text splitter
        chunks = _parse_with_text_splitter(content, file_path, language, repo_id)
        all_chunks.extend(chunks)

    logger.info(f"[{repo_id}] Parsed {len(all_chunks)} total chunks from {len(files)} files")
    return all_chunks


def _parse_with_tree_sitter(
    content: str,
    file_path: str,
    language: str,
    repo_id: str,
) -> List[CodeChunk]:
    """Extract functions and classes using Tree-sitter AST parsing."""
    config = TREE_SITTER_LANGUAGES[language]
    parser = Parser(config["language"])

    try:
        tree = parser.parse(content.encode("utf-8"))
    except Exception as e:
        logger.warning(f"Tree-sitter parse failed for {file_path}: {e}")
        return []

    chunks: List[CodeChunk] = []
    content_lines = content.split("\n")

    # Walk AST to find function and class definitions
    _extract_nodes(
        node=tree.root_node,
        content_lines=content_lines,
        file_path=file_path,
        language=language,
        repo_id=repo_id,
        config=config,
        chunks=chunks,
    )

    # Enforce per-file chunk limit
    if len(chunks) > MAX_CHUNKS_PER_FILE:
        logger.warning(
            f"{file_path}: {len(chunks)} chunks exceeds limit of {MAX_CHUNKS_PER_FILE}, truncating"
        )
        chunks = chunks[:MAX_CHUNKS_PER_FILE]

    return chunks


def _extract_nodes(
    node,
    content_lines: List[str],
    file_path: str,
    language: str,
    repo_id: str,
    config: dict,
    chunks: List[CodeChunk],
) -> None:
    """Recursively walk the AST and extract function/class nodes."""
    node_type = node.type
    target_types = config["function_types"] | config["class_types"]

    if node_type in target_types:
        # Determine chunk type
        if node_type in config["class_types"]:
            chunk_type = "class"
        else:
            chunk_type = "function"

        # Extract name
        name_node = node.child_by_field_name(config["name_field"])
        func_name = name_node.text.decode("utf-8") if name_node else None

        # For arrow functions, try to get the variable name from parent
        if func_name is None and node_type == "arrow_function":
            parent = node.parent
            if parent and parent.type == "variable_declarator":
                var_name_node = parent.child_by_field_name("name")
                if var_name_node:
                    func_name = var_name_node.text.decode("utf-8")

        # Extract line range (tree-sitter uses 0-indexed rows)
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1

        # Extract content
        chunk_text = "\n".join(content_lines[start_line - 1 : end_line])

        if len(chunk_text.strip()) >= MIN_CHUNK_LENGTH:
            chunks.append(CodeChunk(
                chunk_id=str(uuid.uuid4()),
                repo_id=repo_id,
                content=chunk_text,
                file_path=file_path,
                language=language,
                chunk_type=chunk_type,
                function_name=func_name,
                start_line=start_line,
                end_line=end_line,
            ))
        return  # Don't recurse into nested functions/classes — they're part of parent

    # Recurse into children
    for child in node.children:
        _extract_nodes(child, content_lines, file_path, language, repo_id, config, chunks)


def _parse_with_text_splitter(
    content: str,
    file_path: str,
    language: str,
    repo_id: str,
) -> List[CodeChunk]:
    """Fallback: split using RecursiveCharacterTextSplitter."""
    split_texts = text_splitter.split_text(content)
    chunks: List[CodeChunk] = []
    content_lines = content.split("\n")

    for text_chunk in split_texts:
        if len(text_chunk.strip()) < MIN_CHUNK_LENGTH:
            continue

        # Estimate line numbers from content
        start_line, end_line = _estimate_line_range(content, text_chunk, content_lines)

        chunks.append(CodeChunk(
            chunk_id=str(uuid.uuid4()),
            repo_id=repo_id,
            content=text_chunk,
            file_path=file_path,
            language=language,
            chunk_type="text",
            function_name=None,
            start_line=start_line,
            end_line=end_line,
        ))

        if len(chunks) >= MAX_CHUNKS_PER_FILE:
            logger.warning(
                f"{file_path}: hit chunk limit of {MAX_CHUNKS_PER_FILE} with text splitter"
            )
            break

    return chunks


def _estimate_line_range(
    full_content: str,
    chunk_text: str,
    content_lines: List[str],
) -> tuple:
    """Estimate the start and end line numbers for a text chunk."""
    char_offset = full_content.find(chunk_text)
    if char_offset == -1:
        return (1, 1)

    # Count newlines before the chunk to determine start line
    start_line = full_content[:char_offset].count("\n") + 1
    chunk_line_count = chunk_text.count("\n") + 1
    end_line = start_line + chunk_line_count - 1

    return (start_line, end_line)
