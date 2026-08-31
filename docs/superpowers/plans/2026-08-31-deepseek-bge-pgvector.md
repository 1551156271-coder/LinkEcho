# DeepSeek BGE pgvector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the configurable DeepSeek → BGE-small → pgvector pipeline and repair the test/runtime bugs found in the initial MVP.

**Architecture:** Keep DeepSeek and embeddings behind separate adapters. Store 512-dimensional BGE-small vectors in PostgreSQL/pgvector, use a deterministic SQLite fallback only in tests, and resolve polish sources from server-side IDs.

**Tech Stack:** FastAPI, Pydantic, SQLAlchemy, PostgreSQL, pgvector, sentence-transformers, pytest, Next.js, pnpm.

**Spec:** `docs/superpowers/specs/2026-08-31-deepseek-bge-pgvector-design.md`

## Global Constraints

- Use `pnpm.cmd`, not bare `npm`, on this Windows host.
- Keep `DEEPSEEK_API_KEY` server-only; never expose it to the browser.
- Do not persist user input or generated prose.
- Resolve selected corpus passages by server-side IDs, never by client-provided prose.
- Default embedding model is `BAAI/bge-small-zh-v1.5` with dimension 512.
- Docker daemon is required only for real PostgreSQL/pgvector integration validation.

### Task 1: Repair test/runtime boundaries

**Files:**
- Modify: `backend/pyproject.toml`
- Create: `backend/tests/conftest.py`
- Modify: `backend/tests/test_config.py`

**Interfaces:**
- `pytest` imports `backend/app` and repository-root `scripts` consistently from either documented working directory.
- FastAPI and Starlette dependency ranges are compatible.

- [ ] **Step 1: Write the failing regression test**

Add a test asserting the project package wins over an unrelated `app` package and that the script package is importable:

```python
def test_project_import_paths_are_stable():
    import app
    import scripts.build_zhuziqing_corpus as builder

    assert str(Path(app.__file__).resolve()).startswith(str(BACKEND_ROOT))
    assert str(Path(builder.__file__).resolve()).startswith(str(PROJECT_ROOT))
```

- [ ] **Step 2: Run the regression test and observe the failure**

Run `C:\python\python.exe -m pytest backend/tests/test_config.py::test_project_import_paths_are_stable -q` from the repository root. It must fail before the path configuration is added.

- [ ] **Step 3: Implement the minimal path and dependency fix**

Add a root-aware `backend/tests/conftest.py` that inserts `backend` before the repository root in `sys.path`, add `pythonpath = [".", ".."]` under pytest configuration, and constrain FastAPI/Starlette through the project dependencies so `APIRouter` construction is compatible.

- [ ] **Step 4: Run the focused and full backend tests**

Run `C:\python\python.exe -m pytest backend/tests/test_config.py -q` and then `C:\python\python.exe -m pytest backend/tests -q`. The import regression and existing tests must pass; if the globally installed incompatible packages remain, report that environment limitation separately from project correctness.

### Task 2: Add the embedding adapter and pgvector model

**Files:**
- Modify: `backend/pyproject.toml`
- Create: `backend/app/embeddings.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/db.py`
- Create: `backend/tests/test_embeddings.py`

**Interfaces:**
- `EmbeddingClient.encode(texts: list[str]) -> list[list[float]]` returns one normalized vector per input.
- `BGEEmbeddingClient` lazily loads `BAAI/bge-small-zh-v1.5` and is configurable through environment variables.
- `Passage.embedding` is a 512-dimensional pgvector column on PostgreSQL and a JSON-compatible column on SQLite tests.

- [ ] **Step 1: Write the failing adapter tests**

Use a fake sentence-transformer model to assert lazy loading, one output per text, normalization, and empty input behavior:

```python
def test_bge_client_encodes_and_normalizes_with_lazy_model():
    client = BGEEmbeddingClient(model_name="fake", model_factory=lambda _: FakeModel())
    assert client._model is None
    vectors = client.encode(["甲", "乙"])
    assert client._model is not None
    assert vectors == [[0.6, 0.8], [0.8, 0.6]]
    assert client.encode([]) == []
```

- [ ] **Step 2: Run the test and confirm it fails**

Run `C:\python\python.exe -m pytest backend/tests/test_embeddings.py -q`; expect the adapter import or behavior to be missing.

- [ ] **Step 3: Implement the adapter and portable vector type**

Add the adapter with `normalize_embeddings=True` behavior enforced in Python, use `sentence_transformers.SentenceTransformer` only inside the lazy loader, and define a SQLAlchemy type that selects pgvector `Vector(512)` for PostgreSQL and JSON for SQLite.

- [ ] **Step 4: Run the adapter/model tests**

Run `C:\python\python.exe -m pytest backend/tests/test_embeddings.py backend/tests/test_corpus.py -q`; expect all focused tests to pass.

### Task 3: Embed corpus imports and switch retrieval to vectors

**Files:**
- Modify: `backend/app/corpus.py`
- Modify: `backend/app/retrieval.py`
- Modify: `backend/app/routes/retrieve.py`
- Modify: `backend/app/main.py`
- Modify: `scripts/import_zhuziqing.py`
- Modify: `backend/tests/test_corpus.py`
- Modify: `backend/tests/test_retrieve.py`

**Interfaces:**
- `import_passages(session, records, embedder=None) -> int` embeds only newly inserted records when an embedder is provided.
- `retrieve_candidates(session, text, embedder=None, limit=5)` uses pgvector cosine distance when an embedder and PostgreSQL are available, and deterministic lexical fallback for SQLite tests without one.

- [ ] **Step 1: Write failing import/retrieval tests**

Add a fake embedder test asserting new records receive vectors and a retrieval test with vectors where semantic ranking beats insertion order. Keep the existing privacy assertion.

- [ ] **Step 2: Run the tests and confirm the new behavior fails**

Run `C:\python\python.exe -m pytest backend/tests/test_corpus.py backend/tests/test_retrieve.py -q`; the new assertions must fail against JSON-null embeddings and character-only ranking.

- [ ] **Step 3: Implement minimal embedding-aware import and retrieval**

Generate embeddings for only records not already found by `external_id`; on PostgreSQL order by `Passage.embedding.cosine_distance(query_vector)`, filter null embeddings, and preserve the existing deterministic fallback for SQLite/no embedder. Inject a lazy BGE client into the production app and CLI importer.

- [ ] **Step 4: Verify focused tests and importer dry-run path**

Run `C:\python\python.exe -m pytest backend/tests/test_corpus.py backend/tests/test_retrieve.py -q`; then run the importer with a temporary SQLite test harness or fake embedder to verify it does not embed duplicate records.

### Task 4: Harden DeepSeek contract and API validation

**Files:**
- Modify: `backend/app/llm/deepseek.py`
- Modify: `backend/app/routes/polish.py`
- Modify: `backend/tests/test_polish.py`
- Create: `backend/tests/test_deepseek.py`
- Modify: `.env.example`

**Interfaces:**
- DeepSeek adapter raises typed service errors for missing configuration, transport/status failures, malformed JSON, and missing `polishedText`/`changeNotes`.
- `/api/polish` rejects duplicate IDs and maps upstream failures to stable HTTP errors.

- [ ] **Step 1: Write failing tests**

Add tests for duplicate IDs returning 422, invalid DeepSeek JSON returning 502, and HTTP failure not leaking a traceback.

- [ ] **Step 2: Run the tests and verify red**

Run `C:\python\python.exe -m pytest backend/tests/test_polish.py backend/tests/test_deepseek.py -q`; the current route either accepts duplicate IDs or raises unhandled exceptions.

- [ ] **Step 3: Implement typed errors and response validation**

Validate the decoded response with a Pydantic model, catch `httpx.HTTPError`, JSON decode errors, and schema errors in the route, and add `EMBEDDING_MODEL`, `EMBEDDING_DEVICE`, and `EMBEDDING_BATCH_SIZE` to `.env.example`.

- [ ] **Step 4: Run all backend tests**

Run `C:\python\python.exe -m pytest backend/tests -q`; all backend tests must pass without requiring a real DeepSeek key.

### Task 5: Real pgvector integration and documentation

**Files:**
- Modify: `infra/docker-compose.yml`
- Modify: `docs/PROJECT.md`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/components/Writer.tsx`

**Interfaces:**
- Docker Compose starts a pgvector-enabled PostgreSQL with a healthcheck.
- Documented commands distinguish unit tests from real integration validation.
- Frontend surfaces backend 422/502/503 messages safely and keeps API keys server-only.

- [ ] **Step 1: Add an integration smoke test or script**

Create a small backend test/script that checks the vector extension, table column dimension, one imported vector, and a vector-ranked retrieval when `DATABASE_URL` points at PostgreSQL; skip with an explicit message when Docker is unavailable.

- [ ] **Step 2: Start Docker and run the smoke test**

Run `docker compose -f infra/docker-compose.yml up -d`, wait for `pg_isready`, run the importer, and execute the smoke test. If the daemon is unavailable, retain the unit-test evidence and record the exact skipped command.

- [ ] **Step 3: Improve user-facing error handling**

Make the frontend parse the JSON `detail` field for known backend errors while preserving the current generic fallback; ensure selected IDs and source attribution remain unchanged.

- [ ] **Step 4: Run final verification**

Run `C:\python\python.exe -m pytest backend/tests -q` and `pnpm.cmd --dir frontend lint`; if Docker is running, repeat the integration smoke test and update `docs/PROJECT.md` with actual results.
