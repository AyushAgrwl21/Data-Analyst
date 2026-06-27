# Agentic Autonomous Data Analyst

A full-stack, agentic data analysis platform that ingests CSV/XLSX datasets, runs an automated multi-agent pipeline (analysis → cleaning → EDA → visualization → insights), supports natural-language chat over data, and generates PDF/HTML reports.

**Stack:** React + TypeScript + Vite + Tailwind (frontend) · FastAPI + LangGraph + Gemini + Pandas + Plotly + SQLite (backend)

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [API Documentation](#api-documentation)
- [LangGraph Pipeline](#langgraph-pipeline)
- [Gemini Integration](#gemini-integration)
- [SQLite & Storage](#sqlite--storage)
- [Report Generation](#report-generation)
- [Testing](#testing)
- [Technical Debt](#technical-debt)
- [Future Improvements](#future-improvements)

---

## Features

| Area | Capability |
|------|------------|
| **Upload** | Drag-and-drop CSV/XLSX upload with progress, validation, and metadata extraction |
| **Analysis** | Column profiling, dtype detection, null/duplicate stats, numerical/categorical summaries |
| **Cleaning** | Dedup, dtype correction, missing-value imputation (SimpleImputer), outlier handling (IQR + IsolationForest), quality score (0–100) |
| **EDA** | Descriptive statistics, correlation analysis, distribution metrics, category/trend summaries |
| **Visualization** | Auto-generated Plotly charts (histogram, box, bar, line, heatmap) saved as HTML |
| **Insights** | Gemini-powered insights, trends, anomalies, and recommendations (rule-based fallback) |
| **LangGraph Pipeline** | Orchestrated 5-agent workflow with shared state, retry, skip-on-failure, execution logging |
| **Chat With Data** | Natural-language Q&A via allow-listed Pandas operations (no arbitrary code execution) |
| **Reports** | PDF (ReportLab) + HTML (Jinja2) reports with 7 structured sections |
| **Dashboard UI** | Responsive React app: Upload, Analysis (tabbed), Chat, Reports |

---

## Architecture

```mermaid
flowchart TB
  subgraph Frontend["Frontend (React + Vite :5173)"]
    UP[Upload Page]
    AN[Analysis Page]
    CH[Chat Page]
    RP[Reports Page]
    RQ[TanStack Query]
    ZS[Zustand Store]
  end

  subgraph Backend["Backend (FastAPI :8000)"]
    API[REST API Routes]
    SVC[Services Layer]
    LG[LangGraph Pipeline]
    AGT[Domain Agents]
    LLM[LLMService · Gemini]
  end

  subgraph Storage["Persistence"]
    DB[(SQLite · datasets)]
    FS[File System · uploads/ reports/]
  end

  UP & AN & CH & RP --> RQ --> API
  UP --> ZS
  API --> SVC
  SVC --> AGT
  SVC --> LG
  LG --> AGT
  AGT --> LLM
  SVC --> DB
  AGT --> FS
```

### Layered Backend Design

```
HTTP Request
  → API Route          (app/api/routes/*.py)
  → Service            (app/services/*_service.py)
  → Agent / Graph      (app/agents/*_agent.py, graph.py)
  → Pydantic Schema    (app/schemas/*.py)
  → SQLite / Files
```

### Frontend Design

```
Page → Hook (TanStack Query / Zustand) → Service (Axios) → /api → Backend
```

Shared UI primitives live in `frontend/src/components/ui/`. Feature components are grouped by domain (`analysis/`, `chat/`, `reports/`).

---

## Project Structure

```
Data Analyst/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, middleware, router registration
│   │   ├── api/routes/             # REST endpoints
│   │   ├── agents/                 # LangGraph + domain agents
│   │   │   ├── graph.py            # LangGraph orchestration
│   │   │   ├── state.py            # Shared AgentState
│   │   │   ├── chat_agent.py       # Chat With Data
│   │   │   └── report_generator.py # PDF + HTML reports
│   │   ├── services/               # Business orchestration
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── models/dataset.py       # SQLite ORM (only active model)
│   │   ├── core/                   # config, database, logging, exceptions
│   │   ├── reports/templates/      # Jinja2 HTML template
│   │   └── utils/                  # DataFrame loading, file helpers
│   ├── tests/                      # 69 pytest tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/                  # Upload, Analysis, Chat, Reports
│   │   ├── components/             # UI + feature components
│   │   ├── hooks/                  # React Query hooks
│   │   ├── services/               # Axios API clients
│   │   ├── store/appStore.ts       # Zustand (active dataset)
│   │   └── types/                  # TypeScript API contracts
│   └── .env.example
└── README.md
```

---

## Setup Instructions

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | ≥ 3.11 | Backend runtime |
| Node.js | ≥ 18 LTS | Frontend build & dev server |
| Gemini API key | Optional | AI insights, chat planning, pipeline insights |

### 1. Backend

```powershell
cd backend

# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Configure environment
copy .env.example .env
# Edit .env — set GEMINI_API_KEY if using Gemini features

# Run the API server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)  
Interactive docs: [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs)

### 2. Frontend

```powershell
cd frontend

npm install
copy .env.example .env.local   # optional — defaults work with Vite proxy

npm run dev
```

Open: [http://localhost:5173](http://localhost:5173)

The Vite dev server proxies `/api` → `http://127.0.0.1:8000`.

### 3. Quick Smoke Test

1. Upload `backend/tests/fixtures/sales_dataset.csv` on the Upload page.
2. On Analysis, click **Run Full Pipeline** and explore all tabs.
3. On Chat, ask: *"Which region has highest sales?"*
4. On Reports, click **Generate Report** and download HTML/PDF.

---

## API Documentation

Base URL: `/api`  
All responses are JSON unless noted. Errors return `{ "error": "...", "detail": "...", "request_id": "..." }`.

### System

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness probe — `{ status, version, environment }` |

### Upload

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/upload` | Upload CSV/XLSX (multipart `file`) → `{ file_id, filename, row_count, column_count }` |

### Dataset Analysis

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/datasets/{file_id}/analysis` | Column profiling and dataset summary |
| `POST` | `/datasets/{file_id}/clean` | Run cleaning agent → `CleaningResult` |
| `GET` | `/datasets/{file_id}/eda` | Exploratory data analysis → `EDAResponse` |
| `POST` | `/datasets/{file_id}/visualizations` | Generate Plotly charts → `VisualizationResponse` |
| `GET` | `/datasets/{file_id}/charts/{chart_id}` | Serve chart HTML (for iframe embedding) |
| `POST` | `/datasets/{file_id}/insights` | Generate insights · Query: `use_gemini` (default `true`) |

### LangGraph Pipeline

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/pipeline/workflow` | JSON description of the agent graph |
| `POST` | `/datasets/{file_id}/pipeline` | Run full pipeline · Query: `use_gemini` (default `false`), `max_retries` (0–5, default `2`) |

**Pipeline response:** `{ dataset_id, status, error, failed_steps, execution_log, analysis_result, cleaning_result, eda_result, visualization_result, insight_result }`

### Chat With Data

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/datasets/{file_id}/chat` | Body: `{ "question": "..." }` · Query: `use_gemini` (default `false`) |

**Chat response:** `{ dataset_id, question, intent, operation, answer, plan, columns_used, row_count, data }`

### Reports

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/datasets/{file_id}/reports` | Generate HTML + PDF · Query: `use_gemini` (default `false`) |
| `GET` | `/datasets/{file_id}/reports/download` | Download report · Query: `format=html\|pdf` |

---

## LangGraph Pipeline

**File:** `backend/app/agents/graph.py`  
**State:** `backend/app/agents/state.py` (`AgentState` TypedDict)

```mermaid
flowchart LR
    START((START)) --> A[Analyzer]
    A --> C[Cleaner]
    C --> E[EDA]
    E --> V[Visualization]
    V --> I[Insight]
    I --> END((END))

    A -.->|retry| A
    C -.->|retry| C
    E -.->|retry / skip| E
    V -.->|retry / skip| V
    I -.->|retry / skip| I
    A -->|critical fail| END
    C -->|critical fail| END
```

| Step | Agent | Critical? | On failure |
|------|-------|-----------|------------|
| Analyzer | `DatasetAnalyzer` | Yes | Retry → stop pipeline |
| Cleaner | `DataCleaningAgent` | Yes | Retry → stop pipeline |
| EDA | `EDAAgent` | No | Retry → skip, continue |
| Visualization | `VisualizationAgent` | No | Retry → skip, continue |
| Insight | `InsightAgent` | No | Retry → skip, continue |

**Shared state fields:** `dataset_id`, `file_path`, agent result dicts, `execution_log`, `failed_steps`, `step_retries`, `use_gemini`, `cleaned_file_path`.

**Verified:** 6 graph tests pass (`tests/test_graph.py`, `tests/test_pipeline_api.py`).

---

## Gemini Integration

**Service:** `backend/app/services/llm_service.py`  
Uses `google-generativeai` directly (not LangChain). Model defaults to `gemini-1.5-flash`.

| Consumer | Purpose | Fallback |
|----------|---------|----------|
| `InsightAgent` | Structured insights JSON | Rule-based from EDA |
| `ChatWithDataAgent` | Optional NL query planning | Rule-based `IntentInterpreter` |
| LangGraph insight node | Pipeline insight step | `generate_fallback()` |
| `ReportService` | Insight section when `use_gemini=true` | `generate_fallback()` |

**Configuration:** `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env`.

**Security (Chat):** Gemini selects from an allow-list of 15 Pandas operations only. No `eval`/`exec`. Column names validated against the dataset schema.

**Note:** Frontend currently hardcodes `use_gemini=false` in all hooks. The `/insights` endpoint defaults to `use_gemini=true` on the backend.

---

## SQLite & Storage

**Database:** `backend/app/core/database.py`  
- Async SQLAlchemy + `aiosqlite`  
- File: `./data_analyst.db` (configurable via `DATABASE_URL`)  
- Single table: `datasets` (upload metadata and status)

**File system (not in DB):**

| Path | Contents |
|------|----------|
| `uploads/` | Original uploaded files |
| `uploads/cleaned/` | Cleaned CSV outputs |
| `uploads/charts/{id}/` | Plotly HTML charts |
| `reports/{id}/` | Generated HTML + PDF reports |
| `logs/` | Application logs |

Analysis artifacts, insights, chat history, and report metadata are **not persisted in SQLite** — only dataset upload records are.

---

## Report Generation

**Flow:** `POST /reports` → `ReportService` → runs analyzer, cleaner, EDA, visualization, insight agents → `ReportGenerator`

**Output:**
- `reports/{file_id}/report_{file_id}.html` — Jinja2 template (`app/reports/templates/report.html.j2`)
- `reports/{file_id}/report_{file_id}.pdf` — ReportLab programmatic PDF

**Sections:** Executive Summary · Dataset Overview · Data Quality · EDA Results · Visualizations · Insights · Recommendations

**Verified:** Report unit + API tests pass. PDF lists chart titles but does not embed Plotly images.

**Note:** Report generation runs agents independently — it does **not** invoke the LangGraph pipeline (parallel orchestration, potential duplicate work).

---

## Testing

### Backend (69 tests)

```powershell
cd backend
python -m pytest tests/ -v
```

| Suite | Coverage |
|-------|----------|
| `test_upload.py`, `test_analysis_api.py` | Upload + analysis API |
| `test_cleaning_*.py` | Cleaning agent + API |
| `test_eda_agent.py`, `test_visualization_agent.py`, `test_insight_agent.py` | Agent units |
| `test_graph.py`, `test_pipeline_api.py` | LangGraph orchestration |
| `test_chat_*.py` | Chat agent + API |
| `test_report_*.py` | Report generator + API |
| `test_foundation.py`, `test_health.py`, `test_config.py` | App infrastructure |

### Frontend

```powershell
cd frontend
npm run type-check
npm run build
```

No frontend unit or E2E tests exist yet.

### Manual E2E

1. Start backend + frontend (see Setup).
2. Upload → Analysis (Run Pipeline) → Chat → Reports.
3. Confirm API health indicator is green in the top bar.

---

## Technical Debt

| Category | Issue | Severity |
|----------|-------|----------|
| **Dependencies** | `pyproject.toml` lists unused packages (`langchain`, `langchain-google-genai`, `kaleido`, `weasyprint`); `requirements.txt` is the accurate runtime list | Medium |
| **Orchestration** | Pipeline (`graph.py`) and report generation (`report_service.py`) duplicate agent orchestration | Medium |
| **Defaults** | Inconsistent `use_gemini` defaults across API routes and services | Low |
| **Async** | `asyncio.run()` inside sync LangGraph insight node — fragile in nested async contexts | Medium |
| **Persistence** | No DB tables for analysis results, insights, chat sessions, or report metadata | Medium |
| **Stubs** | ~15 scaffold files never implemented (`app/database/`, stub ORM models, `app/reports/renderer.py`) | Low |
| **Security** | No authentication, authorization, or rate limiting | High (production) |
| **Frontend** | No tests, no ESLint config (script exists), unused Radix dependencies | Medium |
| **Frontend** | POST endpoints used as React Query queries (side effects on refetch) | Low |
| **Frontend** | Chat history in-memory only; no Gemini toggle in UI | Low |
| **Reports** | PDF does not embed chart images; visualization section is text-only | Low |
| **API contract** | Frontend types manually mirror backend schemas — no OpenAPI codegen | Low |

---

## Future Improvements

### High Priority

1. **Unify orchestration** — Make report generation a LangGraph node or have it consume cached pipeline results.
2. **Persist analysis artifacts** — Store EDA, insights, and report metadata in SQLite or a document store.
3. **Authentication** — API keys or JWT for multi-user deployments.
4. **Dependency cleanup** — Align `pyproject.toml` with `requirements.txt`; remove unused LangChain/WeasyPrint/Kaleido deps.
5. **Frontend tests** — Vitest component tests + Playwright E2E for upload → pipeline → chat flow.

### Medium Priority

6. **Gemini toggle in UI** — Expose `use_gemini` setting in Analysis/Chat/Reports pages.
7. **Dataset management** — List/browse previously uploaded datasets from SQLite.
8. **Embed charts in PDF** — Use Kaleido or Plotly static export for report PDFs.
9. **OpenAPI codegen** — Generate TypeScript types from FastAPI OpenAPI spec.
10. **Chat persistence** — Store chat sessions in SQLite (`chat_session` model stub exists).
11. **Async LangGraph nodes** — Refactor insight node to native async instead of `asyncio.run()`.

### Nice to Have

12. **Real-time pipeline progress** — WebSocket or SSE streaming of `execution_log` entries.
13. **Supervisor agent** — Dynamic routing via LangGraph supervisor pattern (stub exists).
14. **Export cleaned data** — Download cleaned CSV from the UI.
15. **Dark mode toggle** — CSS variables already defined in `index.css`.
16. **Docker Compose** — One-command dev environment for backend + frontend.
17. **Column-level chat context** — Highlight columns referenced in chat answers on the Analysis page.

---

## Review Summary (Verified)

| Area | Status | Notes |
|------|--------|-------|
| Backend architecture | ✅ Solid | Route → Service → Agent layering; typed exceptions; structured logging |
| Frontend architecture | ✅ Solid | Pages, hooks, services, typed contracts; responsive layout |
| API contracts | ✅ Aligned | Frontend types match backend Pydantic schemas; 13 endpoints registered |
| LangGraph workflow | ✅ Working | 5-node pipeline, retry/skip, execution logging; 6 tests pass |
| Gemini integration | ✅ Working | Centralized `LLMService`; fallbacks when key missing |
| SQLite usage | ⚠️ Minimal | Only `datasets` table; artifacts on disk |
| Report generation | ✅ Working | HTML + PDF; 3 tests pass; charts not embedded in PDF |

**Backend test suite:** 69 passed (as of last run).

---

## License

Master's-level academic / portfolio project. Add a license file before public distribution.
