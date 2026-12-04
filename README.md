# LexGuard AI — Multi-Agent Legal Regulatory Conflict & Compliance Engineering System

> [!WARNING]
> **Compliance-Engineering Draft Disclaimer**: All analyses, conflict classifications, architecture blueprints, and compliance reports produced by LexGuard AI are automated compliance-engineering drafts, **not formal legal counsel**. Qualified legal counsel must review every statutory interpretation before regulatory reliance.

LexGuard AI is a full-stack compliance engineering platform built **strictly without Google ADK and without Google Cloud Run**, using:
- **Six independent Python agent modules** (`backend/agents/*.py`) coordinated by a **custom Python orchestrator** (`backend/orchestrator.py`)
- **Direct Gemini API** reasoning and embeddings via `google-genai`
- **PyMuPDF + BM25 + Supabase pgvector** hybrid statutory extraction & retrieval
- **Deterministic Verbatim Citation Verification & Mandatory Rights Protection**
- **React 19 + Vite (JavaScript) + Tailwind CSS + Recharts + Axios** dark navy enterprise UI
- **Vercel-compatible deployment** (`frontend/dist` static SPA + `api/index.py` Python Serverless Function + optional external `backend/worker.py` for heavy Supabase-queued jobs)

---

## 1. Architecture (No Google ADK / No Cloud Run)

| Module | Responsibility |
|---|---|
| `backend/agents/retrieval_agent.py` | **Agent 1 (Retrieval)**: Hybrid BM25 + Gemini `gemini-embedding-001` (`768`-dim) + Supabase `pgvector` RPC (`match_legal_chunks`) with RRF fusion. |
| `backend/agents/obligation_agent.py` | **Agent 2 (Obligation Extraction)**: Extracts structured obligations anchored to verbatim quotations, section numbers, and page numbers. |
| `backend/agents/conflict_agent.py` | **Agent 3 (Conflict Detection)**: Classifies pairwise tensions into `direct_conflict`, `apparent_conflict`, or `implementation_difficulty` with applicability conditions & technical workarounds. |
| `backend/agents/citation_rights_agent.py` | **Agent 4 (Citation & Mandatory Rights Verification)**: Invokes deterministic `CitationVerifier` (exact quote/section/page/doc match -> rejects mismatches as `UNVERIFIED`) and `MandatoryRightsGuard` (never weakens erasure, breach SLA, or explicit consent). |
| `backend/agents/architecture_agent.py` | **Agent 5 (Compliance Architecture Designer)**: Designs concrete technical safeguards honoring deterministic `BLOCKED` / `APPROVED` gates. |
| `backend/agents/amendment_agent.py` | **Agent 6 (Amendment Monitoring)**: Diffs previous vs simulated wording, traces modified sections, obligations, conflicts, and architecture components, preserves the original corpus, and creates a new versioned report. |
| `backend/orchestrator.py` | Custom sequential/validated coordinator writing stage checkpoints, `agent_execution_logs`, obligations, conflicts, blueprints, and versioned reports. |

---

## 2. Environment Variables (`.env`)

Copy `.env.example` to `.env` (never commit `.env` or expose secret keys in `frontend/`):

| Variable | Side | Purpose |
|---|---|---|
| `GOOGLE_API_KEY` | Server only | Google AI Studio / Gemini API key used by `google-genai` (LLM + embeddings). |
| `GEMINI_MODEL` | Server only | Gemini model ID (default: `gemini-3.5-flash-lite`). |
| `SUPABASE_URL` | Server only | Supabase project HTTPS URL (`https://<ref>.supabase.co`). |
| `SUPABASE_ANON_KEY` | Server only | Supabase anon public key (optional when service role is set). |
| `SUPABASE_SERVICE_ROLE_KEY` | Server only | Supabase service-role key used by FastAPI & `backend/worker.py` (`never` prefix with `VITE_`). |
| `VITE_API_BASE_URL` | Frontend build | `http://127.0.0.1:8000` for local dev; leave empty (`""`) on Vercel for same-origin `/api/*` routing. |

---

## 3. Supabase Database Setup

1. Create a Supabase project and open the **SQL Editor**.
2. Execute [`supabase/migrations/001_init_lexguard.sql`](supabase/migrations/001_init_lexguard.sql) to enable `pgvector`, create `legal_documents`, `legal_chunks` (`vector(768)` + HNSW index + `match_legal_chunks` RPC), `analysis_jobs`, `obligations`, `conflicts`, `architecture_blueprints`, `amendments`, `compliance_reports`, and `agent_execution_logs`.

*(Note: When `SUPABASE_URL` is unset during local evaluation or `pytest`, LexGuard transparently runs against `InMemoryLexGuardRepository` and reports `databaseMode: "in_memory"` on `/health`.)*

---

## 4. Windows Local Installation & Testing

```powershell
# 1. Create and activate Python 3.12+ virtual environment
cd e:\hack2skill\LexForge
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install backend & test dependencies
pip install -r requirements.txt pytest pytest-asyncio pytest-cov

# 3. Install frontend dependencies
npm install --prefix frontend

# 4. Run backend automated tests (PyMuPDF, retrieval, citation rejection, rights guard, amendments, API)
.\.venv\Scripts\pytest.exe --cov=backend -v

# 5. Run frontend tests & production build
npm test --prefix frontend
npm run build --prefix frontend
```

### Run Locally (2 or 3 Terminals)
```powershell
# Terminal 1: FastAPI backend (http://127.0.0.1:8000)
.\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: React + Vite frontend (http://127.0.0.1:5173)
npm run dev --prefix frontend

# Terminal 3 (Optional): External background worker for async_mode=true queued jobs
.\.venv\Scripts\python.exe -m backend.worker
```

---

## 5. Vercel Deployment & Execution Limit Guidance

[`vercel.json`](vercel.json) configures Vercel to build `frontend/dist` and route `/api/(.*)` and `/health` to the Python Serverless Function entrypoint [`api/index.py`](api/index.py).

### Critical Vercel Python Runtime Limits & Mitigations
1. **Uncompressed Dependency Size Limit (250 MB)**:
   - Newer PyMuPDF `2.x` releases (`pymupdf-layout`) transitively install `onnxruntime` + `numpy`, exceeding Vercel's 250 MB bundle ceiling (`~312 MB` measured).
   - [`requirements.txt`](requirements.txt) intentionally pins **`pymupdf>=1.25.0,<1.26.0`** (`PyMuPDF 1.25.5`, ~16.6 MB wheel) without `onnxruntime` so the bundle stays safely inside Vercel's Python Serverless limit.
2. **Serverless Execution Timeout (10s–60s)**:
   - Synchronous 5-agent LLM pipelines over large multi-PDF corpora can exceed Vercel function timeouts (`maxDuration: 60` in `vercel.json`).
   - **Recommended pattern in production**: Set `async_mode=true` on `POST /api/analysis/run` so Vercel immediately persists a `queued` job in Supabase (`202 Accepted`), run `python -m backend.worker` on any persistent Python host/cron to process `analysis_jobs` asynchronously, and poll `GET /api/analysis/{id}` from the React UI.
   - Synchronous endpoints (`/health`, `/api/documents`, `/api/obligations`, `/api/conflicts`, `/api/reports/{id}`, `/api/amendments/history`, `/api/agents/status`) execute cleanly within Vercel Serverless limits.

### Deploy to Vercel
1. Push the repository to GitHub.
2. Import the repository in **Vercel** (leave Root Directory empty `.`; build command & output directory come from `vercel.json`).
3. Set server-side Environment Variables in Vercel:
   - `GOOGLE_API_KEY`
   - `GEMINI_MODEL=gemini-3.5-flash-lite`
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `VITE_API_BASE_URL=` *(empty so the SPA calls same-origin `/api/*`)*
4. Deploy and verify `GET https://<your-app>.vercel.app/health`.
