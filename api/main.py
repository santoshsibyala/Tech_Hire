"""
api/main.py
-----------
FastAPI backend for TechHire Intel.

Endpoints:
  GET  /health         — liveness check
  GET  /jobs           — list/search jobs from jobs.json (with pagination + tag filter)
  POST /search         — semantic search over ChromaDB using the RAG pipeline
  POST /analyze        — upload a resume, get a full skills gap analysis back

The RAG chain and agent are initialized once at startup (not per request)
so cold-start latency only happens once.

Run:
    uvicorn api.main:app --reload --port 8000
"""

import io
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Resume text extraction
import pypdf
import docx as python_docx

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent.parent))
from agent.resume_agent import build_agent, get_rag_chain

# ── File text extraction ──────────────────────────────────────────────────────

SUPPORTED_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
    "text/plain": ".txt",
}


def extract_text(content: bytes, filename: str) -> str:
    """Extract plain text from a .txt, .pdf, or .docx resume file."""
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = pypdf.PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    if name.endswith(".docx"):
        doc = python_docx.Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs).strip()
    if name.endswith(".txt"):
        return content.decode("utf-8", errors="replace").strip()
    raise HTTPException(
        status_code=415,
        detail=f"Unsupported file type. Upload a .pdf, .docx, or .txt file.",
    )


# ── Paths ─────────────────────────────────────────────────────────────────────

DATA_PATH = Path(__file__).parent.parent / "data" / "jobs.json"


# ── App state — shared across requests ────────────────────────────────────────

class AppState:
    jobs: list[dict] = []
    agent = None


state = AppState()


# ── Startup / shutdown ────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize expensive resources once at startup."""
    print("Starting TechHire Intel API ...")

    # Load jobs into memory for fast filtering
    with open(DATA_PATH, encoding="utf-8") as f:
        state.jobs = json.load(f)
    print(f"  ✓ Loaded {len(state.jobs)} jobs")

    # Pre-build RAG chain (connects to ChromaDB + warms OpenAI client)
    get_rag_chain()
    print("  ✓ RAG chain ready")

    # Pre-build agent
    state.agent = build_agent()
    print("  ✓ Agent ready")

    print("API is live.\n")
    yield
    # Nothing to clean up for ChromaDB (PersistentClient handles it)


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="TechHire Intel API",
    description="Job market intelligence for AI engineers",
    version="1.0.0",
    lifespan=lifespan,
)

_origins = [
    "http://localhost:5173",   # Vite dev server
    "http://localhost:3000",
]
# FRONTEND_URL is set in Railway/Vercel to the deployed frontend origin
if os.environ.get("FRONTEND_URL"):
    _origins.append(os.environ["FRONTEND_URL"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Pydantic schemas ──────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str
    k: int = 8   # number of results to return


class SearchResponse(BaseModel):
    query: str
    answer: str


class AnalyzeResponse(BaseModel):
    analysis: str


class Job(BaseModel):
    id: str
    title: str
    company: str
    location: str
    tags: list[str]
    url: str
    salary_min: Optional[int]
    salary_max: Optional[int]
    date_posted: str
    category: Optional[str] = None


class JobsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    jobs: list[Job]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    """Liveness check — returns job count and whether the agent is ready."""
    return {
        "status": "ok",
        "jobs_loaded": len(state.jobs),
        "agent_ready": state.agent is not None,
    }


@app.get("/jobs", response_model=JobsResponse)
def list_jobs(
    tag: Optional[str] = None,
    category: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
):
    """
    List jobs from the database with optional filtering and pagination.

    Query params:
      tag       — filter by tag (e.g. ?tag=python)
      category  — filter by role category (e.g. ?category=AI+Fullstack+Engineer)
      page      — page number (1-indexed)
      page_size — results per page (default 20, max 100)
    """
    page_size = min(page_size, 100)
    filtered = state.jobs

    if tag:
        filtered = [
            j for j in filtered
            if any(tag.lower() in t.lower() for t in j.get("tags", []))
        ]

    if category:
        filtered = [
            j for j in filtered
            if j.get("category", "").lower() == category.lower()
        ]

    total = len(filtered)
    start = (page - 1) * page_size
    page_jobs = filtered[start : start + page_size]

    return JobsResponse(
        total=total,
        page=page,
        page_size=page_size,
        jobs=[
            Job(
                id=j["id"],
                title=j["title"],
                company=j["company"],
                location=j.get("location", ""),
                tags=j.get("tags", []),
                url=j.get("url", ""),
                salary_min=j.get("salary_min"),
                salary_max=j.get("salary_max"),
                date_posted=j.get("date_posted", ""),
                category=j.get("category"),
            )
            for j in page_jobs
        ],
    )


@app.post("/search", response_model=SearchResponse)
def search_jobs(request: SearchRequest):
    """
    Semantic search over job postings using the RAG pipeline.
    Returns a GPT-4o synthesized answer grounded in real job data.

    Body: { "query": "What Python skills are in demand?", "k": 8 }
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="query must not be empty")

    from pipeline.rag import ask
    answer = ask(request.query)
    return SearchResponse(query=request.query, answer=answer)


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_resume(
    resume_text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    """
    Analyze a resume and return a skills gap analysis.

    Accepts either:
      - resume_text: plain text pasted into a form field
      - file: a .pdf, .docx, or .txt file upload

    Returns a structured markdown analysis covering:
    profile summary, market demand, strengths, gaps, recommendations, salary.

    Note: this endpoint takes 20-40 seconds as it makes multiple LLM calls.
    """
    # Resolve resume text from whichever input was provided
    if file is not None:
        content = await file.read()
        text = extract_text(content, file.filename or "resume.txt")
    elif resume_text:
        text = resume_text.strip()
    else:
        raise HTTPException(
            status_code=400,
            detail="Provide either resume_text (form field) or a .txt file upload",
        )

    if len(text) < 100:
        raise HTTPException(status_code=400, detail="Resume text is too short")

    user_message = (
        "Please analyze the following resume and produce a skills gap analysis "
        "against current AI/ML engineering job market requirements.\n\n"
        f"RESUME:\n{text}"
    )

    result = state.agent.invoke(
        {"messages": [{"role": "user", "content": user_message}]}
    )
    analysis = result["messages"][-1].content

    return AnalyzeResponse(analysis=analysis)
