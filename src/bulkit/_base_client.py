from __future__ import annotations

import asyncio
import json
import os
import random
import re
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Generic, TypeVar, cast, overload
from urllib.parse import quote

import httpx
from pydantic import BaseModel, TypeAdapter, ValidationError
from typing_extensions import Self, TypeAlias

from bulkit._constants import (
    API_PREFIX,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    INITIAL_RETRY_DELAY,
    MAX_IDEMPOTENCY_KEY_LENGTH,
    MAX_RETRY_AFTER,
    MAX_RETRY_DELAY,
)
from bulkit._exceptions import (
    APIConnectionError,
    APIConnectionTimeoutError,
    APIError,
    APIResponseValidationError,
    BulkitError,
    RateLimitError,
)
from bulkit._pagination import (
    AsyncCursorPage,
    AsyncPaginator,
    SyncCursorPage,
    build_async_cursor_page,
    build_sync_cursor_page,
)
from bulkit._response import APIResponse
from bulkit._types import (
    NOT_GIVEN,
    Headers,
    HTTPMethod,
    NotGiven,
    NotGivenOr,
    Query,
    RequestOptions,
    Timeout,
)
from bulkit._version import __version__

__all__ = [
    "AsyncAPIClient",
    "SyncAPIClient",
    "encode_path_param",
    "encode_query",
    "strip_not_given",
]

T = TypeVar("T")
_HttpxClientT = TypeVar("_HttpxClientT", httpx.Client, httpx.AsyncClient)

_WRITE_METHODS = frozenset({"POST", "PUT"})
_READ_METHODS = frozenset({"GET", "DELETE"})
_ALWAYS_RETRY_STATUSES = frozenset({408, 429, 502, 503, 504})

FilesParam: TypeAlias = Mapping[str, tuple[str, bytes, str]]


# ---------------------------------------------------------------------------
# Encoding helpers
# ---------------------------------------------------------------------------


def encode_path_param(value: str, name: str = "param") -> str:
    """Percent-encode a single path segment; ``/`` becomes ``%2F``. Rejects empty strings."""
    if value == "":
        raise ValueError(f"Path parameter '{name}' must not be empty.")
    return quote(value, safe="")


def _encode_query_value(value: object) -> str:
    # bool before int: bool is a subclass of int.
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def encode_query(query: Query | None, extra_query: Query | None = None) -> list[tuple[str, str]]:
    """Flatten query params into ordered pairs.

    ``extra_query`` overrides ``query`` key-by-key. ``None``/``NOT_GIVEN`` values are skipped,
    sequences expand into repeated keys, and booleans serialize as ``"true"``/``"false"``.
    """
    merged: dict[str, object] = {}
    if query:
        merged.update(query)
    if extra_query:
        merged.update(extra_query)

    pairs: list[tuple[str, str]] = []
    for key, value in merged.items():
        if value is None or isinstance(value, NotGiven):
            continue
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            for item in cast("Sequence[object]", value):
                if item is None or isinstance(item, NotGiven):
                    continue
                pairs.append((key, _encode_query_value(item)))
        else:
            pairs.append((key, _encode_query_value(value)))
    return pairs


def strip_not_given(obj: Any) -> Any:
    """Recursively drop ``NOT_GIVEN`` from dicts and lists, keeping key order and explicit ``None``."""
    if isinstance(obj, Mapping):
        mapping = cast("Mapping[object, object]", obj)
        return {k: strip_not_given(v) for k, v in mapping.items() if not isinstance(v, NotGiven)}
    if isinstance(obj, (list, tuple)):
        seq = cast("Sequence[object]", obj)
        return [strip_not_given(v) for v in seq if not isinstance(v, NotGiven)]
    return obj


def _serialize_json_body(json_body: object | None) -> bytes | None:
    if json_body is None or isinstance(json_body, NotGiven):
        return None
    cleaned = strip_not_given(json_body)
    return json.dumps(
        cleaned,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


# ---------------------------------------------------------------------------
# Response decoding
# ---------------------------------------------------------------------------


def _decode_error_body(response: httpx.Response) -> Any:
    if not response.content:
        return None
    try:
        return json.loads(response.content)
    except ValueError:
        return response.text


def _decode_success_body(response: httpx.Response) -> Any:
    if response.status_code == 204 or not response.content:
        return None
    content_type = response.headers.get("content-type", "")
    if "json" not in content_type.lower():
        return response.text
    try:
        return json.loads(response.content)
    except ValueError as exc:
        raise APIResponseValidationError(
            "The API returned a response that is not valid JSON.",
            http_response=response,
            cause=exc,
        ) from exc


def _validate(value: Any, cast_to: type[T] | TypeAdapter[T]) -> T:
    if isinstance(cast_to, TypeAdapter):
        adapter: TypeAdapter[T] = cast_to
        return adapter.validate_python(value)
    if issubclass(cast_to, BaseModel):
        return cast(T, cast_to.model_validate(value))
    return TypeAdapter(cast_to).validate_python(value)


def _parse_response(response: httpx.Response, cast_to: type[T] | TypeAdapter[T] | None) -> Any:
    if cast_to is type(None):
        return None
    decoded = _decode_success_body(response)
    if cast_to is None:
        return decoded
    if decoded is None:
        raise APIResponseValidationError(
            "Expected a JSON response body, got an empty response.",
            http_response=response,
        )
    try:
        return _validate(decoded, cast_to)
    except ValidationError as exc:
        raise APIResponseValidationError(
            "Data returned by the API is invalid for the expected schema.",
            http_response=response,
            cause=exc,
        ) from exc


def _item_parser(item_type: type[T]) -> Callable[[Any], T]:
    if issubclass(item_type, BaseModel):
        model = item_type

        def parse_model(item: Any) -> T:
            return cast(T, model.model_validate(item))

        return parse_model
    adapter = TypeAdapter(item_type)
    return adapter.validate_python


# ---------------------------------------------------------------------------
# Shared client machinery
# ---------------------------------------------------------------------------


_API_KEY_RE = re.compile(r"[\x21-\x7e]+")


def _resolve_api_key(api_key: str | None) -> str:
    resolved = api_key if api_key is not None else os.environ.get("BULKIT_API_KEY")
    resolved = resolved.strip() if resolved is not None else ""
    if not resolved:
        raise BulkitError(
            "Missing API key. Pass `api_key` or set the BULKIT_API_KEY environment variable."
        )
    if not _API_KEY_RE.fullmatch(resolved):
        # Never echo the key itself: it may be a real credential with a stray character.
        raise BulkitError("API key contains invalid characters.")
    return resolved


def _resolve_base_url(base_url: str | None) -> str:
    resolved = base_url.strip() if base_url is not None else ""
    if not resolved:
        env = os.environ.get("BULKIT_BASE_URL")
        resolved = env.strip() if env is not None else ""
    if not resolved:
        resolved = DEFAULT_BASE_URL
    return resolved.rstrip("/")


def _find_header(headers: Headers | None, name: str) -> str | None:
    if not headers:
        return None
    lowered = name.lower()
    for key, value in headers.items():
        if key.lower() == lowered:
            return value
    return None


def _should_retry(error: APIError, method: str) -> bool:
    """What is worth retrying, per the API's contract.

    - 408/429/502/503/504: transient on any method.
    - 409 only for ``request_in_progress``.
    - 500 only on reads: a write's idempotency key is kept on a 500, so a retry would replay it.
    - 402 ``quota_exceeded`` and every other 4xx: retrying can never succeed.
    """
    status = error.status_code
    if status in _ALWAYS_RETRY_STATUSES:
        return True
    if status == 409:
        return error.code == "request_in_progress"
    if status == 500:
        return method in _READ_METHODS
    return False


def _retry_delay(attempt: int, error: BulkitError | None) -> float:
    if isinstance(error, RateLimitError):
        retry_after = error.retry_after
        if retry_after is not None:
            return min(retry_after, MAX_RETRY_AFTER)
    backoff = min(INITIAL_RETRY_DELAY * (2.0**attempt), MAX_RETRY_DELAY)
    # Jitter between 75% and 100% so clients do not retry in lockstep.
    return backoff * random.uniform(0.75, 1.0)


def _build_options(
    *,
    extra_headers: Headers | None,
    extra_query: Query | None,
    timeout: NotGivenOr[Timeout],
    max_retries: NotGivenOr[int],
    idempotency_key: NotGivenOr[str],
) -> RequestOptions:
    options: RequestOptions = {}
    if extra_headers is not None:
        options["extra_headers"] = extra_headers
    if extra_query is not None:
        options["extra_query"] = extra_query
    if not isinstance(timeout, NotGiven):
        options["timeout"] = timeout
    if not isinstance(max_retries, NotGiven):
        options["max_retries"] = max_retries
    if not isinstance(idempotency_key, NotGiven):
        options["idempotency_key"] = idempotency_key
    return options


def _next_page_options(options: RequestOptions | None) -> RequestOptions | None:
    """Drop any ``cursor`` from ``extra_query`` so it cannot pin every page to the same cursor."""
    if not options:
        return options
    extra_query = options.get("extra_query")
    if not extra_query or "cursor" not in extra_query:
        return options
    copied: RequestOptions = {**options}
    copied["extra_query"] = {k: v for k, v in extra_query.items() if k != "cursor"}
    return copied


class _BaseClient(Generic[_HttpxClientT]):
    _client: _HttpxClientT
    _owns_client: bool

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str | None,
        timeout: Timeout,
        max_retries: int,
        default_headers: Mapping[str, str] | None,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be >= 0.")
        self._api_key = _resolve_api_key(api_key)
        self._base_url = _resolve_base_url(base_url)
        self._timeout: Timeout = timeout
        self._max_retries = max_retries
        self._default_headers: dict[str, str] = dict(default_headers) if default_headers else {}

    @property
    def is_test_mode(self) -> bool:
        return self._api_key.startswith("bk_test_")

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def timeout(self) -> Timeout:
        return self._timeout

    @property
    def max_retries(self) -> int:
        return self._max_retries

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(base_url={self._base_url!r}, "
            f"is_test_mode={self.is_test_mode!r}, timeout={self._timeout!r}, "
            f"max_retries={self._max_retries!r})"
        )

    # -- request preparation -------------------------------------------------

    def _build_url(self, path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        return f"{self._base_url}{API_PREFIX}{path}"

    def _resolve_timeout(self, options: RequestOptions) -> Timeout:
        timeout = options.get("timeout", NOT_GIVEN)
        return self._timeout if isinstance(timeout, NotGiven) else timeout

    def _resolve_max_retries(self, options: RequestOptions) -> int:
        max_retries = options.get("max_retries", NOT_GIVEN)
        return self._max_retries if isinstance(max_retries, NotGiven) else max(0, max_retries)

    def _resolve_idempotency_key(self, method: str, options: RequestOptions) -> str | None:
        if method not in _WRITE_METHODS:
            return None
        explicit = options.get("idempotency_key", NOT_GIVEN)
        key: str | None
        if isinstance(explicit, str):
            key = explicit
        else:
            key = _find_header(options.get("extra_headers"), "Idempotency-Key")
        if key is None:
            key = str(uuid.uuid4())
        elif not key:
            raise ValueError("idempotency_key must not be empty.")
        if len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
            raise ValueError(
                f"idempotency_key must be at most {MAX_IDEMPOTENCY_KEY_LENGTH} characters "
                f"(got {len(key)})."
            )
        return key

    def _build_headers(
        self,
        *,
        method: str,
        options: RequestOptions,
        has_json_body: bool,
        has_files: bool,
        idempotency_key: str | None,
    ) -> httpx.Headers:
        headers = httpx.Headers(
            {"Accept": "application/json", "User-Agent": f"bulkit-python/{__version__}"}
        )
        headers.update(self._default_headers)
        extra_headers = options.get("extra_headers")
        if extra_headers:
            headers.update(extra_headers)
        if has_json_body:
            headers["Content-Type"] = "application/json"
        elif has_files and "content-type" in headers:
            # Let httpx set multipart/form-data with its boundary.
            del headers["content-type"]
        if idempotency_key is not None and method in _WRITE_METHODS:
            headers["Idempotency-Key"] = idempotency_key
        elif "idempotency-key" in headers:
            del headers["idempotency-key"]
        # Always last, so it overrides any caller-supplied authorization header in any casing.
        headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _build_request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        query: Query | None,
        body_bytes: bytes | None,
        files: FilesParam | None,
        options: RequestOptions,
        idempotency_key: str | None,
    ) -> httpx.Request:
        headers = self._build_headers(
            method=method,
            options=options,
            has_json_body=body_bytes is not None,
            has_files=bool(files),
            idempotency_key=idempotency_key,
        )
        params = encode_query(query, options.get("extra_query"))
        try:
            return self._client.build_request(
                method,
                self._build_url(path),
                params=tuple(params),
                headers=headers,
                content=body_bytes,
                files=dict(files) if files else None,
                timeout=self._resolve_timeout(options),
            )
        except httpx.InvalidURL as exc:
            raise BulkitError(f"Invalid request URL: {exc}") from exc

    def _external_put_request(
        self, url: str, content: bytes, timeout: NotGivenOr[Timeout]
    ) -> httpx.Request:
        resolved = self._timeout if isinstance(timeout, NotGiven) else timeout
        try:
            return httpx.Request(
                "PUT",
                url,
                content=content,
                extensions={"timeout": httpx.Timeout(resolved).as_dict()},
            )
        except httpx.InvalidURL as exc:
            raise BulkitError(f"Invalid upload URL: {exc}") from exc


def _map_transport_error(exc: httpx.TransportError) -> BulkitError:
    if isinstance(exc, httpx.TimeoutException):
        return APIConnectionTimeoutError(cause=exc)
    if isinstance(exc, httpx.UnsupportedProtocol):
        return BulkitError(f"Unsupported protocol in request URL: {exc}")
    return APIConnectionError(cause=exc)


# ---------------------------------------------------------------------------
# Sync client
# ---------------------------------------------------------------------------


class SyncAPIClient(_BaseClient[httpx.Client]):
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        if http_client is not None:
            self._client = http_client
            self._owns_client = False
        else:
            self._client = httpx.Client(timeout=timeout)
            self._owns_client = True

    # -- lifecycle -----------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client, unless it was supplied by the caller."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def _sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    # -- core request --------------------------------------------------------

    def _send_with_retries(
        self,
        method: HTTPMethod,
        path: str,
        *,
        query: Query | None,
        json_body: object | None,
        files: FilesParam | None,
        options: RequestOptions | None,
    ) -> httpx.Response:
        opts: RequestOptions = options or {}
        idempotency_key = self._resolve_idempotency_key(method, opts)
        body_bytes = _serialize_json_body(json_body)
        max_retries = self._resolve_max_retries(opts)

        attempt = 0
        while True:
            request = self._build_request(
                method,
                path,
                query=query,
                body_bytes=body_bytes,
                files=files,
                options=opts,
                idempotency_key=idempotency_key,
            )
            try:
                response = self._client.send(request)
            except httpx.TransportError as exc:
                error = _map_transport_error(exc)
                if attempt < max_retries and isinstance(error, APIConnectionError):
                    self._sleep(_retry_delay(attempt, error))
                    attempt += 1
                    continue
                raise error from exc

            if response.is_success:
                return response

            api_error = APIError.from_response(response, _decode_error_body(response))
            if attempt < max_retries and _should_retry(api_error, method):
                response.close()
                self._sleep(_retry_delay(attempt, api_error))
                attempt += 1
                continue
            raise api_error

    @overload
    def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[None],
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[None]: ...

    @overload
    def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[T] | TypeAdapter[T],
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[T]: ...

    @overload
    def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: None,
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[Any]: ...

    def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[T] | TypeAdapter[T] | None,
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[Any]:
        response = self._send_with_retries(
            method, path, query=query, json_body=json_body, files=files, options=options
        )
        return APIResponse(response, lambda: _parse_response(response, cast_to))

    # -- pagination ----------------------------------------------------------

    def _get_api_list(
        self,
        path: str,
        *,
        item_type: type[T],
        query: Query | None = None,
        options: RequestOptions | None = None,
    ) -> SyncCursorPage[T]:
        return self._get_api_list_raw(
            path, item_type=item_type, query=query, options=options
        ).parse()

    def _get_api_list_raw(
        self,
        path: str,
        *,
        item_type: type[T],
        query: Query | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[SyncCursorPage[T]]:
        parse_item = _item_parser(item_type)

        def fetch_page(cursor: str) -> SyncCursorPage[T]:
            next_query: dict[str, Any] = {**(query or {}), "cursor": cursor}
            return self._get_api_list(
                path, item_type=item_type, query=next_query, options=_next_page_options(options)
            )

        response = self._send_with_retries(
            "GET", path, query=query, json_body=None, files=None, options=options
        )

        def parse() -> SyncCursorPage[T]:
            body = _decode_success_body(response)
            try:
                return build_sync_cursor_page(
                    body, http_response=response, parse_item=parse_item, fetch_page=fetch_page
                )
            except ValidationError as exc:
                raise APIResponseValidationError(
                    "Data returned by the API is invalid for the expected schema.",
                    http_response=response,
                    cause=exc,
                ) from exc

        return APIResponse(response, parse)

    # -- external uploads ----------------------------------------------------

    def _send_external_put(
        self, url: str, *, content: bytes, timeout: NotGivenOr[Timeout] = NOT_GIVEN
    ) -> httpx.Response:
        """PUT raw bytes to a presigned URL with zero SDK/auth headers.

        Sent through the configured ``httpx.Client`` so injected transports, proxies and TLS
        settings still apply, but bypassing ``build_request`` so no client default headers
        or auth are merged in.
        """
        request = self._external_put_request(url, content, timeout)
        try:
            return self._client.send(request, auth=None)
        except httpx.TransportError as exc:
            raise _map_transport_error(exc) from exc

    # -- low-level escape hatches --------------------------------------------

    def request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        """Send a request to any ``/public/v1`` path and return the decoded JSON (or text)."""
        options = _build_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        return self._request(
            method, path, cast_to=None, query=query, json_body=body, options=options
        ).parse()

    def get(
        self,
        path: str,
        *,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> Any:
        return self.request(
            "GET",
            path,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )

    def post(
        self,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        return self.request(
            "POST",
            path,
            body=body,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )

    def put(
        self,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        return self.request(
            "PUT",
            path,
            body=body,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )

    def delete(
        self,
        path: str,
        *,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> Any:
        return self.request(
            "DELETE",
            path,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )


# ---------------------------------------------------------------------------
# Async client
# ---------------------------------------------------------------------------


class AsyncAPIClient(_BaseClient[httpx.AsyncClient]):
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        if http_client is not None:
            self._client = http_client
            self._owns_client = False
        else:
            self._client = httpx.AsyncClient(timeout=timeout)
            self._owns_client = True

    # -- lifecycle -----------------------------------------------------------

    async def aclose(self) -> None:
        """Close the underlying HTTP client, unless it was supplied by the caller."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        await self.aclose()

    async def _asleep(self, seconds: float) -> None:
        await asyncio.sleep(seconds)

    # -- core request --------------------------------------------------------

    async def _send_with_retries(
        self,
        method: HTTPMethod,
        path: str,
        *,
        query: Query | None,
        json_body: object | None,
        files: FilesParam | None,
        options: RequestOptions | None,
    ) -> httpx.Response:
        opts: RequestOptions = options or {}
        idempotency_key = self._resolve_idempotency_key(method, opts)
        body_bytes = _serialize_json_body(json_body)
        max_retries = self._resolve_max_retries(opts)

        attempt = 0
        while True:
            request = self._build_request(
                method,
                path,
                query=query,
                body_bytes=body_bytes,
                files=files,
                options=opts,
                idempotency_key=idempotency_key,
            )
            try:
                response = await self._client.send(request)
            except httpx.TransportError as exc:
                error = _map_transport_error(exc)
                if attempt < max_retries and isinstance(error, APIConnectionError):
                    await self._asleep(_retry_delay(attempt, error))
                    attempt += 1
                    continue
                raise error from exc

            if response.is_success:
                return response

            api_error = APIError.from_response(response, _decode_error_body(response))
            if attempt < max_retries and _should_retry(api_error, method):
                await response.aclose()
                await self._asleep(_retry_delay(attempt, api_error))
                attempt += 1
                continue
            raise api_error

    @overload
    async def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[None],
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[None]: ...

    @overload
    async def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[T] | TypeAdapter[T],
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[T]: ...

    @overload
    async def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: None,
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[Any]: ...

    async def _request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        cast_to: type[T] | TypeAdapter[T] | None,
        query: Query | None = None,
        json_body: object | None = None,
        files: FilesParam | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[Any]:
        response = await self._send_with_retries(
            method, path, query=query, json_body=json_body, files=files, options=options
        )
        return APIResponse(response, lambda: _parse_response(response, cast_to))

    # -- pagination ----------------------------------------------------------

    def _get_api_list(
        self,
        path: str,
        *,
        item_type: type[T],
        query: Query | None = None,
        options: RequestOptions | None = None,
    ) -> AsyncPaginator[T]:
        async def fetch_first_page() -> AsyncCursorPage[T]:
            raw = await self._get_api_list_raw(
                path, item_type=item_type, query=query, options=options
            )
            return raw.parse()

        return AsyncPaginator(fetch_first_page)

    async def _get_api_list_raw(
        self,
        path: str,
        *,
        item_type: type[T],
        query: Query | None = None,
        options: RequestOptions | None = None,
    ) -> APIResponse[AsyncCursorPage[T]]:
        parse_item = _item_parser(item_type)

        async def fetch_page(cursor: str) -> AsyncCursorPage[T]:
            next_query: dict[str, Any] = {**(query or {}), "cursor": cursor}
            raw = await self._get_api_list_raw(
                path, item_type=item_type, query=next_query, options=_next_page_options(options)
            )
            return raw.parse()

        response = await self._send_with_retries(
            "GET", path, query=query, json_body=None, files=None, options=options
        )

        def parse() -> AsyncCursorPage[T]:
            body = _decode_success_body(response)
            try:
                return build_async_cursor_page(
                    body, http_response=response, parse_item=parse_item, fetch_page=fetch_page
                )
            except ValidationError as exc:
                raise APIResponseValidationError(
                    "Data returned by the API is invalid for the expected schema.",
                    http_response=response,
                    cause=exc,
                ) from exc

        return APIResponse(response, parse)

    # -- external uploads ----------------------------------------------------

    async def _send_external_put(
        self, url: str, *, content: bytes, timeout: NotGivenOr[Timeout] = NOT_GIVEN
    ) -> httpx.Response:
        """PUT raw bytes to a presigned URL with zero SDK/auth headers.

        Sent through the configured ``httpx.AsyncClient`` so injected transports, proxies and
        TLS settings still apply, but bypassing ``build_request`` so no client default headers
        or auth are merged in.
        """
        request = self._external_put_request(url, content, timeout)
        try:
            return await self._client.send(request, auth=None)
        except httpx.TransportError as exc:
            raise _map_transport_error(exc) from exc

    # -- low-level escape hatches --------------------------------------------

    async def request(
        self,
        method: HTTPMethod,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        """Send a request to any ``/public/v1`` path and return the decoded JSON (or text)."""
        options = _build_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        raw = await self._request(
            method, path, cast_to=None, query=query, json_body=body, options=options
        )
        return raw.parse()

    async def get(
        self,
        path: str,
        *,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> Any:
        return await self.request(
            "GET",
            path,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )

    async def post(
        self,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        return await self.request(
            "POST",
            path,
            body=body,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )

    async def put(
        self,
        path: str,
        *,
        body: object | None = None,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> Any:
        return await self.request(
            "PUT",
            path,
            body=body,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )

    async def delete(
        self,
        path: str,
        *,
        query: Query | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> Any:
        return await self.request(
            "DELETE",
            path,
            query=query,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )
