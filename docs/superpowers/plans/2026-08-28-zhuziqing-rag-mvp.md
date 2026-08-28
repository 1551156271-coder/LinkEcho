# Zhu Ziqing RAG MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a locally runnable two-stage Zhu Ziqing RAG writing-polish MVP.

**Architecture:** A Next.js client calls a Python FastAPI service. The service owns DeepSeek calls and PostgreSQL/pgvector retrieval; a Python importer loads approved JSONL corpus data into the database. Docker Compose runs only the database locally.

**Tech Stack:** Next.js, TypeScript, FastAPI, Pydantic, SQLAlchemy, PostgreSQL, pgvector, Docker Compose, pytest, pnpm.

**Spec:** `docs/PROJECT.md`

## Global Constraints

- Use `pnpm.cmd`, not bare `npm`, on this Windows host.
- Keep `DEEPSEEK_API_KEY` server-only; never expose it to the browser.
- Do not persist user input or generated prose.
- Resolve selected corpus passages by server-side IDs, never by client-provided prose.
- Keep author, work and source attribution on every imported passage.

---

### Task 1: Local runtime and project skeleton

**Files:**
- Create: `infra/docker-compose.yml`, `backend/pyproject.toml`, `backend/app/main.py`, `backend/tests/test_health.py`, `frontend/`

**Interfaces:**
- Produces `GET /health` with `{ "status": "ok" }`.

- [ ] Write `backend/tests/test_health.py` asserting `GET /health` returns 200 and `{"status":"ok"}`.
- [ ] Run `python -m pytest backend/tests/test_health.py -q`; expect failure because `app.main` does not exist.
- [ ] Implement the FastAPI app and health route with no database dependency.
- [ ] Run the health test again; expect one passing test.
- [ ] Scaffold `frontend/` as a TypeScript Next.js application with linting enabled and add Docker Compose PostgreSQL + pgvector service.

### Task 2: Corpus schema and repeatable import

**Files:**
- Create: `backend/app/db.py`, `backend/app/models.py`, `backend/app/corpus.py`, `backend/tests/test_corpus.py`, `scripts/import_zhuziqing.py`, `data/zhuziqing/passages.jsonl`, `data/zhuziqing/style-profile.json`

**Interfaces:**
- `import_passages(records: list[CorpusRecord]) -> int` inserts idempotently by external ID.
- `Passage` exposes `id`, `external_id`, `work_title`, `author`, `source_url`, `text`, `embedding`.

- [ ] Write a test importing one valid JSONL record twice and asserting exactly one stored passage.
- [ ] Run it and confirm it fails before `import_passages` exists.
- [ ] Implement Pydantic corpus validation, SQLAlchemy models and idempotent importer.
- [ ] Copy the approved Zhu Ziqing output corpus into `data/zhuziqing/` and execute the importer against local PostgreSQL.
- [ ] Re-run the corpus test and confirm it passes.

### Task 3: Retrieval contract and service

**Files:**
- Create: `backend/app/schemas.py`, `backend/app/retrieval.py`, `backend/app/routes/retrieve.py`, `backend/tests/test_retrieve.py`

**Interfaces:**
- `RetrieveRequest(text: str)` rejects blank text and text longer than the configured limit.
- `POST /api/retrieve` returns `RetrieveResponse(candidates: list[Candidate])`.

- [ ] Write a test that posts valid text and receives source-attributed candidates without the raw user text being written to storage.
- [ ] Run it and confirm it fails before the route exists.
- [ ] Implement deterministic local retrieval over imported passages; leave the embedding adapter as a replaceable interface.
- [ ] Run the retrieval test and confirm it passes.

### Task 4: DeepSeek-backed polishing contract

**Files:**
- Create: `backend/app/llm/deepseek.py`, `backend/app/routes/polish.py`, `backend/tests/test_polish.py`, `.env.example`

**Interfaces:**
- `POST /api/polish` accepts `{ text, passageIds }` and returns `polishedText`, `changeNotes`, `sources`.
- `DeepSeekClient.polish(text, passages, style_profile)` is the only code path that reads `DEEPSEEK_API_KEY`.

- [ ] Write a test using a fake `DeepSeekClient` to prove the route resolves IDs server-side and returns the structured result.
- [ ] Run it and confirm it fails before the route exists.
- [ ] Implement the client adapter, prompt builder and request validation; include the no-copy and preserve-meaning rules in the prompt.
- [ ] Run the polishing test and confirm it passes.

### Task 5: Two-stage writing interface

**Files:**
- Create: `frontend/app/page.tsx`, `frontend/components/Writer.tsx`, `frontend/components/CandidateCard.tsx`, `frontend/components/PolishResult.tsx`, `frontend/lib/api.ts`

**Interfaces:**
- `retrieve(text)` calls `/api/retrieve`; `polish(text, passageIds)` calls `/api/polish`.
- User can select one to three candidates before invoking polish.

- [ ] Write component tests for blank-input disabling and selected-candidate submission payload.
- [ ] Run them and confirm they fail before components exist.
- [ ] Implement the three UI states: writing, selecting sources, viewing result with attribution and copy action.
- [ ] Run frontend tests and lint; confirm both pass.

### Task 6: Local end-to-end validation

**Files:**
- Modify: `README.md`, `docs/PROJECT.md`
- Create: `backend/tests/test_e2e_contract.py`

**Interfaces:**
- Docker database, corpus importer, FastAPI and Next.js start from documented commands.

- [ ] Write an API contract test traversing retrieve then polish with a fake LLM response.
- [ ] Run it and confirm it fails before both routes are wired.
- [ ] Start the database, import the corpus, run backend tests and run frontend lint.
- [ ] Document exact environment variables, startup commands and current limitations.
- [ ] Re-run all checks and record results in `docs/PROJECT.md`.
