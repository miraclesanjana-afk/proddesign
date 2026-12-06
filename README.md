# AgentForge

**End-to-end, multi-agent product design tool.** Give it a business brief and it returns three
design proposals with estimates, a RAG source plan, an end-to-end workflow and an interactive demo
— plus a live three-zone control room for the whole run.

![AgentForge workspace](docs/screenshots/workspace.png)

## What goes in / what comes out

| You provide | The agents design |
| --- | --- |
| a. Business requirements | a. At least three business design proposals |
| b. Tools the business owns | b. A rough estimate for each proposal |
| c. Target technology | c. The RAG source pack |
| d. Required APIs | d. End-to-end workflow for the accepted proposal |
| e. Source of data | e. A short, interactive demo of the workflow |

Everything is produced as a versioned artifact bundle you can inspect in the UI, download, or open
from `data/artifacts/{run_id}/`.

## Quickstart

Prerequisites: **Python 3.12+**, **Node 20+** and npm. This workspace already has an empty `.venv`.

```powershell
# 1. Backend dependencies
.\.venv\Scripts\python -m pip install -r backend\requirements.txt

# 2. Start the API (http://127.0.0.1:8000)
.\.venv\Scripts\python -m uvicorn app.main:app --reload --app-dir backend
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. A sample project (“Aurora HVAC Field Ops”) is seeded on first start;
click **Run pipeline**.

**Single-server option** (FastAPI serves the built UI):

```powershell
cd frontend
npm run build
cd ..
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend
```

Then open **http://127.0.0.1:8000**.

> On macOS/Linux use `.venv/bin/python` with the same arguments.

No API key is required: the default **mock LLM mode** runs the whole pipeline offline with
deterministic content generators. See [LLM modes](#llm-modes) to enable a live model.

## Configuration

Settings come from environment variables and an optional `.env` at the repository root
(existing environment variables always win). Start from `.env.example`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `AGENTFORGE_DATA_DIR` | `./data` | SQLite database and artifact storage |
| `AGENTFORGE_AUTO_SEED` | `true` | Seed the sample project on first start |
| `AGENTFORGE_CORS_ORIGINS` | `http://localhost:5173,...` | Allowed dev origins |
| `AGENTFORGE_LLM_MODE` | `mock` | `mock` or `live` |
| `OPENAI_API_KEY` | — | Required for `live` mode; server-side only |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used for narrative enrichment |

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  React + Tailwind control room (3 zones, SSE live updates)   │
└───────────────┬──────────────────────────────────────────────┘
                │ REST + Server-Sent Events
┌───────────────▼──────────────────────────────────────────────┐
│  FastAPI  ──  Orchestrator                                   │
│               checkpointed stages · human gates · event bus  │
│                                                              │
│   Product Strategy   Research & RAG   UI/UX Design           │
│   Engineering & Dev  Demo & Validation                       │
└───────────────┬───────────────────────────┬──────────────────┘
                │                           │
        SQLite (runs, events,          artifact bundle
        artifacts, decisions)          data/artifacts/{run_id}/
                │
        BM25 source index (per run)
```

Deliberately dependency-light and offline-first:

- **Custom async orchestrator** instead of a graph framework. It persists a stage checkpoint after
  every step, so runs survive restarts and pause cleanly at human gates.
- **BM25 retrieval** instead of a vector database. It is a real retriever, needs no embeddings, and
  sits behind a small interface (`backend/app/rag.py`) so a dense backend can be swapped in.
- **SQLite + local files** instead of Postgres/S3 for a single-user local tool.
- **In-process event bus** feeding SSE; swap for Redis pub/sub when running multiple workers.

## The pipeline

Twelve checkpointed stages, with two mandatory human gates:

| # | Stage | Agent |
| --- | --- | --- |
| 1 | Knowledge intake & source research | Research & RAG |
| 2 | PRD & requirement synthesis | Product Strategy |
| 3 | Three business design proposals | Product Strategy |
| 4 | Effort, cost & timeline estimates | Engineering & Dev |
| 5 | **Gate: proposal review** (accept / revise / reject) | Human |
| 6 | RAG source design | Research & RAG |
| 7 | UX flows & wireframes | UI/UX Design |
| 8 | Solution architecture & contracts | Engineering & Dev |
| 9 | End-to-end workflow & backlog | Engineering & Dev |
| 10 | Interactive demo build | Demo & Validation |
| 11 | Validation & quality gate | Demo & Validation |
| 12 | **Gate: demo review** | Human |

Each stage writes artifacts, updates the agent confidence, emits typed events, and updates the
node graph. A run is resumable after a server restart; decisions are persisted with a note.

## Agents

| Agent | Accent | Responsibility |
| --- | --- | --- |
| Orchestrator | Muted gray | Routing, stage lifecycle, human gates, budget guardrails |
| Product Strategy | Electric Violet `#8B5CF6` | Research synthesis, PRD, proposals, scoring |
| Research & RAG | Electric Violet (sub-role) | Source grounding, knowledge design |
| UI/UX Design | Cyan Spark `#06B6D4` | Screens, component library, wireframes, flows |
| Engineering & Dev | Emerald Green `#10B981` | Estimates, architecture, API/SQL contracts, workflow |
| Demo & Validation | Emerald Green (sub-role) | Demo bundle, structural validation |

Human-in-the-loop is a **state**, not an agent, and is shown in Amber `#F59E0B`.

## RAG

Two layers:

1. **Platform RAG** – provided sources are chunked (600 tokens / 90 overlap) and retrieved with
   BM25. Evidence snippets with source labels are attached to the PRD and proposals.
2. **Deliverable RAG pack** – for the accepted proposal, the Research agent designs the knowledge
   base the product will need: source inventory, chunking, metadata schema, hybrid retrieval
   settings, guardrails, eval queries and quality metrics.

## LLM modes

- **`mock` (default)** – deterministic, domain-aware content generators produce every artifact.
  No network, no key, repeatable output. This is what the demo and tests use.
- **`live`** – when `AGENTFORGE_LLM_MODE=live` and `OPENAI_API_KEY` are set, agents enrich key
  narratives (executive summary, recommendation, workflow narrative) through an
  OpenAI-compatible chat-completions API. Structural output is still generated and validated
  locally, and any network/parse failure falls back to the deterministic draft. Token usage is
  metered per agent and shown in the HITL console.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Service and LLM mode |
| GET | `/api/meta` | Agents, stages, model info |
| POST/GET | `/api/projects` | Create / list projects |
| GET | `/api/projects/{id}` | Project with sources and runs |
| POST | `/api/projects/{id}/sources` | Add a text note or fetch a URL |
| POST | `/api/projects/{id}/runs` | Start a pipeline run |
| GET | `/api/runs/{id}` | Full run detail (graph, agents, metrics, gate) |
| GET | `/api/runs/{id}/events` | SSE event stream (replay + live) |
| POST | `/api/runs/{id}/decision` | Accept / revise / reject a gate |
| POST | `/api/runs/{id}/commands` | Natural-language command console |
| GET | `/api/runs/{id}/artifacts` | Artifact index |
| GET | `/api/runs/{id}/artifacts/{name}` | Artifact content (add `?download=1`) |
| GET | `/api/runs/{id}/preview` | Generated demo HTML |

Interactive API docs: http://127.0.0.1:8000/docs

## Generated artifact bundle

A completed run produces 24 artifacts:

```
research/evidence.md
strategy/prd.md · proposals.json · proposals.md · recommendation.md
estimates/estimates.json · estimates.md
rag/rag-source-pack.md · rag-source-pack.json
ux/ux-spec.md · component-library.json
architecture/architecture.md · openapi.yaml · schema.sql
workflow/workflow.md · workflow.mmd
demo/index.html · server.py · App.jsx · seed.json · walkthrough.md · README.md
validation/report.md
summary.md
```

The demo bundle is intentionally runnable: open `demo/index.html` directly, or
`uvicorn server:app --port 8001` for the mock API. Estimates are **planning-grade, not quotes**.

## Frontend

React 18 + TypeScript + Vite + Tailwind CSS, with a custom SVG node canvas (no graph dependency).

- **Left sidebar** – agent roster with geometric avatars and live status dots: pulsing = thinking,
  solid = idle, amber ring = awaiting approval. Collapsible on desktop, horizontal on mobile.
- **Center stage** – tabs for the architecture graph and the real-time product mockup. Glowing
  directional edges, HITL gate nodes, clickable stage cards opening an artifact inspector, and a
  frosted-glass agent-handoff overlay (`backdrop-blur: 12px`).
- **Right panel** – HITL console: iteration time, cost, token efficiency, per-agent confidence
  bars, proposal/demo gate actions, the activity ledger, and a natural-language command input
  with an Electric Violet focus glow.

### Design tokens

| Token | Hex | Use |
| --- | --- | --- |
| `canvas` | `#111827` | Application background |
| `layer` | `#1F2937` | Cards, sidebar, containers |
| `ink` | `#F9FAFB` | Primary text |
| `muted` | `#9CA3AF` | Secondary text and inactive borders |
| `strategy` | `#8B5CF6` | Product Strategy / commands |
| `ux` | `#06B6D4` | UI/UX Design |
| `eng` | `#10B981` | Engineering / validation |
| `hitl` | `#F59E0B` | Human review gates |

![Intake](docs/screenshots/intake.png)

## Tests and verification

```powershell
# Unit tests – brief analysis and the content engine
.\.venv\Scripts\python -m unittest discover -s backend\tests -v

# Full in-process pipeline (temp database, both gates accepted, 24 artifacts checked)
.\.venv\Scripts\python backend\scripts\smoke_test.py

# HTTP end-to-end against a running server (leaves a completed run behind)
.\.venv\Scripts\python backend\scripts\http_e2e.py

# Frontend type-check + production build
cd frontend; npm run build
```

Visual verification uses Playwright with the system Edge install:
`.\.venv\Scripts\python scripts\screenshot.py` (optional dev dependency; screenshots land in
`data/screenshots`).

The generated artifacts are also validated for real syntax: OpenAPI parses as YAML, the SQL schema
executes on SQLite, every JSON file parses, the demo JavaScript passes `node --check`, and the mock
FastAPI server compiles.

![Generated demo](docs/screenshots/demo.png)

## Repository layout

```
mta/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, sample seed, static UI mount
│   │   ├── api.py             # REST + SSE endpoints
│   │   ├── orchestrator.py    # stage graph, gates, run lifecycle
│   │   ├── runtime.py         # events, artifacts, metrics, product context
│   │   ├── domain.py         # brief → domain-aware product context
│   │   ├── rag.py            # chunking + BM25 retrieval
│   │   ├── llm.py            # optional OpenAI-compatible enrichment
│   │   ├── database.py       # SQLite repository
│   │   ├── agents/           # the five agents
│   │   └── content/          # deterministic artifact generators
│   ├── scripts/              # smoke_test.py, http_e2e.py
│   ├── tests/                # stdlib unittest suite
│   └── requirements.txt
├── frontend/                 # React + Tailwind control room
├── docs/screenshots/
├── scripts/screenshot.py     # Playwright visual check
├── data/                     # runtime: SQLite + artifacts (gitignored)
└── README.md
```

## Security & scope

AgentForge is a **single-user local tool**: there is no authentication or tenant isolation yet, so
do not expose it to a network. API keys are read from the environment, never stored in the database
or artifacts. Artifact paths are constrained to the run directory. Uploaded text is capped at
200 KB per source and 30 sources per project.

## Roadmap

- Auth, multi-user workspaces, Postgres + pgvector, Redis/queue-backed workers.
- PDF/DOCX ingestion and richer connectors alongside the existing URL ingestion.
- Full LLM-driven agents with JSON-schema validation per stage (live mode currently enriches
  narrative sections).
- Proposal revision loop that regenerates downstream artifacts from a gate note.
- Interactive graph editing, artifact diffing between runs, and a zip export of the bundle.
