# `bulkit` Python SDK — Orca Execution Plan & File Ownership (`TASKS.md`)

> **Orchestrator:** Gemini 4 Neon (Gatekeeper — owns `ARCHITECTURE.md`, `TASKS.md`, bootstrap skeleton, diff reviews, commits, and final verification).  
> **Workers:** **Claude Code** (`claude`) and **Codex** (`codex`) dispatched via Orca (`--environment local --worktree path:/Users/redaantar/Projects/bulkit/bulkit-reserve/bulkit-python`).  
> **Strict Rules:**
> 1. Zero overlapping file ownership across parallel dispatches.
> 2. **Tooling & Git Hygiene:** Workers MUST ONLY run `ruff`, `mypy`, `pyright`, or `pytest` against their explicitly owned file paths — NEVER run `ruff format .`, `ruff check --fix .`, `git add -A`, or `git commit`. The Orchestrator runs full-repo checks and commits at each Gate boundary.

---

## Gate 1 — Repo Bootstrap, Blueprint & Adversarial Review — COMPLETE

- [x] Inspect Node.js reference SDK (`../bulkit`) and canonical `openapi.json` (34 operations, 64 schemas, 83 error codes).
- [x] Initialize `/Users/redaantar/Projects/bulkit/bulkit-reserve/bulkit-python` Git repository on `main` and register in Orca.
- [x] Copy canonical OpenAPI spec to `spec/openapi.json` + add `.gitignore`, `LICENSE`, `ARCHITECTURE.md`, `TASKS.md`.
- [x] Claude Code adversarial review of `ARCHITECTURE.md` and `TASKS.md` (caught B1–B8 & N1–N12).
- [x] Applied all B1–B8 and N1–N11 fixes into `ARCHITECTURE.md` and `TASKS.md`.

---

## Gate 2A0 — Shared Package & `.venv` Bootstrap (Orchestrator, Serial Pre-Gate)

Before launching parallel Gate 2 workers so BOTH Claude Code and Codex share a working `.venv` and locked `_types.py` contract:
- Create `pyproject.toml` (hatchling, Python `>=3.10`, runtime + dev deps, strict `ruff`/`mypy`/`pyright`/`pytest` settings).
- Create `src/bulkit/py.typed`, `src/bulkit/_version.py`, `src/bulkit/_types.py`, and minimal package stubs (`src/bulkit/__init__.py`, `src/bulkit/types/__init__.py`, `src/bulkit/resources/__init__.py`).
- Bootstrap isolated `.venv` (`python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`) and verify `ruff`, `mypy`, `pyright`, `pytest` work inside `.venv`.
- Commit skeleton to `main`.

---

## Gate 2 — Core Transport & Type System (Parallel Dispatch: A ∥ B)

### Dispatch A — Claude Code (`claude`): Core HTTP, Retry/Idempotency, Pagination, Exceptions & Webhook Crypto
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/_constants.py`
- `src/bulkit/_exceptions.py`
- `src/bulkit/_response.py`
- `src/bulkit/_pagination.py`
- `src/bulkit/_base_client.py`
- `src/bulkit/_resource.py`
- `src/bulkit/webhooks.py`

**Acceptance Criteria:**
- Exact adherence to `ARCHITECTURE.md` §4.1–§4.8 and §6.4.
- Exact-byte JSON serialization once before retry loop (`allow_nan=False`, no `sort_keys`, `NOT_GIVEN` stripped).
- Auto `Idempotency-Key` (`uuid4()`) on `POST`/`PUT` reused across retries (honoring explicit `idempotency_key` or `extra_headers["Idempotency-Key"]`, length `<= 255`); NEVER sent on `GET`/`DELETE`.
- Exact retry matrix (`408`/`429`/`502`/`503`/`504`, `409 request_in_progress` only, `500` on `GET`/`DELETE` only, no retry on `402`/other `4xx`, no retry on `APIUserAbortError`/`asyncio.CancelledError`/`UnsupportedProtocol`/`InvalidURL`).
- Backoff: `min(retry_after, 60.0)` with NO jitter on 429 with numeric `Retry-After >= 0`; else `min(0.5 * (2 ** attempt), 8.0) * random.uniform(0.75, 1.0)`.
- `Authorization: Bearer <api_key>` always overwrites any casing in `default_headers`/`extra_headers`; `_api_key` never leaks in `__repr__`, logs, or exceptions.
- `_send_external_put` sends clean unauthenticated `httpx.Request("PUT", ...)` via `self._client.send(..., auth=None)`.
- `SyncCursorPage[T]`, `AsyncCursorPage[T]`, and `AsyncPaginator[T]` (both `await` and `async for`), stopping strictly when `next_cursor is None`.
- `webhooks.py` uses strict `^\d+$` timestamp check, byte-level `hmac.compare_digest`, multi-`v1`, case-insensitive & sequence header lookup, and `WEBHOOK_EVENT_ADAPTER`.
- Note: cross-package type-checking against `bulkit.types._errors` and `bulkit.types.webhook` is validated by Orchestrator at Gate 2 merge review once both A and B complete.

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
- 100% coverage of all 64 schemas in `spec/openapi.json` (including all inline nested objects on `ChannelCapabilities`, `PlatformLimits`, `Usage`, `RetractResult`, `ReviseResult`, shared `MediaLimits`, shared `ChannelOperationOutcome`, recursive `Comment` with `model_rebuild()`).
- All 83 `ApiErrorCode` literals in `src/bulkit/types/_errors.py` as `Union[Literal[...], str]`.
- Every **response-side** enum is open (`Union[Literal[...], str]`); request-side enums stay closed `Literal[...]` (with `CreateWebhookRequest.events` excluding `webhook.test`).
- `BulkitModel` with `alias_generator=to_camel`, `populate_by_name=True`, `extra="ignore"`.
- `Stats.from_` & `StatsInsights.from_` aliased to `"from"`; `OptionChoices = list[OptionChoice]`; optional+nullable response fields default to `None`.
- 4-variant discriminated `WebhookEvent` union (`WebhookPostEvent`, `WebhookChannelNeedsReconnectEvent`, `WebhookTestEvent`, `UnknownWebhookEvent`) with callable `Discriminator` + `WEBHOOK_EVENT_ADAPTER`.
- Request `TypedDict`s (`MediaUserTagParam`, `CreatePostBlockParam`, `CreatePostChannelParam`, `RevisePostBlockParam`, `RevisePostChannelParam`) and `serialize_create_post_body` / `serialize_revise_post_body` preserving `options`, `media_alt_text`, and `media_user_tags` keys verbatim while omitting `NOT_GIVEN`.
- Imports ONLY from `bulkit._types`, `pydantic`, `typing`, `typing_extensions`.
- Passes `.venv/bin/ruff check`, `.venv/bin/mypy --strict`, `.venv/bin/pyright` on `src/bulkit/types/`.

**Gate 2 Review (Orchestrator):** Inspect A & B diffs, run full `.venv/bin/ruff check src`, `.venv/bin/mypy --strict src`, `.venv/bin/pyright src`, fix any mismatch, commit Gate 2.

---

## Gate 3 — Resources, Media Multipart & Top-Level Clients (Parallel Dispatch: C ∥ D)

### Dispatch C — Codex (`codex`): Standard Resources (Sync/Async + `with_raw_response`) & Top-Level Clients
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/resources/__init__.py`
- `src/bulkit/resources/channels.py`
- `src/bulkit/resources/platforms.py`
- `src/bulkit/resources/tags.py`
- `src/bulkit/resources/usage.py`
- `src/bulkit/resources/stats.py`
- `src/bulkit/resources/posts.py`
- `src/bulkit/resources/webhooks.py`
- `src/bulkit/client.py`
- `src/bulkit/__init__.py`

**Acceptance Criteria:**
- Exact 1:1 sync/async parity across all resource methods and `with_raw_response` wrappers (including `max_retries` on every method and `idempotency_key` on writes).
- Every path param encoded via `encode_path_param`; empty-schema query params (`cursor`, `channel_id`, `q`, `value`) explicitly typed as `str`; `from_` mapped to wire query key `"from"`.
- `posts.list`, `posts.comments.list`, `webhooks.deliveries` return `SyncCursorPage[T]` (sync) and `AsyncPaginator[T]` (async); `with_raw_response` returns `APIResponse[SyncCursorPage[T]]` / `Coroutine[..., APIResponse[AsyncCursorPage[T]]]`.
- `webhooks.unwrap(...)` is synchronous on both `Webhooks` and `AsyncWebhooks` (no `with_raw_response` variant).
- `client.py` wires `Media`, `AsyncMedia`, `MediaWithRawResponse`, `AsyncMediaWithRawResponse` from `bulkit.resources.media`.

### Dispatch D — Claude Code (`claude`): Media Resource & Streaming Concurrent Multipart Upload
**Owned Files (Exclusive Write Scope):**
- `src/bulkit/resources/media.py`

**Acceptance Criteria:**
- Exports `Media`, `AsyncMedia`, `MediaUploads`, `AsyncMediaUploads`, `MediaWithRawResponse`, `AsyncMediaWithRawResponse`, `MediaUploadsWithRawResponse`, `AsyncMediaUploadsWithRawResponse`.
- `media.upload`: retry-safe materialization before `_request(..., files=...)`, closes SDK-opened handles, infers `file_name` and `mime_type`.
- `media.upload_multipart`: streaming chunks without full-file RAM buffering (`Path | str`, `bytes`, seekable `BinaryIO`), `asyncio.to_thread` for async disk I/O, `size >= 1` validation, `len(idempotency_key) <= 246` validation, `:start`/`:complete` suffixes, fresh auto UUID on `sign_parts`, `concurrency` clamped `1..100` (default `4`), clean unauthenticated presigned PUT via `_send_external_put`, clean cancellation of sibling threads/tasks before `abort`, `except BaseException:` auto-abort with `asyncio.shield` in async (suppressing abort errors).

**Gate 3 Review (Orchestrator):** Inspect C & D diffs, run `.venv/bin/ruff check src`, `.venv/bin/mypy --strict src`, `.venv/bin/pyright src`, commit Gate 3.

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
- Exhaustive coverage of all retry rules, backoff/Retry-After, exact-byte idempotency reuse, `NOT_GIVEN` omission, map-key preservation, path/query encoding, sync & async pagination (including `async for` without `await`, `await` for page 1, empty-data-with-cursor, `CommentPage` without `hasMore`, bare-array `BulkitError`), multipart streaming/concurrency/injected-transport unauthenticated PUT/auto-abort/sibling-cancellation/>246-char key check, webhook verification (valid, multi-`v1`, non-ASCII `v1`, malformed `t` like `"+5"`, expired, tampered, case-insensitive/sequence headers, `bytes` vs `str`, all 5 event types + `UnknownWebhookEvent`), `with_raw_response` metadata, `is_test_mode`, secret redaction, and reflection parity test (`test_parity.py`).
- Live smoke tests skipped unless `BULKIT_TEST_API_KEY` is set.
- `README.md` covers install, sync/async quickstart, media & multipart video upload, pagination, `with_raw_response`, error handling, and FastAPI + Django (`request.headers`) webhook verification examples.
- CI (`Python 3.10–3.13`) and PyPI OIDC Trusted Publishing release workflows.

---

## Gate 5 — Final Adversarial Verification (Orchestrator)

Run locally inside `.venv`:
1. `.venv/bin/ruff check .` and `.venv/bin/ruff format --check .`
2. `.venv/bin/mypy --strict src tests`
3. `.venv/bin/pyright`
4. `.venv/bin/pytest --cov=bulkit`
5. Adversarial security & DX audit (no `api_key` leaks, zero sync/async drift, zero unclosed clients/files, 100% endpoint & schema parity against `../bulkit` and `spec/openapi.json`). Dispatch targeted fixes until every check passes cleanly with zero warnings.
