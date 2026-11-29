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
| Safe Idempotency & Retries | `stripe-python` | Auto `Idempotency-Key` (`uuid4()`) on `POST`/`PUT`, reused across retries, with JSON serialized **once** to `bytes` (`allow_nan=False`) before the retry loop for exact-byte stability. |
| Constant-Time Webhooks | `stripe-python` | Standalone `verify_webhook` & `sign_webhook_payload` using byte-level `hmac.compare_digest`, multi-`v1` support, strict timestamp parsing, and configurable replay tolerance. |
| Forward-Compatible Schemas | Bulkit v1 Stability Contract | Response models use `extra="ignore"`; every **response-side** enum is `Union[Literal[...], str]`; unknown webhook event types fall back to `UnknownWebhookEvent` rather than causing 400s. |
| Lean Dependencies | `resend-python` | Only 3 runtime deps: `httpx>=0.27.0`, `pydantic>=2.7.0,<3.0.0`, `typing-extensions>=4.10.0`. |

> **Python 3.10 Compatibility Rule:** Never use Python 3.12+ syntax (`type X[T] = ...`, `class Foo[T]: ...`). Always include `from __future__ import annotations`, and use `TypeVar`, `Generic`, `TypeAlias`, `NotRequired`, and `override` from `typing` / `typing_extensions`.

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
│   ├── _types.py                   # NotGiven, NOT_GIVEN, Omit, OMIT, NotGivenOr, FileTypes, Headers, Query, Timeout, RequestOptions
│   ├── _exceptions.py              # BulkitError hierarchy (+ APIResponseValidationError), status mapping, error envelope parser
│   ├── _response.py                # RateLimitInfo, APIResponse[T]
│   ├── _pagination.py              # SyncCursorPage[T], AsyncCursorPage[T], AsyncPaginator[T]
│   ├── _base_client.py             # SyncAPIClient, AsyncAPIClient, retry engine, byte-stable JSON, path/query encoding, external PUT
│   ├── _resource.py                # SyncAPIResource, AsyncAPIResource
│   ├── webhooks.py                 # SIGNATURE_HEADER, verify_webhook, sign_webhook_payload
│   ├── client.py                   # Bulkit, AsyncBulkit, BulkitWithRawResponse, AsyncBulkitWithRawResponse
│   ├── types/
│   │   ├── __init__.py             # Public re-exports of all models, TypedDicts, and literal aliases
│   │   ├── _base.py                # BulkitModel (Pydantic v2 BaseModel)
│   │   ├── _errors.py              # ApiErrorCode (83 literals | str), FieldError, ErrorDetail
│   │   ├── shared.py               # Open response enums (PlatformId, PostStatus, etc.), request literals, MediaLimits, ChannelOperationOutcome, MediaUserTag, MediaUserTagParam
│   │   ├── channel.py              # Channel, ChannelCapabilities (+ inline sub-models), OptionChoice, OptionChoices
│   │   ├── platform.py             # Platform, PlatformLimits (+ inline sub-models), PostType
│   │   ├── tag.py                  # Tag
│   │   ├── usage.py                # Usage, UsageMetric, UsagePosts, UsageStorage
│   │   ├── stats.py                # Stats, StatsInsights, StatsTotals, StatsDay, StatsChannel, StatsTag, Insight*
│   │   ├── post.py                 # Post, PostChannel, PostBlock, Attachment, PostMetrics*, RetractResult, ReviseResult, CreatePost*Param, RevisePost*Param, serialize_create_post_body, serialize_revise_post_body
│   │   ├── comment.py              # Comment (recursive + model_rebuild()), CommentReply
│   │   ├── media.py                # MediaItem, MediaUpload, MediaUploadPart
│   │   └── webhook.py              # WebhookEndpoint, IssuedWebhookEndpoint, WebhookDelivery, WebhookTestResult, WebhookEventType, WebhookPostData, WebhookChannelData, WebhookEvent discriminated union + WEBHOOK_EVENT_ADAPTER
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
    BulkitError <|-- APIResponseValidationError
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
      timeout: float | httpx.Timeout = DEFAULT_TIMEOUT,  # 60.0 (per-phase httpx.Timeout)
      max_retries: int = DEFAULT_MAX_RETRIES,             # 2 (3 total attempts)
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
- **Secret redaction & header priority:**
  - Never include `_api_key` in `__repr__`, `__str__`, logs, exception messages, or persistent `httpx.Client.headers`.
  - Build per-request `httpx.Headers` (case-insensitive) in priority order (lowest -> highest):
    1. `Accept: application/json`, `User-Agent: bulkit-python/{__version__}`
    2. `default_headers`
    3. `extra_headers`
    4. `Content-Type: application/json` (ONLY when JSON body bytes are present; NEVER for `multipart/form-data`)
    5. `Idempotency-Key: <key>` (ONLY on `POST` and `PUT`; NEVER on `GET` or `DELETE` — even if present in `extra_headers`, strip it on `GET`/`DELETE`!)
    6. `Authorization: Bearer {self._api_key}` (**ALWAYS set last** on case-insensitive `httpx.Headers` so it overwrites any `authorization` header regardless of casing).

### 4.2 Exact-Byte Idempotency & Retry Engine (`_base_client.py`)

1. **Idempotency key generation & validation:**
   - On `POST` and `PUT` (all write routes, matching Node SDK):
     - Resolve caller key: explicit `idempotency_key` param (if not `NOT_GIVEN` and not `None`) else case-insensitive `Idempotency-Key` from `extra_headers` (if provided) else generate `str(uuid.uuid4())`.
     - Validate `len(key) <= 255` (raise `ValueError` if longer; `media.upload_multipart` additionally validates `<= 246` for `:start`/`:complete` suffixes).
     - Reuse the **exact same** `Idempotency-Key` across every retry attempt of that logical call.
   - On `GET` and `DELETE`: **NEVER** send `Idempotency-Key`.
2. **Exact byte-for-byte serialization stability:**
   - Before entering the retry loop, strip all `NOT_GIVEN` entries from the JSON payload and serialize **once** to `bytes`:
     ```python
     body_bytes: bytes | None = (
         json.dumps(
             cleaned_body,
             separators=(",", ":"),
             ensure_ascii=False,
             allow_nan=False,
         ).encode("utf-8")
         if cleaned_body is not None
         else None
     )
     ```
   - Never pass `sort_keys=True`. Send `content=body_bytes` on every attempt so every retry transmits identical bytes.
3. **Retryable conditions** (up to `max_retries` retries = `max_retries + 1` total attempts):
   - Network / transport errors: map `httpx.TimeoutException` -> `APIConnectionTimeoutError`, `httpx.TransportError` -> `APIConnectionError` (both retryable). Do **not** retry `httpx.UnsupportedProtocol` or `httpx.InvalidURL` (wrap as non-retryable `BulkitError`).
   - NEVER catch or retry `APIUserAbortError` (reserved for explicit caller abort hooks) or `asyncio.CancelledError` (`BaseException` since Python 3.8).
   - HTTP `408`, `429`, `502`, `503`, `504` on **any** HTTP method.
   - HTTP `409` **ONLY** when `error.code == "request_in_progress"`.
   - HTTP `500` **ONLY** on `GET` and `DELETE` (NEVER on `POST` or `PUT`).
   - NEVER retry `402` (`QuotaExceededError`) or any other `4xx`.
4. **Backoff formula** (`attempt` = 0-indexed retry number `0, 1, ...`):
   - If `isinstance(error, RateLimitError) and error.retry_after is not None`:
     `delay = min(error.retry_after, 60.0)` (**exact, no jitter**).
     *(Intentional improvement over Node SDK where `Number(null) === 0`: a 429 missing `Retry-After` yields `retry_after = None` and uses exponential backoff with jitter rather than retrying immediately.)*
   - Otherwise:
     `delay = min(0.5 * (2 ** attempt), 8.0) * random.uniform(0.75, 1.0)`.
   - Sleep uses `self._sleep(delay)` (`time.sleep`) in `SyncAPIClient` and `await self._asleep(delay)` (`asyncio.sleep`) in `AsyncAPIClient` so tests can mock/inspect sleep durations cleanly.
   - Note: `httpx.Timeout(60.0)` applies per I/O phase (connect/read/write/pool), matching standard `httpx` semantics.

### 4.3 Path, Query & Response Handling (`_base_client.py`, `_response.py`)

- **Path parameters:** `encode_path_param(value: str, name: str = "param") -> str`:
  - Reject empty string `""` with `ValueError(f"Path parameter '{name}' must not be empty.")`.
  - Encode with `urllib.parse.quote(value, safe="")` (encodes `/` as `%2F`, spaces as `%20`, etc.).
- **Query parameters:** `encode_query(query: Query | None, extra_query: Query | None = None) -> list[tuple[str, str]]`:
  - Merge `extra_query` over `query`.
  - Skip entries whose value is `None` or `NOT_GIVEN`.
  - Sequences (`list` / `tuple`, NOT `str`/`bytes`): expand as repeated key pairs `[("status", "failed"), ("status", "draft")]`, skipping `None` / `NOT_GIVEN` items.
  - Booleans (`isinstance(v, bool)` checked BEFORE `int`!): serialize as lowercase `"true"` / `"false"`.
- **Response parsing (`APIResponse[T]`):**
  - `204 No Content` or empty body (`not response.content`): parsed value is `None`.
  - Non-JSON `Content-Type` (`"json"` not in `content_type.lower()`): parsed value is raw `response.text` (`str`).
  - JSON `Content-Type`: decode JSON (`json.loads(response.content)`). Invalid JSON on a 2xx JSON response raises `APIResponseValidationError`.
  - If `cast_to` is provided:
    - If `isinstance(cast_to, TypeAdapter)`: call `cast_to.validate_python(decoded)`.
    - Else if `isinstance(cast_to, type) and issubclass(cast_to, BaseModel)`: call `cast_to.model_validate(decoded)`.
    - Else if `cast_to is None` or `cast_to is type(None)`: return `None` / raw decoded value (`object` for low-level escape hatches).
    - Any `pydantic.ValidationError` is caught and re-raised as `APIResponseValidationError(message=..., http_response=response, cause=exc)` so raw Pydantic errors never leak.
- **`APIResponse[T]` (`_response.py`):**
  - Attributes/properties: `http_response: httpx.Response`, `status_code: int`, `headers: httpx.Headers`, `request_id: str | None` (`headers.get("x-request-id")`), `rate_limit: RateLimitInfo(limit: int | None, remaining: int | None, reset: float | None)` parsed from `x-ratelimit-limit`, `x-ratelimit-remaining`, `x-ratelimit-reset` (non-numeric/missing -> `None`).
  - `.parse() -> T` caches and returns the parsed payload; `.data` property returns `self.parse()`.

### 4.4 Sentinel, Open Response Models & Schema-Aware Request Serialization (`_types.py`, `types/_base.py`, `types/shared.py`)

- `NotGiven` sentinel class with singleton `NOT_GIVEN = NotGiven()` (aliases `Omit = NotGiven`, `OMIT = NOT_GIVEN`). `bool(NOT_GIVEN) is False`.
- `BulkitModel(BaseModel)` in `src/bulkit/types/_base.py`:
  ```python
  class BulkitModel(BaseModel):
      model_config = ConfigDict(
          alias_generator=to_camel,
          populate_by_name=True,
          extra="ignore",
      )
  ```
- **Forward-Compatibility Rule for Enums:**
  - All **response-side** enum fields MUST be typed as `Union[Literal[...], str]` (same pattern as `ApiErrorCode`) so any new platform, post status, channel status, webhook status/eventType, usage plan, or insight kind added by the server parses cleanly without raising.
  - **Request-side** parameter enums may remain closed `Literal[...]` (e.g., `PostIntent = Literal["draft", "schedule", "now"]`, `WebhookSubscribableEvent = Literal["post.published", "post.failed", "post.partially_failed", "channel.needs_reconnect"]` — explicitly excluding `"webhook.test"`).
- **Datetimes:** All date/date-time response fields (`createdAt`, `scheduledAt`, `from`, `to`, `date`, etc.) are typed as `str` (matching Node SDK & preserving exact ISO strings). Request date-time params accept `str`.
- **Schema quirks captured from `spec/openapi.json`:**
  - `OptionChoices = list[OptionChoice]` (top-level array in spec).
  - `Stats.from_` and `StatsInsights.from_` declared as `from_: str = Field(alias="from")`.
  - `Comment` is recursive (`replies: list[Comment]`) and MUST call `Comment.model_rebuild()`.
  - `ChannelCapabilities.media` and `PlatformLimits.media` share one `MediaLimits` / `MediaKindLimits` model in `types/shared.py`.
  - `RetractResult` (`removed`, `remaining`) and `ReviseResult` (`revised`, `unchanged`) share one `ChannelOperationOutcome` model (`channel_id: str | None`, `platform: PlatformId | None`, `reason: str | None`).
  - Optional + nullable response fields get `= None` defaults: `PostChannel.{title, post_type, options}`, `PlatformLimits.{max_characters_per_account, url_weight, max_reply_characters, user_tags}`, `ErrorDetail.{field, details}`.
- **CRITICAL — Schema-Aware Request Serialization (Map-Key Preservation):**
  - Bulkit has three user-keyed maps whose keys **MUST NOT** be camelCased:
    - `CreatePostChannelParam["options"]` / `RevisePostChannelParam["options"]` (platform option keys like `location_id`, `privacy_level`, `board_id`)
    - `CreatePostBlockParam["media_alt_text"]` (media IDs like `med_123`)
    - `CreatePostBlockParam["media_user_tags"]` (media IDs like `med_123`)
  - Request payloads use explicit schema-aware helpers in `bulkit.types.post` (`serialize_create_post_body`, `serialize_revise_post_body`) that rename only known struct keys (`snake_case` -> `camelCase`), preserve map keys verbatim, and omit all `NOT_GIVEN` fields.

### 4.5 Exception Envelope Parsing (`_exceptions.py`)

- `APIError` attributes: `status_code: int`, `code: ApiErrorCode | None`, `message: str`, `field: str | None`, `details: list[FieldError] | None`, `request_id: str | None` (prefers `error.requestId`, falls back to `headers.get("x-request-id")`), `headers: httpx.Headers`, `body: Any`.
- `APIResponseValidationError(BulkitError)`: carries `http_response: httpx.Response` and `cause: Exception | None`.
- `RateLimitError.retry_after -> float | None`: parses `Retry-After` header via `float(raw)`; returns value iff `math.isfinite(val) and val >= 0`, else `None`.
- `__repr__` / `__str__` on all exceptions MUST NEVER leak `Authorization` headers or `api_key`.

### 4.6 Cursor Pagination (`_pagination.py`)

- 4 paginated endpoints: `posts.list`, `posts.comments.list`, `media.list`, `webhooks.deliveries`.
- **`SyncCursorPage[T]`** and **`AsyncCursorPage[T]`**:
  - `data: list[T]`
  - `next_cursor: str | None`
  - `has_more: bool | None` (`None` on `CommentPage`; `bool` on `PostPage`, `MediaPage`, `WebhookDeliveryPage`)
  - `http_response: httpx.Response`
  - `has_next_page() -> bool`: **strictly** `return self.next_cursor is not None` (NEVER stops early on `data == []` when `next_cursor` is non-null).
  - `get_next_page()` / `async get_next_page()`: raises `BulkitError("No next page; check has_next_page() before calling get_next_page().")` if `next_cursor is None`. Re-issues the request preserving all original query params (e.g., `channelId`, `limit`, `status`) and `options`, overriding only `cursor=self.next_cursor`.
  - `iter_pages()` / `async iter_pages()`: yields `self`, then fetches subsequent pages while `has_next_page()`.
  - `__iter__()` / `__aiter__()`: yields every `item: T` across `iter_pages()`.
- **`AsyncPaginator[T]`** (returned by async `.list()` / `.deliveries()` methods — stainless/openai style):
  - Implements **BOTH** `__await__()` -> `AsyncCursorPage[T]` (fetches page 1) **AND** `__aiter__()` -> `AsyncIterator[T]` (fetches page 1 and auto-paginates every item).
  - Enables both `async for post in async_client.posts.list():` (zero `await`!) AND `page = await async_client.posts.list()`!
- Validation on page construction: if response JSON is not a `dict` or `not isinstance(raw.get("data"), list)`, raise `BulkitError("Expected a paged response ({ data, nextCursor }) from the API...")`. Missing `nextCursor` is treated as `None`.
- `with_raw_response` on paginated endpoints: returns `APIResponse[SyncCursorPage[T]]` (sync) or `Coroutine[Any, Any, APIResponse[AsyncCursorPage[T]]]` (async); the parsed page remains fully capable of `get_next_page()` / iteration.

### 4.7 Media & Streaming Concurrent Multipart Uploads (`resources/media.py`)

- **`media.upload(...)`:**
  - Accepts `Path | str` (file path), `bytes`, `BinaryIO`, or `(filename, content, mime_type)` tuple.
  - **Retry-safe materialization:** Before entering the retry loop, read `Path | str` via `with open(path, "rb")` (always closing SDK-opened handles!) or `BinaryIO` into `bytes` once (single uploads are `<= 100 MB`) so retries on `POST /media` never resend an exhausted stream.
  - Infers `file_name` from `Path`/`str`/named stream/tuple (raises `ValueError` if missing); infers `mime_type` from tuple or `mimetypes.guess_type(file_name)` (defaults to `"application/octet-stream"` if unknown).
  - Sends `multipart/form-data` field `"file"` via `_request(..., files={"file": (file_name, content_bytes, mime_type)})`.
- **`media.upload_multipart(...)`:**
  - Accepts `Path | str`, `bytes`, or seekable `BinaryIO` **without loading multi-GB files into RAM**:
    - `Path | str`: `size = os.path.getsize(path)`. Each part reads `[offset, offset + part_size)` via its own read-only handle (`open(path, "rb")`, `seek`, `read`). In async mode, wrap file open/seek/read in `await asyncio.to_thread(...)` so disk I/O never blocks the event loop.
    - `bytes`: slice `file[offset : offset + part_size]` (or `memoryview`).
    - `BinaryIO`: verify `file.seekable()` (else raise `ValueError`); determine size via `seek(0, SEEK_END)` (restoring original position); guard `seek` + `read` with `threading.Lock` (sync) or `asyncio.Lock` + `asyncio.to_thread` (async).
  - Validate `size >= 1` BEFORE `uploads.start()` (raises `ValueError`).
  - Validate `file_name` and `mime_type` (guessing via `mimetypes.guess_type`; raises `ValueError` if unresolved).
  - Validate `idempotency_key`: if provided and `len(idempotency_key) > 246`, raise `ValueError` BEFORE `uploads.start()`.
  - Step 1: `uploads.start(file_name=..., mime_type=..., size=..., idempotency_key=f"{key}:start" if key else NOT_GIVEN)`. Assert `session.part_count * session.part_size >= size` (else abort & raise `BulkitError`).
  - Step 2: Clamp `concurrency = max(1, min(concurrency, 100))` (default `4`). Process part numbers `1..session.part_count` in batches of `concurrency`.
  - Step 3: Sign each batch via `uploads.sign_parts(session.id, part_numbers=batch, idempotency_key=NOT_GIVEN)` (fresh auto UUID, NEVER caller's key).
  - Step 4: Upload each part in the batch concurrently via **`self._client._send_external_put(part.url, content=chunk, timeout=resolved_timeout)`**:
    - `_send_external_put` builds a clean `httpx.Request("PUT", url, content=chunk)` (zero `Authorization`, `x-api-key`, `Idempotency-Key`, or SDK `default_headers`) with explicit `timeout` extension and sends it through `self._client._client.send(request, auth=None)`!
    - This guarantees **zero credential/header leakage** WHILE honoring caller-injected `http_client` transports (`MockTransport`, corporate proxies, custom TLS CA bundles) AND `respx`!
    - Non-2xx status raises `APIConnectionError(f"Uploading part {part.part_number} failed with status {resp.status_code}.")`.
    - **Clean cancellation before abort:**
      - Sync: use `ThreadPoolExecutor(max_workers=concurrency)` with a shared `cancel_event = threading.Event()`; on first exception, set `cancel_event`, call `executor.shutdown(wait=True, cancel_futures=True)` so no sibling PUT races with `abort()`.
      - Async: use `asyncio.Semaphore(concurrency)` + explicit `asyncio.Task` list; on first exception, cancel all remaining tasks and `await asyncio.gather(*tasks, return_exceptions=True)` BEFORE calling `abort()`.
  - Step 5: `uploads.complete(session.id, idempotency_key=f"{key}:complete" if key else NOT_GIVEN)`.
  - Step 6: Wrap everything after `uploads.start()` in `except BaseException:` (catching `Exception`, `KeyboardInterrupt`, `asyncio.CancelledError`) and call `uploads.abort(session.id)` (in async: via `await asyncio.shield(self.uploads.abort(session.id))` inside a shielded `try/except BaseException`), suppressing any abort error before re-raising the original exception.
- `with_raw_response` scope: `MediaWithRawResponse` covers `list`, `upload`, `delete`, and `uploads.{start, sign_parts, complete, abort}`. `upload_multipart` is a multi-step helper and has no `with_raw_response` variant.

### 4.8 Webhooks Verification & Signing (`webhooks.py`)

- Exports:
  - `SIGNATURE_HEADER = "x-bulkit-signature"`
  - `verify_webhook(payload: str | bytes, headers: Mapping[str, str | Sequence[str]], *, secret: str, tolerance_seconds: int | None = 300, _now: Callable[[], float] | None = None) -> WebhookEvent`
  - `sign_webhook_payload(payload: str | bytes, secret: str, timestamp: int | None = None) -> str`
- Behavior:
  - Case-insensitive lookup for `x-bulkit-signature`. If header value is a `Sequence[str]` (and not `str`), use its first element (if non-empty). Missing -> `WebhookVerificationError`.
  - Parse comma-separated `k=v` pairs:
    - `t` MUST match `re.fullmatch(r"\d+", value)` (rejects `" 5"`, `"+5"`, `"5_0"`, non-ASCII digits).
    - Collect all non-empty `v1` values. Missing/invalid `t` or zero `v1` values -> `WebhookVerificationError`.
  - Replay check: if `tolerance_seconds is not None` and `abs(int(now) - timestamp) > tolerance_seconds`, raise `WebhookVerificationError`.
  - Compute `expected = hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("utf-8") + raw_bytes, hashlib.sha256).hexdigest()`.
  - Compare `any(hmac.compare_digest(expected.encode("ascii"), sig.encode("utf-8")) for sig in signatures)` (byte-to-byte comparison prevents `TypeError` on non-ASCII signatures!). Mismatch -> `WebhookVerificationError`.
  - Decode JSON via `json.loads(raw_bytes)`. Invalid JSON or non-dict JSON -> `WebhookVerificationError("Webhook body is not valid JSON.")`.
  - Validate parsed dict with `WEBHOOK_EVENT_ADAPTER.validate_python(parsed)` into the 4-variant discriminated union (`WebhookPostEvent`, `WebhookChannelNeedsReconnectEvent`, `WebhookTestEvent`, `UnknownWebhookEvent`). Unknown future event types safely parse as `UnknownWebhookEvent` rather than raising!
- `client.webhooks.unwrap(...)` and `async_client.webhooks.unwrap(...)` are both **synchronous** thin wrappers around `verify_webhook(...)` (no `with_raw_response` variant).

---

## 5. Complete Resource & Method Parity Matrix (34 REST Endpoints + 2 Helpers)

Every HTTP method below exists identically on `Bulkit` (sync) and `AsyncBulkit` (async), plus `client.with_raw_response.<resource>.<method>(...)` returning `APIResponse[ReturnType]`.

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
| `posts` | `list(*, cursor=..., limit=..., status=..., tag=..., from_=..., to=...)` | `GET /posts` | `cursor: str`, `limit`, `status[]`, `tag[]`, `from`, `to` | `SyncCursorPage[Post]` / `AsyncPaginator[Post]` |
| `posts` | `update(post_id, *, intent, channels, scheduled_at=..., tag_ids=...)` | `PUT /posts/{id}` | JSON `CreatePostRequest` | `Post` |
| `posts` | `delete(post_id)` | `DELETE /posts/{id}` | — | `None` |
| `posts` | `publish(post_id)` | `POST /posts/{id}/publish` | — | `Post` |
| `posts` | `retract(post_id)` | `POST /posts/{id}/retract` | — | `RetractResult` |
| `posts` | `revise(post_id, *, channels)` | `POST /posts/{id}/revise` | JSON `RevisePostRequest` | `ReviseResult` |
| `posts` | `metrics(post_id)` | `GET /posts/{id}/metrics` | — | `PostMetrics` |
| `posts.comments` | `list(post_id, *, channel_id, cursor=...)` | `GET /posts/{id}/comments` | `channelId: str` (req), `cursor: str` | `SyncCursorPage[Comment]` / `AsyncPaginator[Comment]` |
| `posts.comments` | `reply(post_id, comment_id, *, channel_id, text)` | `POST /posts/{id}/comments/{commentId}/replies` | JSON `{channelId, text}` | `CommentReply` |
| `media` | `list(*, cursor=..., limit=...)` | `GET /media` | `cursor: str`, `limit` | `SyncCursorPage[MediaItem]` / `AsyncPaginator[MediaItem]` |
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
| `webhooks` | `deliveries(webhook_id, *, cursor=..., limit=...)` | `GET /webhooks/{id}/deliveries` | `cursor: str`, `limit` | `SyncCursorPage[WebhookDelivery]` / `AsyncPaginator[WebhookDelivery]` |
| `webhooks` | `roll_secret(webhook_id)` | `POST /webhooks/{id}/roll-secret` | — | `IssuedWebhookEndpoint` |
| `webhooks` | `test(webhook_id)` | `POST /webhooks/{id}/test` | — | `WebhookTestResult` |
| `webhooks` | `unwrap(payload, headers, *, secret, tolerance_seconds=300)` | *(Helper — sync on both clients)* | Constant-time HMAC verification | `WebhookEvent` |

**Per-request keyword overrides on EVERY resource method:**
- Read (`GET`) & `DELETE`: `extra_headers: Headers | None = None`, `extra_query: Query | None = None`, `timeout: Timeout | NotGiven = NOT_GIVEN`, `max_retries: int | NotGiven = NOT_GIVEN`.
- Write (`POST` / `PUT`): all of the above **plus** `idempotency_key: str | NotGiven = NOT_GIVEN`.
- Low-level escape hatches (`client.get`, `client.post`, `client.put`, `client.delete`, `client.request`) accept all overrides.

---

## 6. Locked Cross-Module Interface Contracts (Parallel Dispatch Safety)

All parallel workers MUST adhere strictly to these signatures and import boundaries:

### 6.1 Import Acyclicity Rule
- `bulkit._types` imports ONLY stdlib + `httpx` + `typing_extensions`.
- `bulkit.types.*` imports ONLY from `bulkit._types`, `pydantic`, `typing`, `typing_extensions` — **NEVER** from `_exceptions`, `_base_client`, `client`, or `bulkit` (`__init__`).
- `bulkit.resources.*` types `self._client` against `SyncAPIClient` / `AsyncAPIClient` from `bulkit._base_client` — **NEVER** against `bulkit.client.Bulkit` / `AsyncBulkit`.

### 6.2 `bulkit._types` (Pre-bootstrapped before Gate 2)
Exports:
- `NotGiven`, `NOT_GIVEN`, `Omit`, `OMIT`, `NotGivenOr` (`Union[T, NotGiven]`)
- `Headers = Mapping[str, str]`
- `QueryValue = Union[str, int, float, bool, None, NotGiven]`
- `Query = Mapping[str, Union[QueryValue, Sequence[QueryValue]]]`
- `Timeout = Union[float, httpx.Timeout]`
- `FileContent = Union[bytes, BinaryIO, Path, str]`
- `FileTuple = tuple[str, Union[bytes, BinaryIO], str]`
- `FileTypes = Union[FileContent, FileTuple]`
- `HTTPMethod = Literal["GET", "POST", "PUT", "DELETE"]`
- `RequestOptions` (`TypedDict(total=False)`): `extra_headers: Headers | None`, `extra_query: Query | None`, `timeout: Timeout | NotGiven`, `max_retries: int | NotGiven`, `idempotency_key: str | NotGiven`

### 6.3 `bulkit.types._base`, `bulkit.types._errors`, `bulkit.types.post`, `bulkit.types.webhook` (Owned by Dispatch B)
- `bulkit.types._base`: `BulkitModel` (`ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")`).
- `bulkit.types._errors`:
  - `ApiErrorCode` (`Union[Literal[<all 83 codes>], str]`)
  - `FieldError(BulkitModel)` (`field: str`, `message: str`)
  - `ErrorDetail(BulkitModel)` (`code: ApiErrorCode`, `message: str`, `field: str | None = None`, `details: list[FieldError] | None = None`, `request_id: str | None = None`)
- `bulkit.types.post`:
  - Request `TypedDict`s (using `NotRequired`): `MediaUserTagParam`, `CreatePostBlockParam`, `CreatePostChannelParam`, `RevisePostBlockParam`, `RevisePostChannelParam`
  - Serialization helpers:
    - `serialize_create_post_body(*, intent: PostIntent, channels: Sequence[CreatePostChannelParam], scheduled_at: NotGivenOr[str] = NOT_GIVEN, tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN) -> dict[str, Any]`
    - `serialize_revise_post_body(*, channels: Sequence[RevisePostChannelParam]) -> dict[str, Any]`
- `bulkit.types.webhook`:
  - 4 concrete models:
    - `WebhookPostEvent(BulkitModel)`: `id: str`, `type: Literal["post.published", "post.failed", "post.partially_failed"]`, `created_at: str`, `data: WebhookPostData`
    - `WebhookChannelNeedsReconnectEvent(BulkitModel)`: `id: str`, `type: Literal["channel.needs_reconnect"]`, `created_at: str`, `data: WebhookChannelData`
    - `WebhookTestEvent(BulkitModel)`: `id: str`, `type: Literal["webhook.test"]`, `created_at: str`, `data: Any`
    - `UnknownWebhookEvent(BulkitModel)`: `id: str`, `type: str`, `created_at: str`, `data: Any`
  - `WebhookEvent = Annotated[Union[Annotated[WebhookPostEvent, Tag("post")], Annotated[WebhookChannelNeedsReconnectEvent, Tag("channel")], Annotated[WebhookTestEvent, Tag("test")], Annotated[UnknownWebhookEvent, Tag("unknown")]], Discriminator(_webhook_event_discriminator)]`
  - `WEBHOOK_EVENT_ADAPTER: TypeAdapter[WebhookEvent]`

### 6.4 `bulkit._base_client`, `bulkit._resource`, `bulkit._response`, `bulkit._pagination` (Owned by Dispatch A)
- `bulkit._base_client`:
  - `encode_path_param(value: str, name: str = "param") -> str`
  - `encode_query(query: Query | None, extra_query: Query | None = None) -> list[tuple[str, str]]`
  - `SyncAPIClient`:
    - `_request(self, method: HTTPMethod, path: str, *, cast_to: type[T] | TypeAdapter[T] | None, query: Query | None = None, json_body: object | None = None, files: Mapping[str, tuple[str, bytes, str]] | None = None, options: RequestOptions | None = None) -> APIResponse[T]` (overloaded so `cast_to=type(None)` returns `APIResponse[None]`, `cast_to=type[T] | TypeAdapter[T]` returns `APIResponse[T]`, `cast_to=None` returns `APIResponse[Any]`)
    - `_get_api_list(self, path: str, *, item_type: type[T], query: Query | None = None, options: RequestOptions | None = None) -> SyncCursorPage[T]`
    - `_get_api_list_raw(self, path: str, *, item_type: type[T], query: Query | None = None, options: RequestOptions | None = None) -> APIResponse[SyncCursorPage[T]]`
    - `_send_external_put(self, url: str, *, content: bytes, timeout: Timeout | NotGiven = NOT_GIVEN) -> httpx.Response`
    - Public low-level escape hatches: `get`, `post`, `put`, `delete`, `request`
  - `AsyncAPIClient`: exact async mirror (`async def _request`, `_get_api_list` returning `AsyncPaginator[T]`, `async def _get_api_list_raw` returning `APIResponse[AsyncCursorPage[T]]`, `async def _send_external_put`, public async `get`/`post`/`put`/`delete`/`request`).
- `bulkit._resource`:
  - `SyncAPIResource`: `__init__(self, client: SyncAPIClient) -> None` setting `self._client = client`
  - `AsyncAPIResource`: `__init__(self, client: AsyncAPIClient) -> None` setting `self._client = client`
- `bulkit._response`:
  - `RateLimitInfo` (`limit: int | None`, `remaining: int | None`, `reset: float | None`)
  - `APIResponse[T]` (`.http_response`, `.status_code`, `.headers`, `.request_id`, `.rate_limit`, `.parse() -> T`, `.data -> T`)
- **Raw-response implementation pattern (Dispatch C & D):**
  - Each resource `Foo(SyncAPIResource)` has a companion `FooWithRawResponse` (`__init__(self, resource: Foo) -> None` with `self._resource = resource` and `self._client = resource._client`).
  - `FooWithRawResponse.<method>(...) -> APIResponse[T]` calls `self._client._request(...)` (or `_get_api_list_raw(...)`).
  - `Foo.<method>(...) -> T` delegates directly to `self._with_raw_response.<method>(...).parse()` (and `AsyncFoo.<method>` awaits `(await self._with_raw_response.<method>(...)).parse()`, while paginated `AsyncFoo.list(...)` returns `self._client._get_api_list(...)` -> `AsyncPaginator[T]`).
  - Zero code duplication, 100% `mypy --strict` and `pyright` fidelity, and exact IDE autocomplete on both `client.<resource>.<method>` and `client.with_raw_response.<resource>.<method>`.
