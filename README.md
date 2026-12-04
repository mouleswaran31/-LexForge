# LexGuard AI — Multi-Agent Legal Regulatory Conflict & Compliance Engineering System

> [!WARNING]
> **Compliance-Engineering Draft Disclaimer**: All analyses, conflict classifications, architecture blueprints, and compliance reports produced by LexGuard AI are automated compliance-engineering drafts, **not formal legal counsel**. Qualified legal counsel must review every statutory interpretation before regulatory reliance.

LexGuard AI is a full-stack compliance engineering platform built **strictly without Google ADK, without Google Cloud Run, and without Supabase**, using:
- **Six independent Python agent modules** (`backend/agents/*.py`) coordinated by a **custom Python orchestrator** (`backend/orchestrator.py`)
- **Direct Gemini API** reasoning and embeddings via `google-genai`
- **PyMuPDF + BM25 + Built-in SQLite + Cosine Vector Search** hybrid statutory extraction & persistence
- **Deterministic Verbatim Citation Verification & Mandatory Rights Protection**
- **React 19 + Vite (JavaScript) + Tailwind CSS + Recharts + Axios** dark navy enterprise UI
- **Vercel-compatible deployment** (`frontend/dist` static SPA + `api/index.py` Python Serverless Function)

---

## 1. Architecture (No ADK / No Cloud Run / No Supabase)

| Module | Responsibility |
|---|---|
| `backend/agents/retrieval_agent.py` | **Agent 1 (Retrieval)**: Hybrid BM25 + Gemini `gemini-embedding-001` (`768`-dim) + SQLite cosine vector search with RRF fusion. |
| `backend/agents/obligation_agent.py` | **Agent 2 (Obligation Extraction)**: Extracts structured obligations anchored to verbatim quotations, section numbers, and page numbers. |
| `backend/agents/conflict_agent.py` | **Agent 3 (Conflict Detection)**: Classifies pairwise tensions into `direct_conflict`, `apparent_conflict`, or `implementation_difficulty` with applicability conditions & technical workarounds. |
| `backend/agents/citation_rights_agent.py` | **Agent 4 (Citation & Mandatory Rights Verification)**: Invokes deterministic `CitationVerifier` (exact quote/section/page/doc match -> rejects mismatches as `UNVERIFIED`) and `MandatoryRightsGuard` (never weakens erasure, breach SLA, or explicit consent). |
| `backend/agents/architecture_agent.py` | **Agent 5 (Compliance Architecture Designer)**: Designs concrete technical safeguards honoring deterministic `BLOCKED` / `APPROVED` gates. |
| `backend/agents/amendment_agent.py` | **Agent 6 (Amendment Monitoring)**: Diffs previous vs simulated wording, traces modified sections, obligations, conflicts, and architecture components, preserves the original corpus, and creates a new versioned report. |
| `backend/db/repository.py` | `SQLiteLexGuardRepository` (WAL mode + vector JSON storage) & `InMemoryLexGuardRepository` for isolated tests. |
| `backend/orchestrator.py` | Custom sequential/validated coordinator writing stage checkpoints, `agent_execution_logs`, obligations, conflicts, blueprints, and versioned reports. |

---

## 2. Environment Variables (`.env`)

Copy `.env.example` to `.env` (never commit `.env` or expose `GOOGLE_API_KEY` in `frontend/`):

| Variable | Side | Purpose |
|---|---|---|
| `GOOGLE_API_KEY` | Server only | Google AI Studio / Gemini API key used by `google-genai` (LLM + embeddings). |
| `GEMINI_MODEL` | Server only | Gemini model ID (default: `gemini-3.5-flash-lite`). |
| `LEXGUARD_DB_PATH` | Server only | SQLite database file path (default: `data/lexguard.db` locally; `/tmp/lexguard.db` automatically on Vercel). |
| `VITE_API_BASE_URL` | Frontend build | `http://127.0.0.1:8000` for local dev; leave empty (`""`) on Vercel for same-origin `/api/*` routing. |

---

## 3. Windows Local Installation & Testing

```powershell
# 1. Create and activate Python 3.12+ virtual environment
cd e:\hack2skill\LexForge
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install backend & test dependencies
pip install -r backend/requirements-dev.txt

# 3. Install frontend dependencies
npm install --prefix frontend

# 4. Run backend automated tests (PyMuPDF, SQLite persistence, retrieval, citation rejection, rights guard, amendments, API)
.\.venv\Scripts\pytest.exe --cov=backend -v

# 5. Run frontend tests & production build
npm test --prefix frontend
npm run build --prefix frontend
```

### Run Locally (2 Terminals — Zero External DB Setup)
```powershell
# Terminal 1: FastAPI backend + automatic SQLite at data/lexguard.db (http://127.0.0.1:8000)
.\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: React + Vite frontend (http://127.0.0.1:5173)
npm run dev --prefix frontend
```

*(Optional local background worker for `async_mode=true` queued jobs: `.\.venv\Scripts\python.exe -m backend.worker`)*

---

## 4. Vercel Deployment (Pure Vite Frontend)

[`vercel.json`](vercel.json) configures Vercel with `"framework": "vite"` to build and deploy `frontend/dist` directly (with `api/` removed so Vercel does not run Python serverless builds or emit FastAPI preset conflicts).

### Connecting the Python Backend
- For local full-stack use, run `uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload` alongside `npm run dev`.
- To connect a deployed Vercel frontend to a hosted FastAPI backend (`backend/main.py`), set `VITE_API_BASE_URL` in **Vercel → Settings → Environment Variables** and add your Vercel origin to `CORS_ORIGINS` on the backend.
