# 🧠 Codebase Knowledge Assistant

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2019-61DAFB.svg?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Gemini](https://img.shields.io/badge/LLM-Gemini%202.5%20Flash-F15A24.svg?style=flat&logo=google&logoColor=white)](https://deepmind.google/technologies/gemini/)
[![VectorDB](https://img.shields.io/badge/VectorDB-FAISS-blue.svg?style=flat)](https://github.com/facebookresearch/faiss)
[![LangChain](https://img.shields.io/badge/Framework-LangChain-121212.svg?style=flat)](https://github.com/langchain-ai/langchain)

Codebase Knowledge Assistant is a localized developer tool designed to ingest, index, and query software repositories using natural language. The application extracts semantic code structures using abstract syntax tree (AST) parsers, builds local vector representations, and conducts intent-aware Retrieval-Augmented Generation (RAG) using Google Gemini 2.5 Flash to provide precise, context-grounded answers with line-level file citations.

---

## Project Overview

Developers spend significant time reading code, tracing call paths, and navigating unfamiliar architectures. Generic LLM interfaces lack repository-level context, while standard text-splitting RAG approaches often divide logical code constructs (like functions, classes, or control flows) across arbitrary character offsets, destroying their contextual cohesion.

This application addresses the problem by parsing codebases along syntactical boundaries. The ingestion engine extracts functions and classes to generate syntax-coherent chunks. During queries, the system identifies developer intent, runs similarity searches over a local index, expands matching contexts with neighboring source lines, and synthesizes cited answers.

---

## Key Features

* **AST-Aware Chunking**: Uses Tree-sitter parsers to extract functions and classes in Python, JavaScript, and TypeScript, maintaining code block boundaries.
* **Flexible Ingestion**: Supports remote GitHub repository cloning via GitPython and local codebase archive extraction via base64-encoded ZIP uploads.
* **Asynchronous Indexing**: Processes codebase indexing as background tasks with state and progress percentage updates.
* **Intent Classification**: Classifies user queries into specific architectural, database, endpoint, structural, or implementation categories to customize search behavior.
* **Context Expansion**: Dynamically reads source files on disk to append surrounding line context (default $\pm5$ lines) to retrieved chunks.
* **Metadata Filtering**: Supports queries targeted by file extension and path substrings.
* **Deduplicated Re-ranking**: Deduplicates and drops overlapping source blocks from the same file, keeping the top relevance-scored results.
* **Response Synthesis & Contradiction Guard**: Builds LangChain (LCEL) pipelines that route inputs to custom system prompts. Includes fallback regeneration logic if the model responds with false negatives.
* **Interactive Dashboard**: A responsive React SPA dashboard featuring repository loading, tracking, a sidebar repository browser, and a syntax-highlighted markdown chat console.

---

## Architecture Overview

The system is constructed with a FastAPI server layer and a React client. Core processes are routed as follows:

```mermaid
graph TD
    subgraph Client [React SPA]
        UI[Landing / App / Chat Pages] --> API[Axios Client]
    end

    subgraph Server [FastAPI Backend]
        API --> Router[API Router: main.py]
        
        %% Ingestion Engine
        Router -->|Async Ingest| Loader[Repo Loader: loader.py]
        Loader -->|Raw Code files| Parser[AST Parser: parser.py]
        Parser -->|Code Chunks| Embedder[Local Embeddings: embedder.py]
        Embedder -->|Dense Vectors| IndexStore[Index Manager: index_store.py]
        
        %% Retrieval & Generation
        Router -->|Code Query| Intent[Intent Classifier: intent.py]
        Intent -->|Classified Query| Retriever[Hybrid Retriever: retriever.py]
        IndexStore -.->|Read Index / Metadata| Retriever
        Retriever -->|Surrounding Source Lines| Reranker[Deduplicator: reranker.py]
        Reranker -->|Top-K Context| LCEL[LangChain LCEL Chain: chains.py]
    end

    subgraph External & Storage [Persistent Storage & LLM]
        IndexStore -->|Writes| Files[FAISS Index / Metadata JSON / Info JSON]
        Files -.->|Reads| Retriever
        LCEL -->|System Prompt & Chunks| Gemini[Gemini 2.5 Flash API]
    end
```

---

## System Workflow

### Ingestion Pipeline

1. **Upload / Clone**: The user submits a GitHub URL or uploads a base64-encoded ZIP file. The backend clones or extracts it to `storage/repos/{repo_id}`.
2. **File Filter**: The walker iterates through files, ignoring binary files, lockfiles, and directories listed in `SKIP_DIRS` (e.g., `node_modules`, `.git`, `dist`, `venv`). Only supported extensions (such as `.py`, `.js`, `.ts`, `.jsx`, `.tsx`, `.json`, `.yaml`, `.md`, `.html`, `.css`) are loaded.
3. **AST Extraction**: For Python, JavaScript, and TypeScript, the system runs Tree-sitter parsers to extract class and function definitions as chunks with metadata (start/end lines, language, enclosing function names). Other text or configuration files use a fallback recursive character splitter.
4. **Local Embedding**: Chunks are embedded in batches using the local Sentence-Transformers `all-MiniLM-L6-v2` model, yielding 384-dimensional dense vectors.
5. **Index Save**: The vectors are inserted into a FAISS `IndexFlatL2` index. The index, chunk metadata JSON (excluding raw vectors to save space), and repository info are written to `storage/indexes/` as `{repo_id}.faiss`, `{repo_id}_meta.json`, and `{repo_id}_info.json`.

### Query Pipeline

1. **Scope Checking**: The backend checks the query against `OUT_OF_SCOPE_PATTERNS`. If it is unrelated to coding or the workspace, it terminates with a static out-of-scope response.
2. **Intent Detection**: The query is classified into `project_overview`, `folder_structure`, `architecture`, `api_endpoints`, `database`, or `implementation` using regex keyword matching.
3. **Vector Search**: The query is embedded locally and searched against the FAISS index to retrieve the closest L2-distance chunks.
4. **Priority Merging & Scoring**: High-level intents (e.g., `project_overview`) supplement similarity results by scanning and appending chunks from structural files (like `README.md`, `package.json`, `requirements.txt`). Chunks matching priority files receive a 1.5x score boost; noise files (e.g., mocks, seeds) receive a 0.3x score penalty.
5. **Path Filtering**: Optional user-specified extensions or substring path filters are applied.
6. **Context Expansion**: For retrieved chunks, the system reads the actual files from disk and expands the context by adding $\pm5$ surrounding lines to capture imports, variables, and comments.
7. **Rerank & Deduplication**: Chunks are sorted by relevance score. Chunks from the same file that overlap in line ranges are pruned. The top-$k$ (default 8) chunks are retained.
8. **Orchestrated Synthesis**: The chain formats chunks into a context block. It routes the payload to the corresponding prompt template based on the intent, invokes Gemini 2.5 Flash, and parses the text response.
9. **Contradiction Guard**: If source blocks were retrieved but the model output matches a "could not find" pattern, the backend bypasses the strict template, generates a fallback prompt with a list of relevant files, and queries the LLM again.
10. **Response Assembly**: The API returns the answer text, a representative code snippet, a list of structured source citations (file path, start/end lines, function name, relevance score), and a calculated confidence score.

---

## Tech Stack

| Component | Technology | Description |
|---|---|---|
| **Frontend** | React 19, Vite, Tailwind CSS v4, Axios | Client SPA utilizing Tailwind v4 compilation directives, CSS custom variables, and react-router-dom. |
| **Backend** | FastAPI, Uvicorn, Pydantic v2 | Python asynchronous web server handling schemas and background tasks. |
| **LLM** | Google Gemini 2.5 Flash | Remote generative model accessed via `langchain-google-genai` with temperature set to 0.2. |
| **Frameworks** | LangChain 0.3 | RAG orchestration using LangChain Expression Language (LCEL) runnables and branchers. |
| **Embeddings** | Hugging Face Sentence-Transformers | Local `all-MiniLM-L6-v2` model generating 384-dimensional dense embeddings. |
| **Vector DB** | FAISS | Facebook AI Similarity Search library using an `IndexFlatL2` flat index. |
| **Parsing** | Tree-sitter | `tree-sitter`, `tree-sitter-python`, and `tree-sitter-javascript` bindings. |

---

## Project Structure

```text
codebase-assistant/
├── backend/                        # FastAPI application codebase
│   ├── main.py                     # API router, startup event handler, and background tasks
│   ├── requirements.txt            # Python backend dependencies
│   ├── ingestion/                  # Code collection, parsing, and embedding scripts
│   │   ├── loader.py               # Repository clone and ZIP processing logic
│   │   ├── parser.py               # Tree-sitter AST extraction and character-splitter fallbacks
│   │   └── embedder.py             # Sentence-transformers singleton loader and batch processor
│   ├── retrieval/                  # Similarity search, intent classification, and filtering
│   │   ├── intent.py               # Intent matchers and out-of-scope regex configurations
│   │   ├── reranker.py             # Relevance score sorting and line range deduplication
│   │   └── retriever.py            # FAISS searches, path filters, and line expansions
│   ├── generation/                 # LLM synthesis utilities
│   │   ├── llm.py                  # Gemini model factory, context formatters, and confidence scores
│   │   ├── prompts.py              # Intent-specific ChatPromptTemplates
│   │   └── chains.py               # LCEL pipelines routing and fallback logic
│   ├── storage/                    # Local storage directories
│   │   ├── indexes/                # Saved index (.faiss), metadata (_meta.json) and info (_info.json)
│   │   └── repos/                  # Cloned repository working copies
│   └── models/
│       └── schemas.py              # Pydantic request and response models
└── frontend/                       # React client application (Vite SPA)
    ├── src/
    │   ├── api/
    │   │   └── client.js           # Axios endpoint configuration
    │   ├── components/             # Reusable views (AnswerCard, ChatInterface, RepoInput, etc.)
    │   ├── context/
    │   │   └── ThemeContext.jsx    # Theme provider supporting light and dark themes
    │   ├── pages/                  # Main page templates (LandingPage, AppPage, ChatPage)
    │   ├── App.jsx                 # Client react-router-dom path map
    │   └── main.jsx                # DOM mounting entry point
    ├── index.html                  # HTML entry template
    ├── tailwind.config.js          # Tailwind CSS compiler configurations
    ├── vite.config.js              # Vite server configuration
    └── package.json                # Frontend package dependencies
```

---

## Installation & Setup

### Clone Repository

```bash
git clone https://github.com/your-username/codebase-assistant.git
cd codebase-assistant
```

### Backend Setup

1. **Activate Virtual Environment**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file in the `backend/` directory:
   ```bash
   cp .env.example .env
   ```
   Provide your Gemini API key in the `.env` file:
   ```env
   GEMINI_API_KEY=AIzaSy...your_gemini_api_key...
   EMBEDDING_MODEL=all-MiniLM-L6-v2
   FAISS_INDEX_DIR=./storage/indexes
   REPOS_DIR=./storage/repos
   MAX_CHUNK_SIZE=512
   TOP_K_RESULTS=8
   ```

4. **Run Server**:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   The backend runs at `http://localhost:8000`. You can access the Swagger docs at `http://localhost:8000/docs`.

### Frontend Setup

1. **Install Dependencies**:
   ```bash
   cd ../frontend
   npm install
   ```

2. **Run Dev Server**:
   ```bash
   npm run dev
   ```
   The frontend application runs at `http://localhost:5173`.

---

## API Endpoints

### 1. Ingest Repository
* **Route**: `/api/ingest`
* **Method**: `POST`
* **Purpose**: Clones or extracts a repository and initiates background indexing.
* **Request**:
  ```json
  {
    "source_type": "github_url",
    "source_value": "https://github.com/example/project",
    "repo_name": "example-project"
  }
  ```
* **Response**:
  ```json
  {
    "repo_id": "8a3dcf19",
    "repo_name": "example-project",
    "status": "indexing",
    "message": "Ingestion started. Poll /api/ingest/status/8a3dcf19 for progress."
  }
  ```

### 2. Index Status
* **Route**: `/api/ingest/status/{repo_id}`
* **Method**: `GET`
* **Purpose**: Checks the progress of a running ingestion task.
* **Response**:
  ```json
  {
    "repo_id": "8a3dcf19",
    "status": "complete",
    "progress": 100,
    "total_chunks": 420,
    "indexed_chunks": 420,
    "error": null
  }
  ```

### 3. Query Repository
* **Route**: `/api/query`
* **Method**: `POST`
* **Purpose**: Submit questions to query an indexed repository.
* **Request**:
  ```json
  {
    "repo_id": "8a3dcf19",
    "question": "How is authentication implemented?",
    "filters": {
      "file_extension": ".py"
    }
  }
  ```
* **Response**:
  ```json
  {
    "answer": "Authentication is implemented in `backend/auth/jwt.py` through the `create_token` function...",
    "code_snippet": "def create_token(data: dict):\n    ...",
    "sources": [
      {
        "file_path": "backend/auth/jwt.py",
        "start_line": 15,
        "end_line": 32,
        "function_name": "create_token",
        "language": "python",
        "relevance_score": 0.89
      }
    ],
    "total_chunks_searched": 420,
    "confidence": 0.92
  }
  ```

### 4. List Indexed Repositories
* **Route**: `/api/repos`
* **Method**: `GET`
* **Purpose**: Retrieve all active repository metadata.
* **Response**:
  ```json
  {
    "repos": [
      {
        "repo_id": "8a3dcf19",
        "repo_name": "example-project",
        "total_chunks": 420,
        "indexed_at": "2026-06-20T16:31:00Z",
        "status": "complete"
      }
    ]
  }
  ```

### 5. Delete Repository
* **Route**: `/api/repos/{repo_id}`
* **Method**: `DELETE`
* **Purpose**: Prunes index files, metadata files, and local checkouts.
* **Response**:
  ```json
  {
    "message": "Repository 8a3dcf19 deleted successfully."
  }
  ```

### 6. Health Check
* **Route**: `/health`
* **Method**: `GET`
* **Purpose**: Service status evaluation.
* **Response**:
  ```json
  {
    "status": "ok",
    "message": "Codebase Assistant API running"
  }
  ```

---

## Future Improvements

* **Hybrid Search Integration**: Supplement dense FAISS vector searches with sparse lexical token matches (such as BM25) to improve matching of specific API keys, parameters, or logs.
* **Language Support Extension**: Add tree-sitter bindings for Go, Rust, Java, C++, and PHP to expand syntactic parser accuracy.
* **Multi-Repo Comparative Search**: Support querying across multiple indexes simultaneously to trace microservice architectures.
* **Authentication & User Management**: Introduce a complete authentication system with signup, login, JWT-based session management, and role-based authorization. This would allow users to securely manage their indexed repositories, maintain query history, and access personalized dashboards.


---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
