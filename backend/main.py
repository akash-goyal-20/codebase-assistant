"""
FastAPI application — main entry point.
Routes wired up progressively per task files.
"""

import uuid
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from models.schemas import IngestRequest, QueryRequest, QueryResponse, SourceReference
from ingestion.loader import load_repository
from ingestion.parser import parse_files
from ingestion.embedder import embed_chunks
from storage.index_store import save_index, load_index, save_repo_info, list_repos as list_repos_from_disk, delete_index
from generation.chains import build_query_chain

# ─── Load environment variables ──────────────────────────────────
load_dotenv()

# ─── Logging ──────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── FastAPI app ──────────────────────────────────────────────────
app = FastAPI(
    title="Codebase Knowledge Assistant",
    description="AI-powered RAG tool for understanding code repositories",
    version="0.1.0",
)

# ─── CORS (architecture.md §9) ───────────────────────────────────
origins = ["http://localhost:5173", "http://localhost:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── In-memory stores ─────────────────────────────────────────────
ingestion_status: dict = {}
query_chain = None


# ─── Startup: restore status for repos already indexed on disk ────

@app.on_event("startup")
async def startup():
    global query_chain

    # Restore index status for repos already on disk
    repos = list_repos_from_disk()
    for repo in repos:
        ingestion_status[repo["repo_id"]] = {
            "repo_id":       repo["repo_id"],
            "repo_name":     repo["repo_name"],
            "status":        "complete",
            "progress":      100,
            "total_chunks":  repo["total_chunks"],
            "indexed_chunks": repo["total_chunks"],
            "error":         None,
        }
    logger.info(f"[Startup] Restored {len(repos)} indexed repo(s) from disk.")

    # Build the LCEL query chain
    query_chain = build_query_chain()
    logger.info("[Startup] LCEL query chain built.")


# ─── Background ingestion task ────────────────────────────────────

def run_ingestion(repo_id: str, request: IngestRequest):
    """Run the full ingestion pipeline in the background."""
    try:
        ingestion_status[repo_id] = {
            "repo_id": repo_id,
            "repo_name": request.repo_name,
            "status": "indexing",
            "progress": 0,
            "total_chunks": 0,
            "indexed_chunks": 0,
            "error": None,
        }

        # Step 1: Load repository files
        logger.info(f"[{repo_id}] Loading repository: {request.repo_name}")
        files = load_repository(
            source_type=request.source_type,
            source_value=request.source_value,
            repo_name=request.repo_name,
            repo_id=repo_id,
        )
        ingestion_status[repo_id]["progress"] = 20
        logger.info(f"[{repo_id}] Loaded {len(files)} files")

        # Step 2: Parse files into chunks
        logger.info(f"[{repo_id}] Parsing files into chunks...")
        chunks = parse_files(files, repo_id)
        ingestion_status[repo_id]["progress"] = 50
        ingestion_status[repo_id]["total_chunks"] = len(chunks)
        logger.info(f"[{repo_id}] Parsed {len(chunks)} chunks")

        # Step 3: Embed chunks
        logger.info(f"[{repo_id}] Embedding chunks...")
        embeddings = embed_chunks(chunks)
        ingestion_status[repo_id]["progress"] = 80
        ingestion_status[repo_id]["indexed_chunks"] = len(chunks)

        # Step 4: Save to FAISS + disk
        logger.info(f"[{repo_id}] Saving index to disk...")
        save_index(repo_id, embeddings, chunks)

        # Step 5: Persist repo_name so it survives server restarts
        from datetime import datetime, timezone
        save_repo_info(repo_id, request.repo_name, datetime.now(timezone.utc).isoformat())

        ingestion_status[repo_id]["status"] = "complete"
        ingestion_status[repo_id]["progress"] = 100
        logger.info(f"[{repo_id}] Ingestion complete!")

    except Exception as e:
        logger.error(f"[{repo_id}] Ingestion failed: {e}", exc_info=True)
        ingestion_status[repo_id]["status"] = "failed"
        ingestion_status[repo_id]["error"] = str(e)


# ─── Health Check ─────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {"status": "ok", "message": "Codebase Assistant API running"}


# ─── POST /api/ingest ────────────────────────────────────────────

@app.post("/api/ingest")
async def ingest_repo(request: IngestRequest, background_tasks: BackgroundTasks):
    repo_id = str(uuid.uuid4())[:8]

    # Launch background ingestion
    background_tasks.add_task(run_ingestion, repo_id, request)

    return {
        "repo_id": repo_id,
        "repo_name": request.repo_name,
        "status": "indexing",
        "message": f"Ingestion started. Poll /api/ingest/status/{repo_id} for progress.",
    }


# ─── GET /api/ingest/status/{repo_id} ────────────────────────────

@app.get("/api/ingest/status/{repo_id}")
async def ingest_status(repo_id: str):
    if repo_id not in ingestion_status:
        raise HTTPException(status_code=404, detail="Repository not found")

    status = ingestion_status[repo_id]
    return {
        "repo_id": status["repo_id"],
        "status": status["status"],
        "progress": status["progress"],
        "total_chunks": status["total_chunks"],
        "indexed_chunks": status["indexed_chunks"],
        "error": status["error"],
    }


# ─── POST /api/query ─────────────────────────────────────────────

@app.post("/api/query")
async def query_repo(request: QueryRequest):
    # Validate repo exists and is fully indexed (HTTP-level concern)
    if request.repo_id not in ingestion_status:
        try:
            load_index(request.repo_id)
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Repository not found")
    elif ingestion_status[request.repo_id]["status"] != "complete":
        raise HTTPException(status_code=409, detail="Repository is still being indexed")

    # Invoke the LCEL query chain
    try:
        result = query_chain.invoke({
            "question": request.question,
            "repo_id": request.repo_id,
            "filters": request.filters or {},
        })
    except Exception as e:
        logger.error(f"Query chain failed: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="LLM service unavailable")

    return QueryResponse(
        answer=result["answer"],
        code_snippet=result.get("code_snippet"),
        sources=[SourceReference(**s) for s in result["sources"]],
        total_chunks_searched=result["total_chunks_searched"],
        confidence=result.get("confidence", 0.0),
    )


# ─── GET /api/repos ──────────────────────────────────────────────

@app.get("/api/repos")
async def list_repos():
    repos = list_repos_from_disk()
    return {"repos": repos}


# ─── DELETE /api/repos/{repo_id} ─────────────────────────────────

@app.delete("/api/repos/{repo_id}")
async def delete_repo(repo_id: str):
    delete_index(repo_id)
    # Also clean up in-memory status if present
    ingestion_status.pop(repo_id, None)
    return {"message": f"Repository {repo_id} deleted successfully."}
