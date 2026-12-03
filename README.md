# RepoChat

Paste a public GitHub repo URL, and chat with its codebase. RepoChat clones the repo, parses it into
AST-aware chunks, indexes it for hybrid search, and answers your questions with exact file/line
citations — plus an auto-generated overview and architecture diagram so you know where to start.

> Demo: `docs/demo.gif` (placeholder — record a run through `npm run dev` + `uv run uvicorn` and drop it here)

## Why this exists

Reading an unfamiliar codebase by grepping around is slow. RepoChat is a focused RAG system built to
answer "where does X happen and how does it work?" for any public repo, with answers that are
*checkable* — every claim links back to the exact lines it came from — instead of a chatbot that
sounds confident and isn't.

## Features

- **Paste a URL, get a working knowledge base.** Shallow clone → noise/binary filtering → tree-sitter
  AST chunking (Python, JS/TS, Java, Go, with a plain-text fallback for everything else) → local
  embeddings → hybrid vector+keyword index, with live ingestion progress in the UI.
- **Cited, streamed answers.** A LangGraph workflow classifies the question, rewrites it for retrieval,
  runs hybrid search (dense vectors + BM25) with cross-encoder reranking, grades relevance and
  retries once if the first pass is weak, then streams a generated answer token-by-token over SSE
  with `[n]` citations linking to clickable file/line ranges and a code viewer.
- **Honest answers.** If the retrieved context doesn't support an answer, the model says so instead of
  guessing — and off-topic questions are short-circuited before any retrieval happens.
- **Per-session memory**, scoped per repo, so follow-up questions work without leaking context across
  repos sharing a browser session.
- **Repo overview on arrival.** An LLM-generated summary, detected languages, key folders, entry
  points, a Mermaid architecture diagram, and 4–5 suggested starter questions — generated once during
  ingestion and cached with the index.
- **Caching by commit.** Re-ingesting the same repo at the same commit is instant (skips cloning,
  chunking, embedding, and indexing entirely).
- **Provider-agnostic LLM layer.** Gemini (default, free tier) or OpenAI, switched with one env var —
  no code changes.

## Architecture

```mermaid
flowchart TD
    User[Browser] -->|paste URL| FE[React / Vite frontend]
    FE -->|POST /api/repos, SSE progress| API[FastAPI backend]
    API --> Clone[Clone + filter]
    Clone --> Chunk[tree-sitter chunking]
    Chunk --> Embed[Local embeddings]
    Embed --> Index[(Qdrant vector store)]
    Chunk --> BM25[(In-process BM25 index)]
    Embed --> Overview[LLM repo overview + Mermaid diagram]
    Overview --> Cache[(Ingestion cache: repo + commit SHA)]

    FE -->|POST /api/chat/:repoId, SSE tokens| Graph[LangGraph chat workflow]
    Graph --> Classify[classify] --> Rewrite[rewrite query]
    Rewrite --> Retrieve[hybrid retrieve] --> Rerank[cross-encoder rerank]
    Rerank --> Grade[grade relevance]
    Grade -->|weak, 1 retry max| Retrieve
    Grade --> Generate[generate + cite] --> FE
    Index --> Retrieve
    BM25 --> Retrieve
    Generate --> LLM[LLM adapter: Gemini / OpenAI]
```

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.11+, FastAPI, async |
| Orchestration | LangGraph + LangChain |
| LLM | Gemini (default) or OpenAI, via a provider-agnostic adapter |
| Embeddings | Local `sentence-transformers` (no API key required) |
| Reranking | Local cross-encoder (`sentence-transformers`) |
| Vector store | Qdrant (Docker service, or on-disk local mode with zero infra) |
| Keyword search | BM25 (`rank_bm25`), in-process |
| Code parsing | `tree-sitter` (Python/JS/TS/Java/Go) with a plain-text fallback |
| Frontend | React + Vite + TypeScript + Tailwind (dark UI) |
| Diagrams | Mermaid, rendered client-side |
| Packaging | Docker + docker-compose |

## Local setup

### Option A — Docker Compose (full stack, one command)

```bash
cp backend/.env.example backend/.env    # optional: add a Gemini/OpenAI key
cp frontend/.env.example frontend/.env
docker-compose up --build
```

- Frontend: http://localhost:4173
- Backend: http://localhost:8000 (health check at `/health`)
- Qdrant: http://localhost:6333

### Option B — Run locally without Docker

```bash
# Backend (uv manages the venv)
cd backend
cp .env.example .env     # QDRANT_MODE=local works with zero extra services
uv sync
uv run uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
cp .env.example .env
npm install
npm run dev
```

Frontend dev server runs at http://localhost:5173 and talks to the backend at
`VITE_API_BASE_URL` (default `http://localhost:8000`).

No LLM API key is required to explore ingestion, retrieval, and citations — the repo overview falls
back to heuristic-only fields and chat responses fail clearly with a "missing API key" error until
one is set.

## Environment variables

**Backend** (`backend/.env`, see `backend/.env.example`):

| Variable | Default | Notes |
|---|---|---|
| `ENVIRONMENT` | `dev` | `dev` or `prod` |
| `LOG_LEVEL` | `INFO` | structlog level |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | JSON list |
| `LLM_PROVIDER` | `gemini` | `gemini` or `openai` |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | — / `gemini-3.5-flash-lite` | required if `LLM_PROVIDER=gemini` |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | — / `gpt-4o-mini` | required if `LLM_PROVIDER=openai` |
| `LLM_REQUEST_TIMEOUT_SECONDS` | `30` | caps any single LLM call so a provider outage surfaces as an error, not a hang |
| `EMBEDDING_MODEL` | `flax-sentence-embeddings/st-codesearch-distilroberta-base` | local, no key needed |
| `RERANKER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | local, no key needed |
| `QDRANT_MODE` | `local` | `local` (on-disk) or `server` (docker-compose / Qdrant Cloud) |
| `QDRANT_LOCAL_PATH` | `.qdrant_data` | used when `QDRANT_MODE=local` |
| `QDRANT_URL` | `http://localhost:6333` | used when `QDRANT_MODE=server` |
| `QDRANT_API_KEY` | — | required for Qdrant Cloud; leave blank for a self-hosted/docker-compose Qdrant |
| `RATE_LIMIT_INGEST` | `10/hour` | per-IP limit on `POST /api/repos` (slowapi rate-string format) |
| `RATE_LIMIT_CHAT` | `20/minute` | per-IP limit on `POST /api/chat/{repo_id}` |
| `MAX_REPO_SIZE_MB` | `300` | rejects larger repos before cloning fully |
| `MAX_FILE_SIZE_KB` | `500` | per-file skip threshold |
| `MAX_CHUNK_CHARS` | `4000` | oversized chunks are split further |
| `REPO_CACHE_DIR` | `.repo_cache` | shallow clones + ingestion cache index |
| `EMBEDDING_BATCH_SIZE` | `32` | |

**Frontend** (`frontend/.env`, see `frontend/.env.example`):

| Variable | Default |
|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` |

## API summary

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | liveness check |
| `POST` | `/api/repos` | ingest a repo (SSE progress events) |
| `GET` | `/api/repos/{repo_id}` | fetch cached repo detail + overview |
| `POST` | `/api/chat/{repo_id}` | ask a question (SSE token stream + citations) |
| `GET` | `/api/chat/{repo_id}/history` | per-session conversation history |

## Evaluation

`scripts/evaluate.py` runs the same hybrid-search + rerank path used by the chat graph against 15
hand-written question/expected-file pairs for
[`tiangolo/full-stack-fastapi-template`](https://github.com/tiangolo/full-stack-fastapi-template)
(`scripts/eval_dataset.json`), and reports whether the expected file appears in the top results plus
retrieval latency. It measures retrieval quality only (no LLM call), so it runs with zero API keys:

```bash
cd backend
uv run python scripts/evaluate.py
```

Latest run:

```
questions:        15
hit rate @3:       67%
hit rate @6:       80%
latency avg:      792ms
latency p50:      703ms
latency p95:      719ms
```

(First query includes a one-time model warm-up cost; steady-state retrieval latency is ~700ms.)
Hit rate is measured at the reranked top-3 and top-6 (`TOP_K` in `app/graph/nodes/rerank.py`) — the
same cutoff the chat graph passes to the LLM as context.

## Tests

```bash
cd backend
uv run pytest
```

81 tests covering ingestion (cloning, filtering, tree-sitter chunking across all four languages),
retrieval (hybrid search, BM25 tokenization), every LangGraph node and routing edge, session memory,
repo overview generation, ingestion caching, and both API routers — all with the LLM mocked, so the
suite needs no API key and no network access.

## Design decisions

- **LangGraph with a bounded requery loop.** After grading retrieval relevance, a conditional edge
  allows exactly one rewrite-and-retry before generation, to recover from a bad first query without
  unbounded latency/cost.
- **Hybrid retrieval, not vector-only.** Code search benefits heavily from exact identifier matches
  (`get_current_user`, `UserCreate`) that embeddings alone often miss; BM25 + vector results are
  merged via reciprocal rank fusion before reranking.
- **Local embeddings and reranking by default.** The whole pipeline runs with zero paid APIs; only the
  final answer generation step needs an LLM key.
- **Qdrant local mode for zero-Docker dev.** The same `QdrantClient` API works against an on-disk
  local store or the Docker service — switching is one env var, not a code change.
- **tree-sitter chunking at symbol boundaries**, not fixed-size windows, so each chunk is a coherent
  function/class with file/line/symbol metadata attached — this is what makes citations exact rather
  than approximate.
- **SSE over WebSockets** for streaming — one-directional, and `StreamingResponse` needs no extra
  infrastructure. A separate retrieval-only subgraph (ending right before generation) lets the token
  stream start from the LLM call itself rather than replaying the whole graph.
- **Session memory keyed by `session_id:repo_id`**, not `session_id` alone, so switching repos in the
  same browser tab can't leak the previous repo's conversation into the new one.
- **Ingestion cached by repo URL + resolved commit SHA.** Re-ingesting an unchanged repo is a cache
  hit; a new commit is treated as a new ingestion.
- **Overview generation never blocks ingestion.** If no LLM key is configured or the call fails, the
  repo overview falls back to heuristically-derived fields (languages, folders, entry points) with an
  empty summary/diagram, rather than failing ingestion.
- **Per-IP rate limiting, in-memory.** Ingestion and chat are both metered per client IP (`slowapi`,
  default in-memory storage) to protect the LLM free-tier quota and vector-store storage once this is
  publicly reachable. Same single-instance caveat as session memory above — fine at this scale, would
  need a shared store (e.g. Redis) behind a load balancer.

## Future improvements

- Redis-backed (or otherwise persistent) session memory — the current in-process store doesn't
  survive a restart or scale past one backend instance.
- Private repo support via a GitHub token.
- Incremental re-ingestion on new commits instead of a full re-embed.
- Multi-repo chat (ask questions that span more than one ingested repo).
- A real evaluation set for answer *generation* quality (not just retrieval hit rate), e.g. an
  LLM-judge rubric over the 15 Q/A pairs.

## Deployment

Quickest free path: backend on Render (Web Service, root `backend/`, Dockerfile auto-detected) +
frontend on Vercel (root `frontend/`, Vite preset) + Qdrant Cloud free tier or a second Render service
running `qdrant/qdrant`. Set `CORS_ORIGINS` on the backend to the frontend's deployed origin, and
`VITE_API_BASE_URL` on the frontend to the backend's deployed URL before building.

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for the full set of options — free tiers (Render, Railway,
Fly.io, Hugging Face Spaces, Oracle Cloud Always Free) and paid/scalable ones (a plain VPS, AWS, GCP,
Azure) — plus the constraints (RAM, long-lived process, SSE buffering) that decide what does and
doesn't work for each piece of this stack.
