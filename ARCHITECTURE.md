# `bulkit` Python SDK — Architecture Blueprint

> Official Python SDK (`bulkit` v0.1.0) for [bulkit.io](https://bulkit.io).  
> Target runtime: **Python `>=3.10`** (`py.typed` PEP 561, strict `mypy` & `pyright`).  
> Parity reference: Canonical OpenAPI 3.0.0 spec (`spec/openapi.json` — 34 REST operations, 64 component schemas, 83 `ApiErrorCode` literals) and `@bulkit/sdk` (`../bulkit`).

---

## 1. Design Principles & Benchmarks

| Pattern | Inspired By | How `bulkit-python` Applies It |
| --- | --- | --- |
| Dual Sync/Async Clients | `openai-python` / `anthropic-sdk-python` | `Bulkit` (sync `httpx.Client`) & `AsyncBulkit` (async `httpx.AsyncClient`), 1:1 method/parameter/return-type parity, context managers (`with` / `async with`), explicit `.close()` / `.aclose()`. |
| Sentinel Omission | Stainless (`NOT_GIVEN` / `Omit`) | `NOT_GIVEN` (alias `OMIT`) sentinel strips unset optional fields from JSON request payloads before serialization — mandatory for Bulkit's NestJS `ValidationPipe` (`forbidNonWhitelisted`). |
| Raw Response Wrapper | Stainless (`with_raw_response`) | `client.with_raw_response.<resource>.<method>(...)` returns `APIResponse[T]` exposing `.parse()`, `.data`, `.http_response`, `.status_code`, `.headers`, `.request_id`, and `.rate_limit`. |
| Low-Level Escape Hatches | Stainless | `client.get`, `client.post`, `client.put`, `client.delete`, `client.request` for forward-compatible access to new routes. |
| Safe Idempotency & Retries | `stripe-python` | Auto `Idempotency-Key` (`uuid4()`) on `POST`/`PUT`, reused across retries, with JSON serialized **once** to `bytes` before the retry loop for exact-byte hash stability. |
| Constant-Time Webhooks | `stripe-python` | Standalone `verify_webhook` & `sign_webhook_payload` using `hmac.compare_digest`, multi-`v1` support, and configurable replay tolerance. |
| Lean Dependencies | `resend-python` | Only 3 runtime deps: `httpx>=0.27.0`, `pydantic>=2.7.0,<3.0.0`, `typing-extensions>=4.10.0`. |

> **Python 3.10 Compatibility Rule:** Never use Python 3.12+ syntax (`type X[T] = ...`, `class Foo[T]: ...`, `@override` from `typing` without `typing_extensions`). Use `from __future__ import annotations`, `TypeVar`, `Generic`, `TypeAlias`, and `typing_extensions` where needed.

---

## 2. Repository & Package Layout

```text
bulkit-python/
├── .github/workflows/
│   ├── ci.yml                      # Python 3.10–3.13 matrix: ruff, mypy --strict, pyright, pytest
│   └── release.yml                 # PyPI OIDC Trusted Publishing on tag v*
├── spec/
│   └── openapi.json                # Canonical Bulkit OpenAPI 3.0.0 specification
├── src/bulkit/
│   ├── __init__.py                 # Curated top-level public API exports
│   ├── py.typed                    # PEP 561 typed package marker
│   ├── _version.py                 # __version__ = "0.1.0"
│   ├── _constants.py               # Default URL, API prefix, timeout, retries, backoff constants
│   ├── _types.py                   # NotGiven, NOT_GIVEN, Omit, OMIT, NotGivenOr, FileTypes, Headers, Query
│   ├── _exceptions.py              # BulkitError hierarchy, status mapping, error envelope parser
│   ├── _response.py                # RateLimitInfo, APIResponse[T]
│   ├── _pagination.py              # SyncCursorPage[T], AsyncCursorPage[T]
│   ├── _base_client.py             # SyncAPIClient, AsyncAPIClient, retry engine, byte-stable JSON, path/query encoding
│   ├── _resource.py                # SyncAPIResource, AsyncAPIResource
│   ├── webhooks.py                 # SIGNATURE_HEADER, verify_webhook, sign_webhook_payload
│   ├── client.py                   # Bulkit, AsyncBulkit, BulkitWithRawResponse, AsyncBulkitWithRawResponse
│   ├── types/
│   │   ├── __init__.py             # Public re-exports of all models, TypedDicts, and literal aliases
│   │   ├── _base.py                # BulkitModel (Pydantic v2 BaseModel) + request serialization helpers
│   │   ├── _errors.py              # ApiErrorCode (83 literals | str), FieldError, ErrorDetail
│   │   ├── shared.py               # PlatformId, PostStatus, PostListStatus, Channel*Status, MediaUserTag, MediaUserTagParam
│   │   ├── channel.py              # Channel, ChannelCapabilities (+ inline sub-models), OptionChoice, OptionChoices
│   │   ├── platform.py             # Platform, PlatformLimits (+ inline sub-models), PostType
│   │   ├── tag.py                  # Tag
│   │   ├── usage.py                # Usage, UsageMetric, UsagePosts, UsageStorage
│   │   ├── stats.py                # Stats, StatsInsights, StatsTotals, StatsDay, StatsChannel, StatsTag, Insight*
│   │   ├── post.py                 # Post, PostChannel, PostBlock, Attachment, PostMetrics*, RetractResult*, ReviseResult*, CreatePost*Param, RevisePost*Param
│   │   ├── comment.py              # Comment (recursive), CommentReply
│   │   ├── media.py                # MediaItem, MediaUpload, MediaUploadPart
│   │   └── webhook.py              # WebhookEndpoint, IssuedWebhookEndpoint, WebhookDelivery, WebhookTestResult, WebhookEventType, WebhookPostData, WebhookChannelData, WebhookEvent discriminated union
│   └── resources/
│       ├── __init__.py
│       ├── channels.py             # Channels, AsyncChannels + WithRawResponse
│       ├── platforms.py            # Platforms, AsyncPlatforms + WithRawResponse
│       ├── tags.py                 # Tags, AsyncTags + WithRawResponse
│       ├── usage.py                # UsageResource, AsyncUsageResource + WithRawResponse
│       ├── stats.py                # StatsResource, AsyncStatsResource + WithRawResponse
│       ├── posts.py                # Posts, AsyncPosts, Comments, AsyncComments + WithRawResponse
│       ├── media.py                # Media, AsyncMedia, MediaUploads, AsyncMediaUploads + WithRawResponse
│       └── webhooks.py             # Webhooks, AsyncWebhooks + WithRawResponse
├── tests/
│   ├── conftest.py
│   ├── test_client.py
│   ├── test_retries.py
│   ├── test_serialization.py
│   ├── test_pagination.py
│   ├── test_resources.py
│   ├── test_media.py
│   ├── test_webhooks.py
│   ├── test_parity.py              # Automated reflection check for 1:1 sync/async signature parity
│   └── test_live.py                # Optional live smoke tests gated on BULKIT_TEST_API_KEY
├── ARCHITECTURE.md
├── TASKS.md
├── LICENSE
├── README.md
└── pyproject.toml
```

---

## 3. Core Architecture Diagrams

### 3.1 Client, Resource & Raw-Response Topology

```mermaid
classDiagram
    class SyncAPIClient {
        -_api_key: str
        +base_url: str
        +timeout: float | httpx.Timeout
        +max_retries: int
        +is_test_mode: bool
        -_client: httpx.Client
        -_owns_client: bool
        +get()
        +post()
        +put()
        +delete()
        +request()
        +close()
    }

    class Bulkit {
        +channels: Channels
        +platforms: Platforms
        +posts: Posts
        +media: Media
        +tags: Tags
        +stats: StatsResource
        +usage: UsageResource
        +webhooks: Webhooks
        +with_raw_response: BulkitWithRawResponse
    }

    class AsyncAPIClient {
        -_api_key: str
        +base_url: str
        +timeout: float | httpx.Timeout
        +max_retries: int
        +is_test_mode: bool
        -_client: httpx.AsyncClient
        -_owns_client: bool
        +get()
        +post()
        +put()
        +delete()
        +request()
        +aclose()
    }

    class AsyncBulkit {
        +channels: AsyncChannels
        +platforms: AsyncPlatforms
        +posts: AsyncPosts
        +media: AsyncMedia
        +tags: AsyncTags
        +stats: AsyncStatsResource
        +usage: AsyncUsageResource
        +webhooks: AsyncWebhooks
        +with_raw_response: AsyncBulkitWithRawResponse
    }

    class APIResponse~T~ {
        +http_response: httpx.Response
        +status_code: int
        +headers: httpx.Headers
        +request_id: str | None
        +rate_limit: RateLimitInfo
        +data: T
        +parse() T
    }

    SyncAPIClient <|-- Bulkit
    AsyncAPIClient <|-- AsyncBulkit
    Bulkit --> APIResponse : via with_raw_response
    AsyncBulkit --> APIResponse : via with_raw_response
```

### 3.2 Exception Hierarchy

```mermaid
classDiagram
    Exception <|-- BulkitError
    BulkitError <|-- APIError
    BulkitError <|-- APIConnectionError
    BulkitError <|-- APIUserAbortError
    BulkitError <|-- WebhookVerificationError
    APIConnectionError <|-- APIConnectionTimeoutError

    APIError <|-- BadRequestError : 400
    APIError <|-- AuthenticationError : 401
    APIError <|-- QuotaExceededError : 402
    APIError <|-- PermissionDeniedError : 403
    APIError <|-- NotFoundError : 404
    APIError <|-- ConflictError : 409
    APIError <|-- PayloadTooLargeError : 413
    APIError <|-- UnsupportedMediaTypeError : 415
    APIError <|-- UnprocessableEntityError : 422
    APIError <|-- RateLimitError : 429
    APIError <|-- InternalServerError : >= 500
```

---

## 4. Detailed Subsystem Contracts

### 4.1 Client Configuration, Auth, Headers & Secret Safety (`_base_client.py`, `client.py`)

- **Constructor signature** (identical on `Bulkit` and `AsyncBulkit`, differing only in `http_client` type):
  ```python
  def __init__(
      self,
      *,
      api_key: str | None = None,
      base_url: str | None = None,
      timeout: float | httpx.Timeout = DEFAULT_TIMEOUT,  # 60.0
      max_retries: int = DEFAULT_MAX_RETRIES,             # 2
      default_headers: Mapping[str, str] | None = None,
      http_client: httpx.Client | None = None,            # httpx.AsyncClient for AsyncBulkit
  ) -> None: ...
  ```
- **Environment resolution:**
  - `api_key`: `api_key` if passed else `os.environ.get("BULKIT_API_KEY")`. Strip leading/trailing whitespace. If empty or `None`, raise `BulkitError("Missing API key. Pass `api_key` or set the BULKIT_API_KEY environment variable.")`.
  - `base_url`: `base_url` if passed else `os.environ.get("BULKIT_BASE_URL")` (trimmed if non-empty) else `"https://api.bulkit.io"`. Strip trailing `/`. Every API request targets `f"{self.base_url}/public/v1{path}"`.
- **Properties:**
  - `is_test_mode -> bool`: `self._api_key.startswith("bk_test_")`
  - `base_url -> str`, `timeout -> float | httpx.Timeout`, `max_retries -> int`
- **Client lifecycle:**
  - If caller passes `http_client`, store `_owns_client = False` and **do NOT close** it in `close()`/`aclose()` or `__exit__`/`__aexit__`.
  - If SDK constructs `httpx.Client` / `httpx.AsyncClient`, store `_owns_client = True` and close it cleanly in `close()`/`aclose()` and `__exit__`/`__aexit__`.
- **Secret redaction:**
  - Never include `_api_key` in `__repr__`, `__str__`, logs, exception messages, or persistent `httpx.Client.headers`.
  - Build per-request `httpx.Headers` in priority order (lowest -> highest):
    1. `Accept: application/json`, `User-Agent: bulkit-python/{__version__}`
    2. `default_headers`
    3. `extra_headers`
    4. `Content-Type: application/json` (ONLY when JSON body bytes are present; NEVER for `multipart/form-data`)
    5. `Idempotency-Key: <key>` (ONLY on `POST` and `PUT`; NEVER on `GET` or `DELETE`)
    6. `Authorization: Bearer {self._api_key}` (**ALWAYS set last** on case-insensitive `httpx.Headers` so it overwrites any `authorization` header regardless of casing).

### 4.2 Exact-Byte Idempotency & Retry Engine (`_base_client.py`)

1. **Idempotency key generation:**
   - On `POST` and `PUT`: if caller passed an explicit `idempotency_key` (not `NOT_GIVEN` and not `None`), use it; otherwise generate `str(uuid.uuid4())`.
   - Reuse the **exact same** `Idempotency-Key` across every retry attempt of that logical call.
   - On `GET` and `DELETE`: **NEVER** send `Idempotency-Key` (even if passed to low-level `request()`).
2. **Exact byte-for-byte serialization stability:**
   - Before entering the retry loop, strip all `NOT_GIVEN` entries from the JSON payload and serialize **once** to `bytes`:
     ```python
     body_bytes: bytes | None = (
         json.dumps(cleaned_body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
         if cleaned_body is not None
         else None
     )
     ```
   - Never pass `sort_keys=True`. Send `content=body_bytes` on every attempt so the server's `JSON.stringify({ method, url, body })` hash matches byte-for-byte on retries.
3. **Retryable conditions** (up to `max_retries` retries = `max_retries + 1` total attempts):
   - Network / connection errors (`APIConnectionError`) and per-attempt timeouts (`APIConnectionTimeoutError`, mapped from `httpx.TimeoutException`).
   - NEVER catch or retry `APIUserAbortError` or `asyncio.CancelledError` (a `BaseException` in Python 3.10+).
   - HTTP `408`, `429`, `502`, `503`, `504` on **any** HTTP method.
   - HTTP `409` **ONLY** when `error.code == "request_in_progress"`.
   - HTTP `500` **ONLY** on `GET` and `DELETE` (NEVER on `POST` or `PUT`).
   - NEVER retry `402` (`QuotaExceededError`) or any other `4xx`.
4. **Backoff formula** (`attempt` = 0-indexed retry number `0, 1, ...`):
   - If `isinstance(error, RateLimitError) and error.retry_after is not None`:
     `delay = min(error.retry_after, 60.0)` (**exact, no jitter**).
   - Otherwise:
     `delay = min(0.5 * (2 ** attempt), 8.0) * random.uniform(0.75, 1.0)`.
   - Sleep uses `time.sleep(delay)` in `SyncAPIClient` and `await asyncio.sleep(delay)` in `AsyncAPIClient` (routed through `_sleep` / `_asleep` hooks so tests can mock/inspect sleep durations cleanly).

### 4.3 Path, Query & Response Handling (`_base_client.py`, `_response.py`)

- **Path parameters:** Helper `encode_path_param(value: str, name: str = "param") -> str`:
  - Reject empty string `""` with `ValueError(f"Path parameter '{name}' must not be empty.")`.
  - Encode with `urllib.parse.quote(value, safe="")` (encodes `/` as `%2F`, spaces as `%20`, etc.).
- **Query parameters:** Helper `encode_query(query: Mapping[str, Any] | None) -> list[tuple[str, str]]`:
  - Skip entries whose value is `None` or `NOT_GIVEN`.
  - Sequences (`list` / `tuple`, NOT `str`/`bytes`): expand as repeated key pairs `[("status", "failed"), ("status", "draft")]`, skipping `None` / `NOT_GIVEN` items.
  - Booleans (`isinstance(v, bool)` checked BEFORE `int`!): serialize as lowercase `"true"` / `"false"`.
  - Merge `extra_query` on top of method query parameters.
- **Response parsing:**
  - `204 No Content` or empty response body (`not response.content`): return `None`.
  - Non-JSON `Content-Type` (`"json"` not in `content_type.lower()`): return raw `response.text` (`str`).
  - JSON `Content-Type`: parse JSON and validate into target Pydantic model / `TypeAdapter` when `cast_to` is provided (or return decoded JSON object for low-level escape hatches when `cast_to` is `None`).
- **`APIResponse[T]` (`_response.py`):**
  - Wraps `http_response: httpx.Response`, `request_id: str | None` (`headers.get("x-request-id")`), `rate_limit: RateLimitInfo(limit, remaining, reset)` parsed from `x-ratelimit-limit`, `x-ratelimit-remaining`, `x-ratelimit-reset` (non-numeric/missing -> `None`).
  - `.parse() -> T` caches and returns the parsed payload; `.data` property returns `self.parse()`.

### 4.4 Sentinel & Schema-Aware Request Serialization (`_types.py`, `types/_base.py`)

- `NotGiven` sentinel class with singleton `NOT_GIVEN = NotGiven()` (plus aliases `Omit = NotGiven`, `OMIT = NOT_GIVEN`). `bool(NOT_GIVEN) is False`.
- `BulkitModel(BaseModel)` in `src/bulkit/types/_base.py`:
  ```python
  class BulkitModel(BaseModel):
      model_config = ConfigDict(
          alias_generator=to_camel,
          populate_by_name=True,
          extra="ignore",
      )
  ```
  - All response models inherit from `BulkitModel`.
  - Reserved keyword fields (`from` on `Stats` and `StatsInsights`) are declared as `from_: str = Field(alias="from")`.
  - Unknown server fields are silently ignored (`extra="ignore"`) for v1 forward compatibility.
- **CRITICAL: Map-Key Preservation on Request Serialization:**
  - Nested request `TypedDict`s use idiomatic Python `snake_case` keys (`channel_id`, `post_type`, `media_ids`, `media_alt_text`, `media_user_tags`, `scheduled_at`, `tag_ids`, `part_numbers`, `file_name`, `mime_type`).
  - However, Bulkit has three user-keyed maps whose keys **MUST NOT** be camelCased:
    - `CreatePostChannel.options` / `RevisePostChannel.options` (keys are platform option names like `location_id`, `privacy_level`, `board_id`)
    - `CreatePostBlock.media_alt_text` (keys are media IDs like `med_123`)
    - `CreatePostBlock.media_user_tags` (keys are media IDs like `med_123`)
  - Therefore, request payloads MUST use **explicit schema-aware serialization helpers** (not a naive recursive `to_camel` over arbitrary dicts) that map only the known struct keys to camelCase, leave arbitrary map keys verbatim, and omit any key whose value is `NOT_GIVEN`.

### 4.5 Exception Envelope Parsing (`_exceptions.py`)

- `APIError` attributes:
  - `status_code: int`
  - `code: ApiErrorCode | None`
  - `message: str`
  - `field: str | None`
  - `details: list[FieldError] | None`
  - `request_id: str | None` (prefers `error.requestId`, falls back to `headers.get("x-request-id")`)
  - `headers: httpx.Headers`
  - `body: Any` (raw parsed body or text)
- Parse `{ "error": { "code", "message", "field", "details", "requestId" } }` defensively (non-JSON or non-envelope bodies still construct the right status subclass with `message=f"Request failed with status {status_code}"` and `request_id=headers.get("x-request-id")`).
- `RateLimitError.retry_after -> float | None`: parses `Retry-After` header via `float(raw)`; returns value iff `math.isfinite(val) and val >= 0`, else `None`.

### 4.6 Cursor Pagination (`_pagination.py`)

- 4 paginated endpoints: `posts.list`, `posts.comments.list`, `media.list`, `webhooks.deliveries`.
- `SyncCursorPage[T]` and `AsyncCursorPage[T]`:
  - `data: list[T]`
  - `next_cursor: str | None`
  - `has_more: bool | None` (`None` on `CommentPage`, which omits `hasMore`; `bool` on `PostPage`, `MediaPage`, `WebhookDeliveryPage`)
  - `http_response: httpx.Response`
  - `has_next_page() -> bool`: **strictly** `return self.next_cursor is not None` (never terminates early on `data == []` when `next_cursor` is non-null).
  - `get_next_page()` / `async get_next_page()`: raises `BulkitError` if `next_cursor is None`.
  - `iter_pages()` / `async iter_pages()`: yields `self`, then fetches next pages while `has_next_page()`.
  - `__iter__()` / `__aiter__()`: yields every `item: T` across `iter_pages()`.
- Validation: if the decoded response is not a `dict` or `not isinstance(raw.get("data"), list)`, raise `BulkitError("Expected a paged response ({ data, nextCursor }) from the API...")`. Treat missing `nextCursor` as `None`.

### 4.7 Media & Streaming Concurrent Multipart Uploads (`resources/media.py`)

- `media.upload(file, *, file_name=NOT_GIVEN, mime_type=NOT_GIVEN, extra_headers=..., extra_query=..., timeout=..., idempotency_key=...) -> MediaItem`:
  - Accepts `Path | str` (file path), `bytes`, `BinaryIO`, or `(filename, content, mime_type)` tuple.
  - Infers `file_name` from `Path`/`str`/named stream/tuple; raises `ValueError` if missing.
  - Infers `mime_type` from tuple or `mimetypes.guess_type(file_name)` (defaults to `"application/octet-stream"` if unknown on single upload, or passes through `httpx` files tuple).
  - Sends `multipart/form-data` with field name `"file"`, letting `httpx` set `Content-Type: multipart/form-data; boundary=...` (never `application/json`).
- `media.upload_multipart(file, *, file_name=NOT_GIVEN, mime_type=NOT_GIVEN, concurrency=4, idempotency_key=NOT_GIVEN, extra_headers=..., extra_query=..., timeout=...) -> MediaItem`:
  - Accepts `Path | str`, `bytes`, or seekable `BinaryIO` **without loading multi-GB files into RAM**:
    - `Path | str`: `size = os.path.getsize(path)`. Each part worker reads only `[offset, offset + part_size)` via its own read-only file handle (`open(path, "rb")`, `seek`, `read`).
    - `bytes`: zero-copy slice `bytes(memoryview(data)[offset : offset + part_size])` (or `memoryview` slice).
    - `BinaryIO`: verify `file.seekable()` (else raise `ValueError`); determine size via `seek(0, SEEK_END)` (restoring original position); guard `seek` + `read` with `threading.Lock` (sync) or `asyncio.Lock` (async).
  - Validates `file_name` and `mime_type` (guessing `mime_type` via `mimetypes.guess_type` when omitted; raises `ValueError` if still missing).
  - Validates `idempotency_key`: if provided and `len(idempotency_key) > 246`, raise `ValueError` BEFORE `uploads.start()`.
  - Step 1: `uploads.start(file_name=..., mime_type=..., size=..., idempotency_key=f"{key}:start" if key else NOT_GIVEN)`.
  - Step 2: Clamp `concurrency = max(1, min(concurrency, 100))` (default `4`). Process part numbers `1..session.part_count` in batches of `concurrency` (guaranteed `<= 100` parts per sign request).
  - Step 3: For each batch, call `uploads.sign_parts(session.id, part_numbers=batch, idempotency_key=NOT_GIVEN)` (always a fresh auto UUID, NEVER caller's key).
  - Step 4: Upload each part in the batch concurrently (`ThreadPoolExecutor(max_workers=concurrency)` for sync; `asyncio.gather` + `asyncio.Semaphore(concurrency)` for async) via a **clean unauthenticated `httpx.Client` / `httpx.AsyncClient`** (closed cleanly via `with` / `async with`) sending raw chunk bytes with `PUT part.url` and **NO** `Authorization`, `x-api-key`, `Idempotency-Key`, or SDK `default_headers`. Non-2xx response raises `APIConnectionError(f"Uploading part {part.part_number} failed with status {resp.status_code}.")`.
  - Step 5: Call `uploads.complete(session.id, idempotency_key=f"{key}:complete" if key else NOT_GIVEN)`.
  - Step 6: Any exception raised after `uploads.start()` triggers `uploads.abort(session.id)` inside `except` (suppressing any error from `abort`) before re-raising the original exception.

### 4.8 Webhooks Verification & Signing (`webhooks.py`)

- Exports:
  - `SIGNATURE_HEADER = "x-bulkit-signature"`
  - `verify_webhook(payload: str | bytes, headers: Mapping[str, str | Sequence[str]], *, secret: str, tolerance_seconds: int | None = 300, _now: Callable[[], float] | None = None) -> WebhookEvent`
  - `sign_webhook_payload(payload: str | bytes, secret: str, timestamp: int | None = None) -> str`
- Behavior:
  - Case-insensitive lookup for `x-bulkit-signature`. If header value is a `Sequence[str]` (and not `str`), use its first element (if non-empty). Missing -> `WebhookVerificationError`.
  - Parse comma-separated `k=v` pairs (`t=<unix_seconds>`, one or more `v1=<hex>`). Missing/non-int `t` or zero `v1` values -> `WebhookVerificationError`.
  - Replay check: if `tolerance_seconds is not None` and `abs(int(now) - timestamp) > tolerance_seconds`, raise `WebhookVerificationError`.
  - Compute `expected = hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("utf-8") + raw_bytes, hashlib.sha256).hexdigest()`.
  - Compare `any(hmac.compare_digest(expected, sig) for sig in signatures)`. Mismatch -> `WebhookVerificationError`.
  - Decode JSON from `raw_bytes` and validate into discriminated `WebhookEvent` union (`post.published`, `post.failed`, `post.partially_failed`, `channel.needs_reconnect`, `webhook.test`). Invalid JSON or invalid event envelope -> `WebhookVerificationError`.
- `client.webhooks.unwrap(...)` and `async_client.webhooks.unwrap(...)` are both **synchronous** thin wrappers around `verify_webhook(...)` (CPU-only crypto, zero I/O).

---

## 5. Complete Resource & Method Parity Matrix (34 REST Endpoints + 2 Helpers)

Every HTTP method below exists identically on both `Bulkit` (sync) and `AsyncBulkit` (`async def`), plus `client.with_raw_response.<resource>.<method>(...)` returning `APIResponse[ReturnType]`.

| Resource | Method | HTTP Route | Query / Body Params (Pythonic `snake_case`) | Return Type |
| --- | --- | --- | --- | --- |
| `channels` | `list()` | `GET /channels` | — | `list[Channel]` |
| `channels` | `capabilities(channel_id)` | `GET /channels/{id}/capabilities` | — | `ChannelCapabilities` |
| `channels` | `option_choices(channel_id, key, *, q=..., value=...)` | `GET /channels/{id}/options/{key}/choices` | `q: str`, `value: str` | `OptionChoices` (`list[OptionChoice]`) |
| `platforms` | `list()` | `GET /platforms` | — | `list[Platform]` |
| `tags` | `list()` | `GET /tags` | — | `list[Tag]` |
| `usage` | `retrieve()` | `GET /usage` | — | `Usage` |
| `stats` | `retrieve(*, from_, to, timezone=...)` | `GET /stats` | `from` (req), `to` (req), `timezone` | `Stats` |
| `stats` | `insights(*, from_, to, timezone=..., channel=..., platform=..., tag=...)` | `GET /stats/insights` | `from` (req), `to` (req), `timezone`, `channel[]`, `platform[]`, `tag[]` | `StatsInsights` |
| `posts` | `create(*, intent, channels, scheduled_at=..., tag_ids=...)` | `POST /posts` | JSON `CreatePostRequest` | `Post` |
| `posts` | `retrieve(post_id)` | `GET /posts/{id}` | — | `Post` |
| `posts` | `list(*, cursor=..., limit=..., status=..., tag=..., from_=..., to=...)` | `GET /posts` | `cursor: str`, `limit`, `status[]`, `tag[]`, `from`, `to` | `SyncCursorPage[Post]` / `AsyncCursorPage[Post]` |
| `posts` | `update(post_id, *, intent, channels, scheduled_at=..., tag_ids=...)` | `PUT /posts/{id}` | JSON `CreatePostRequest` | `Post` |
| `posts` | `delete(post_id)` | `DELETE /posts/{id}` | — | `None` |
| `posts` | `publish(post_id)` | `POST /posts/{id}/publish` | — | `Post` |
| `posts` | `retract(post_id)` | `POST /posts/{id}/retract` | — | `RetractResult` |
| `posts` | `revise(post_id, *, channels)` | `POST /posts/{id}/revise` | JSON `RevisePostRequest` | `ReviseResult` |
| `posts` | `metrics(post_id)` | `GET /posts/{id}/metrics` | — | `PostMetrics` |
| `posts.comments` | `list(post_id, *, channel_id, cursor=...)` | `GET /posts/{id}/comments` | `channelId: str` (req), `cursor: str` | `SyncCursorPage[Comment]` / `AsyncCursorPage[Comment]` |
| `posts.comments` | `reply(post_id, comment_id, *, channel_id, text)` | `POST /posts/{id}/comments/{commentId}/replies` | JSON `{channelId, text}` | `CommentReply` |
| `media` | `list(*, cursor=..., limit=...)` | `GET /media` | `cursor: str`, `limit` | `SyncCursorPage[MediaItem]` / `AsyncCursorPage[MediaItem]` |
| `media` | `upload(file, *, file_name=..., mime_type=...)` | `POST /media` | `multipart/form-data` `file` | `MediaItem` |
| `media` | `upload_multipart(file, *, file_name=..., mime_type=..., concurrency=4, idempotency_key=...)` | *(Helper)* | Streaming multipart orchestration | `MediaItem` |
| `media` | `delete(media_id)` | `DELETE /media/{id}` | — | `None` |
| `media.uploads` | `start(*, file_name, mime_type, size)` | `POST /media/uploads` | JSON `StartMediaUploadRequest` | `MediaUpload` |
| `media.uploads` | `sign_parts(upload_id, *, part_numbers)` | `POST /media/uploads/{id}/parts` | JSON `{partNumbers}` | `list[MediaUploadPart]` |
| `media.uploads` | `complete(upload_id)` | `POST /media/uploads/{id}/complete` | — | `MediaItem` |
| `media.uploads` | `abort(upload_id)` | `DELETE /media/uploads/{id}` | — | `None` |
| `webhooks` | `create(*, url, events, description=...)` | `POST /webhooks` | JSON `CreateWebhookRequest` | `IssuedWebhookEndpoint` |
| `webhooks` | `retrieve(webhook_id)` | `GET /webhooks/{id}` | — | `WebhookEndpoint` |
| `webhooks` | `list()` | `GET /webhooks` | — | `list[WebhookEndpoint]` |
| `webhooks` | `update(webhook_id, *, url=..., description=..., events=..., enabled=...)` | `PUT /webhooks/{id}` | JSON `UpdateWebhookRequest` | `WebhookEndpoint` |
| `webhooks` | `delete(webhook_id)` | `DELETE /webhooks/{id}` | — | `None` |
| `webhooks` | `deliveries(webhook_id, *, cursor=..., limit=...)` | `GET /webhooks/{id}/deliveries` | `cursor: str`, `limit` | `SyncCursorPage[WebhookDelivery]` / `AsyncCursorPage[WebhookDelivery]` |
| `webhooks` | `roll_secret(webhook_id)` | `POST /webhooks/{id}/roll-secret` | — | `IssuedWebhookEndpoint` |
| `webhooks` | `test(webhook_id)` | `POST /webhooks/{id}/test` | — | `WebhookTestResult` |
| `webhooks` | `unwrap(payload, headers, *, secret, tolerance_seconds=300)` | *(Helper — sync on both clients)* | Constant-time HMAC verification | `WebhookEvent` |

**Per-request keyword overrides:**
- Every read (`GET`) and `DELETE` method accepts: `extra_headers: Headers | None = None`, `extra_query: Query | None = None`, `timeout: float | httpx.Timeout | NotGiven = NOT_GIVEN`.
- Every write (`POST` / `PUT`) method additionally accepts: `idempotency_key: str | NotGiven = NOT_GIVEN`.
- Low-level `client.get`, `client.post`, `client.put`, `client.delete`, `client.request` accept `extra_headers`, `extra_query`, `timeout`, `max_retries`, and (on writes/request) `idempotency_key`.

---

## 6. Cross-Module Interface Contracts (Gate 2 Parallel Safety)

Because Gate 2 dispatches Claude Code (Core) and Codex (`src/bulkit/types/`) in parallel, these exact import contracts are locked:

1. `bulkit.types._base` exports:
   - `BulkitModel` (`pydantic.BaseModel` with `alias_generator=to_camel`, `populate_by_name=True`, `extra="ignore"`)
2. `bulkit.types._errors` exports:
   - `ApiErrorCode` (`Union[Literal[<all 83 codes>], str]`)
   - `FieldError(BulkitModel)` (`field: str`, `message: str`)
   - `ErrorDetail(BulkitModel)` (`code: ApiErrorCode`, `message: str`, `field: str | None = None`, `details: list[FieldError] | None = None`, `request_id: str | None = None`)
3. `bulkit.types.webhook` exports:
   - `WebhookEvent` (discriminated union over `WebhookPostPublishedEvent`, `WebhookPostFailedEvent`, `WebhookPostPartiallyFailedEvent`, `WebhookChannelNeedsReconnectEvent`, `WebhookTestEvent`, or 3 typed variants with `Literal` `type` fields + `Field(discriminator="type")`)
   - `WEBHOOK_EVENT_ADAPTER: TypeAdapter[WebhookEvent]`
4. `bulkit._exceptions` imports `ApiErrorCode`, `ErrorDetail`, `FieldError` from `bulkit.types._errors`.
5. `bulkit.webhooks` imports `WebhookEvent`, `WEBHOOK_EVENT_ADAPTER` from `bulkit.types.webhook` and `WebhookVerificationError` from `bulkit._exceptions`.
