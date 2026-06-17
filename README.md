# TechHire Intel

> AI-powered job market intelligence for engineers transitioning into AI roles.

TechHire Intel scrapes real AI/ML job postings, embeds them into a vector database, and uses a GPT-4o agent to analyze your resume against actual market demand — giving you a precise skills gap report with actionable recommendations.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  DATA PIPELINE                                                      │
│                                                                     │
│  scraper/scrape_jobs.py                                             │
│  └─ RemoteOK public API → 5 AI role tag groups → data/jobs.json    │
│                         ↓                                           │
│  pipeline/clean.py                                                  │
│  └─ Strip HTML · fix encoding · infer role category · normalize     │
│                         ↓                                           │
│  pipeline/embed.py                                                  │
│  └─ text-embedding-3-small (OpenAI) → ChromaDB (local, cosine)     │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│  QUERY LAYER                                                        │
│                                                                     │
│  pipeline/rag.py                                                    │
│  └─ Question → embed → top-8 cosine matches → GPT-4o → answer      │
│                                                                     │
│  agent/resume_agent.py                                              │
│  └─ Resume → LangChain agent → 5× parallel search_jobs() calls     │
│           → GPT-4o synthesis → structured gap analysis             │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│  API + UI                                                           │
│                                                                     │
│  api/main.py  (FastAPI)          frontend/  (React + TypeScript)    │
│  GET  /health                    /          Home + pipeline diagram  │
│  GET  /jobs?category=&tag=       /jobs      Browse + filter by role │
│  POST /search                    /search    Semantic market search  │
│  POST /analyze  (.pdf/.docx/.txt)/analyze   Resume gap analysis     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Demo

![TechHire Intel Demo](demo.gif)

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Scraping | RemoteOK API + BeautifulSoup | Real job postings, no ToS issues |
| Embeddings | OpenAI `text-embedding-3-small` | 1536-dim semantic vectors |
| Vector DB | ChromaDB (local, persistent) | Cosine similarity search |
| LLM | GPT-4o | RAG answers + skills gap reasoning |
| Agent | LangChain 1.x (`create_agent`) | Tool-calling loop with job search |
| Backend | FastAPI + Uvicorn | REST API, PDF/DOCX resume parsing |
| Frontend | React + TypeScript + Tailwind CSS | Job browser + resume analyzer UI |

---

## Role Categories

The pipeline categorizes every job into one of five AI engineering tracks:

| Category | Skills Required | Core ML needed? |
|---|---|---|
| **AI/ML Engineer** | PyTorch, TensorFlow, MLOps, data pipelines | Yes |
| **AI Engineer** | LLM APIs, RAG, prompt engineering, LangChain | No |
| **AI Backend Engineer** | Python/Node APIs + AI service integration | No |
| **AI Frontend Engineer** | React/TypeScript + AI feature integration | No |
| **AI Fullstack Engineer** | Full-stack + AI features across the stack | No |

---

## Setup

### Prerequisites
- Python 3.12+
- Node.js 22+
- OpenAI API key

### 1. Clone and install

```bash
git clone <your-repo-url>
cd techhire-intel

# Python backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# React frontend
cd frontend && npm install && cd ..
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key:
# OPENAI_API_KEY=sk-...
```

### 3. Run the data pipeline

```bash
make pipeline   # scrape → clean → embed (takes ~3 minutes)
```

Or step by step:

```bash
python scraper/scrape_jobs.py   # fetch 300-400 AI job postings
python pipeline/clean.py        # strip HTML, infer categories
python pipeline/embed.py        # embed into ChromaDB
```

### 4. Start the app

```bash
make dev        # starts both API (port 8000) and frontend (port 5173)
```

Or separately:

```bash
# Terminal 1
uvicorn api.main:app --reload --port 8000

# Terminal 2
cd frontend && npm run dev
```

Open **http://localhost:5173**

---

## Usage

### Browse jobs by role type
Go to `/jobs` — filter by category (AI Fullstack, AI Frontend, etc.) and tech tag.

### Ask the market a question
Go to `/search` — type any natural language question:
> "What Python libraries are required for AI backend roles?"
> "Which companies are hiring for LLM engineer positions?"

### Analyze your resume
Go to `/analyze` — upload your resume as `.pdf`, `.docx`, or `.txt`.

The agent will:
1. Infer your target role type from your background
2. Search the job market across 5 dimensions (skills, tools, salary, companies, experience)
3. Return a structured report: strengths, gaps, and prioritized recommendations

---

## Project Structure

```
techhire-intel/
├── scraper/
│   └── scrape_jobs.py       # RemoteOK API scraper (5 role-type tag groups)
├── pipeline/
│   ├── clean.py             # HTML strip, category inference, embedding text
│   └── embed.py             # OpenAI embeddings → ChromaDB
│   └── rag.py               # LangChain LCEL RAG chain
├── agent/
│   └── resume_agent.py      # LangChain tool-calling skills gap agent
├── api/
│   └── main.py              # FastAPI: /health /jobs /search /analyze
├── frontend/
│   └── src/
│       ├── api/client.ts    # Typed fetch wrappers
│       ├── components/      # Navbar
│       └── pages/           # Home, Jobs, Search, Analyze
├── data/                    # jobs.json (gitignored)
├── chroma_db/               # vector store (gitignored)
├── requirements.txt
├── Makefile
└── .env.example
```

---

## API Reference

| Endpoint | Method | Body / Params | Response |
|---|---|---|---|
| `/health` | GET | — | `{ status, jobs_loaded, agent_ready }` |
| `/jobs` | GET | `?tag=python&category=AI+Engineer&page=1` | Paginated job list |
| `/search` | POST | `{ "query": "..." }` | `{ answer }` from GPT-4o |
| `/analyze` | POST | `resume_text` form field or `.pdf/.docx/.txt` file | `{ analysis }` markdown |

Interactive docs: **http://localhost:8000/docs**

---

## Built With

- [LangChain](https://github.com/langchain-ai/langchain) — agent framework and LCEL RAG chain
- [ChromaDB](https://www.trychroma.com/) — local vector database
- [OpenAI API](https://platform.openai.com/) — embeddings and GPT-4o
- [FastAPI](https://fastapi.tiangolo.com/) — async Python API server
- [Vite](https://vitejs.dev/) + [Tailwind CSS](https://tailwindcss.com/) — frontend tooling
