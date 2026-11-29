# `bulkit` Python SDK — Orca Execution Plan & File Ownership (`TASKS.md`)

> **Orchestrator:** Gemini 4 Neon (Gatekeeper — owns `ARCHITECTURE.md`, `TASKS.md`, diff reviews, and final verification).  
> **Workers:** **Claude Code** (`claude`) and **Codex** (`codex`) dispatched via Orca (`--environment local --worktree current`).  
> **Strict Rule:** Zero overlapping file ownership across parallel dispatches.

---

## Gate 1 — Repo Bootstrap & Blueprint (Orchestrator) — COMPLETE

- [x] Inspect Node.js reference SDK (`../bulkit`) and canonical `openapi.json` (verified 34 operations, 64 schemas, 83 error codes).
- [x] Initialize `/Users/redaantar/Projects/bulkit/bulkit-reserve/bulkit-python` Git repository on `main`.
- [x] Copy canonical OpenAPI spec to `spec/openapi.json`.
- [x] Add `.gitignore`, `LICENSE`, `ARCHITECTURE.md`, and `TASKS.md`.
- [ ] **GATE 1 APPROVAL:** Pause for user approval before dispatching Gate 2.

---

## Gate 2 — Core Transport & Type System (Parallel Dispatch)

### Dispatch A — Claude Code (`claude`): Package Config, `.venv`, Core HTTP/Retry/Pagination & Webhook Crypto
**Owned Files (Exclusive Write Scope):**
- `pyproject.toml` (hatchling build backend, Python `>=3.10`, runtime deps `httpx`, `pydantic>=2.7.0,<3.0.0`, `typing-extensions`, dev deps `pytest`, `pytest-asyncio`, `pytest-cov`, `respx`, `ruff`, `mypy`, `pyright`; strict `ruff`, `mypy`, `pyright`, `pytest` config)
- `.venv/` (local isolated virtualenv bootstrapped via `uv` or `python3 -m venv .venv` + editable install `pip install -e ".[dev]"`)
- `src/bulkit/py.typed`
- `src/bulkit/_version.py`
- `src/bulkit/_constants.py`
- `src/bulkit/_types.py`
- `src/bulkit/_exceptions.py`
- `src/bulkit/_response.py`
- `src/bulkit/_pagination.py`
- `src/bulkit/_base_client.py`
- `src/bulkit/_resource.py`
- `src/bulkit/webhooks.py`

**Acceptance Criteria:**
- Exact-byte JSON serialization once before retry loop; `NOT_GIVEN` stripped cleanly.
- Auto `Idempotency-Key` (`uuid4()`) on `POST`/`PUT` reused across retries; NEVER on `GET`/`DELETE`.
- Exact retry matrix: `408`/`429`/`502`/`503`/`504` all methods, `409` only for `request_in_progress`, `500` only on `GET`/`DELETE`, never `402` or other `4xx`, never `APIUserAbortError` / `asyncio.CancelledError`.
- Backoff: `min(retry_after, 60.0)` with NO jitter on 429 with numeric `Retry-After >= 0`; else `min(0.5 * (2 ** attempt), 8.0) * random.uniform(0.75, 1.0)`.
- `Authorization: Bearer <api_key>` always overwrites any casing in `default_headers`/`extra_headers`; `_api_key` never appears in `__repr__` or exception messages.
- `SyncCursorPage[T]` / `AsyncCursorPage[T]` stops strictly when `next_cursor is None` (not on empty `data`), supports `has_more: bool | None`, raises `BulkitError` on non-paged response.
- Standalone `verify_webhook`, `sign_webhook_payload`, `SIGNATURE_HEADER` with constant-time `hmac.compare_digest`, multi-`v1`, case-insensitive & sequence header support, replay tolerance, and `WebhookEvent` parsing.

### Dispatch B — Codex (`codex`): Pydantic v2 Models, `TypedDict` Request Types & 83 Error Codes
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/types/__init__.py`
- `src/bulkit/types/_base.py`
- `src/bulkit/types/_errors.py`
- `src/bulkit/types/shared.py`
- `src/bulkit/types/channel.py`
- `src/bulkit/types/platform.py`
- `src/bulkit/types/tag.py`
- `src/bulkit/types/usage.py`
- `src/bulkit/types/stats.py`
- `src/bulkit/types/post.py`
- `src/bulkit/types/comment.py`
- `src/bulkit/types/media.py`
- `src/bulkit/types/webhook.py`

**Acceptance Criteria:**
- 100% coverage of all 64 schemas in `spec/openapi.json` (including all inline nested objects on `ChannelCapabilities`, `PlatformLimits`, `Usage`, `RetractResult`, `ReviseResult`, and recursive `Comment`).
- All 83 `ApiErrorCode` literal strings defined in `src/bulkit/types/_errors.py` as `Union[Literal[...], str]`.
- `BulkitModel` configured with `alias_generator=to_camel`, `populate_by_name=True`, `extra="ignore"`.
- Reserved keyword `from` handled as `from_: str = Field(alias="from")` on `Stats` and `StatsInsights`.
- `OptionChoices` typed as `list[OptionChoice]`.
- Discriminated `WebhookEvent` union covering all 5 event types (`post.published`, `post.failed`, `post.partially_failed`, `channel.needs_reconnect`, `webhook.test`) + `WEBHOOK_EVENT_ADAPTER`.
- Schema-aware request serialization helpers preserving arbitrary dictionary keys (`options`, `media_alt_text`, `media_user_tags`) untouched while mapping known `snake_case` struct fields to `camelCase` and omitting `NOT_GIVEN`.
- Python `>=3.10` compatible syntax throughout; passes `ruff`, `mypy --strict`, `pyright`.

**Gate 2 Review (Orchestrator):** Inspect both diffs, verify integrated imports (`_exceptions.py` <-> `types/_errors.py`, `webhooks.py` <-> `types/webhook.py`), run `ruff` + `mypy --strict` + `pyright` in `.venv`.

---

## Gate 3 — Resources, Media Multipart & Top-Level Clients (Parallel Dispatch)

### Dispatch C — Codex (`codex`): Standard Resources (Sync/Async + `with_raw_response`) & Clients
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/resources/__init__.py`
- `src/bulkit/resources/channels.py`
- `src/bulkit/resources/platforms.py`
- `src/bulkit/resources/tags.py`
- `src/bulkit/resources/usage.py`
- `src/bulkit/resources/stats.py`
- `src/bulkit/resources/posts.py` (includes `Comments` / `AsyncComments` + raw response wrappers)
- `src/bulkit/resources/webhooks.py` (includes sync `unwrap(...)` on both sync & async resources)
- `src/bulkit/client.py` (`Bulkit`, `AsyncBulkit`, `BulkitWithRawResponse`, `AsyncBulkitWithRawResponse`)
- `src/bulkit/__init__.py`

**Acceptance Criteria:**
- Exact 1:1 sync/async signature parity across every resource method and `with_raw_response` wrapper.
- Every path parameter validated (non-empty) and percent-encoded (`safe=""`).
- Empty-schema OpenAPI query params (`cursor`, `channel_id`, `q`, `value`) explicitly typed as `str`.
- `from_` mapped to wire query key `"from"` on `stats.retrieve`, `stats.insights`, and `posts.list`.
- All `NOT_GIVEN` optional params omitted from JSON bodies and query strings.
- Imports `Media`, `AsyncMedia`, `MediaWithRawResponse`, `AsyncMediaWithRawResponse` from `bulkit.resources.media` (contract locked below).

### Dispatch D — Claude Code (`claude`): Media Resource & Streaming Concurrent Multipart Upload
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/resources/media.py` (`Media`, `AsyncMedia`, `MediaUploads`, `AsyncMediaUploads`, `MediaWithRawResponse`, `AsyncMediaWithRawResponse`, `MediaUploadsWithRawResponse`, `AsyncMediaUploadsWithRawResponse`)

**Acceptance Criteria:**
- `list`, `delete`, `upload`, `upload_multipart`, and `uploads.{start, sign_parts, complete, abort}` with 1:1 sync/async parity + `with_raw_response` wrappers for all REST endpoints.
- `upload` accepts `Path | str`, `bytes`, `BinaryIO`, or `(filename, content, mime_type)` tuple via `multipart/form-data` field `"file"`.
- `upload_multipart` streams chunks without loading multi-GB files into RAM (`Path | str`, `bytes`, seekable `BinaryIO`), validates `len(idempotency_key) <= 246`, uses `:start` and `:complete` suffixes while signing parts with fresh auto UUIDs, clamps `concurrency` to `1..100` (default `4`), uploads batches concurrently (`ThreadPoolExecutor` / `asyncio.gather` + `asyncio.Semaphore`) using a **clean unauthenticated `httpx` client** (zero auth/SDK headers), raises `APIConnectionError` on non-2xx part PUT, and auto-aborts on any post-start exception (suppressing abort errors).

**Gate 3 Review (Orchestrator):** Inspect both diffs, verify zero import/typing mismatches between `client.py` and `resources/media.py`, run `ruff`, `mypy --strict`, `pyright`.

---

## Gate 4 — Test Suite, Documentation & CI/Release Workflows (Codex)

### Dispatch E — Codex (`codex`): Exhaustive `pytest` + `respx` Suite, `README.md` & GitHub Actions
**Owned Files (Exclusive Write Scope):**
- `tests/conftest.py`
- `tests/test_client.py`
- `tests/test_retries.py`
- `tests/test_serialization.py`
- `tests/test_pagination.py`
- `tests/test_resources.py`
- `tests/test_media.py`
- `tests/test_webhooks.py`
- `tests/test_parity.py`
- `tests/test_live.py`
- `README.md`
- `.github/workflows/ci.yml`
- `.github/workflows/release.yml`

**Acceptance Criteria:**
- Covers every required scenario: retry matrix (`408`/`429`/`502`/`503`/`504`, `409 request_in_progress` vs other `409`, `500` GET/DELETE vs POST/PUT, no retry on `402`), `Retry-After` cap & no-jitter, exact-byte `Idempotency-Key` reuse, `NOT_GIVEN` omission & arbitrary map key preservation, path encoding & empty-param rejection, query list/bool serialization, sync & async pagination (empty-data-with-cursor, `CommentPage` without `hasMore`, bare-array `BulkitError`), multipart streaming/concurrency/unauthenticated PUT/auto-abort/>246-char key check, webhook verification (valid, multi-`v1`, expired, tampered, case-insensitive/sequence headers, `bytes` vs `str`, all 5 event types), `with_raw_response` metadata, `is_test_mode`, and automated sync/async signature parity reflection test.
- Optional live smoke tests skipped unless `BULKIT_TEST_API_KEY` is set.
- `README.md` includes install, sync/async quickstart, media & multipart video upload, pagination, `with_raw_response`, error handling, and FastAPI + Django webhook verification examples.
- `.github/workflows/ci.yml` runs Python 3.10–3.13 matrix (`ruff`, `mypy --strict`, `pyright`, `pytest`).
- `.github/workflows/release.yml` builds sdist/wheel and publishes via PyPI OIDC Trusted Publishing (`id-token: write`).

---

## Gate 5 — Final Adversarial Verification (Orchestrator)

Run locally inside `.venv`:
1. `.venv/bin/ruff check .` and `.venv/bin/ruff format --check .`
2. `.venv/bin/mypy --strict src tests`
3. `.venv/bin/pyright`
4. `.venv/bin/pytest --cov=bulkit`
5. Adversarial security & DX audit:
   - Confirm `api_key` never leaks in `repr()`, logs, persistent `httpx` headers, or exceptions.
   - Confirm 0 sync/async signature drift across `Bulkit`, `AsyncBulkit`, and `with_raw_response`.
   - Confirm 0 leaked `httpx` connections / unclosed file handles.
   - Confirm 100% endpoint (34 + 2 helpers) and schema (64 schemas, 83 error codes) parity against `../bulkit` and `spec/openapi.json`.
   - Dispatch targeted fixes to Claude Code or Codex if any check or audit item fails.
