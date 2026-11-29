from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, cast

import httpx
from pydantic import ValidationError

from bulkit.types._errors import ApiErrorCode, ErrorDetail, FieldError

__all__ = [
    "APIConnectionError",
    "APIConnectionTimeoutError",
    "APIError",
    "APIResponseValidationError",
    "APIUserAbortError",
    "AuthenticationError",
    "BadRequestError",
    "BulkitError",
    "ConflictError",
    "InternalServerError",
    "NotFoundError",
    "PayloadTooLargeError",
    "PermissionDeniedError",
    "QuotaExceededError",
    "RateLimitError",
    "UnprocessableEntityError",
    "UnsupportedMediaTypeError",
    "WebhookVerificationError",
]


class BulkitError(Exception):
    """Base class for every error this SDK raises. ``except BulkitError`` catches them all."""


class APIError(BulkitError):
    """The API answered with a non-2xx status.

    Branch on ``code`` (stable within v1) rather than ``message`` (prose, may change).
    New codes can appear at any time, so always keep a fallback branch.
    """

    status_code: int
    code: ApiErrorCode | None
    message: str
    field: str | None
    details: list[FieldError] | None
    request_id: str | None
    headers: httpx.Headers
    body: Any
    error: ErrorDetail | None

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        headers: httpx.Headers,
        body: Any = None,
        error: ErrorDetail | None = None,
        code: ApiErrorCode | None = None,
        field: str | None = None,
        details: list[FieldError] | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.headers = headers
        self.body = body
        self.error = error
        self.code = code
        self.field = field
        self.details = details
        self.request_id = request_id

    @classmethod
    def from_response(cls, response: httpx.Response, body: Any) -> APIError:
        """Build the status-specific subclass from an error response and its decoded body."""
        status = response.status_code
        headers = response.headers
        raw: object = None
        if isinstance(body, Mapping):
            body_map = cast("Mapping[str, Any]", body)
            raw = body_map.get("error")

        error: ErrorDetail | None = None
        code: ApiErrorCode | None = None
        message: str | None = None
        field: str | None = None
        details: list[FieldError] | None = None
        request_id: str | None = None

        if isinstance(raw, Mapping):
            raw_map = cast("Mapping[str, Any]", raw)
            try:
                error = ErrorDetail.model_validate(raw_map)
            except ValidationError:
                error = None
            if error is not None:
                code = error.code
                message = error.message
                field = error.field
                details = error.details
                request_id = error.request_id
            else:
                code = _str_or_none(raw_map.get("code"))
                message = _str_or_none(raw_map.get("message"))
                field = _str_or_none(raw_map.get("field"))
                request_id = _str_or_none(raw_map.get("requestId"))
                details = _parse_details(raw_map.get("details"))

        if not message:
            message = f"Request failed with status {status}"
        if request_id is None:
            request_id = headers.get("x-request-id")

        error_cls = _error_class_for(status)
        return error_cls(
            message,
            status_code=status,
            headers=headers,
            body=body,
            error=error,
            code=code,
            field=field,
            details=details,
            request_id=request_id,
        )

    def __str__(self) -> str:
        parts = [f"Error code: {self.status_code}"]
        if self.code is not None:
            parts.append(f"[{self.code}]")
        text = " ".join(parts) + f" - {self.message}"
        if self.request_id is not None:
            text += f" (request_id: {self.request_id})"
        return text

    def __repr__(self) -> str:
        # Never include headers or body: they may echo credentials.
        return (
            f"{type(self).__name__}(status_code={self.status_code!r}, code={self.code!r}, "
            f"message={self.message!r}, request_id={self.request_id!r})"
        )


class BadRequestError(APIError):
    """400 — the request was malformed or failed schema validation."""


class AuthenticationError(APIError):
    """401 — the API key is missing, malformed, revoked or unknown."""


class QuotaExceededError(APIError):
    """402 — the plan's allowance for this period is spent. Never retried."""


class PermissionDeniedError(APIError):
    """403 — the key lacks the scope for this call."""


class NotFoundError(APIError):
    """404 — the resource does not exist in this workspace."""


class ConflictError(APIError):
    """409 — the resource state forbids this, or a same-key request is still running."""


class PayloadTooLargeError(APIError):
    """413 — the request body or uploaded file is too large."""


class UnsupportedMediaTypeError(APIError):
    """415 — the uploaded file's type is not accepted."""


class UnprocessableEntityError(APIError):
    """422 — well-formed but refused (e.g. a platform rule or reused idempotency key)."""


class RateLimitError(APIError):
    """429 — too many requests. Retried automatically, honouring ``Retry-After``."""

    @property
    def retry_after(self) -> float | None:
        """Seconds the API asked us to wait before retrying, if it said."""
        raw = self.headers.get("retry-after")
        if raw is None:
            return None
        try:
            value = float(raw)
        except ValueError:
            return None
        if math.isfinite(value) and value >= 0:
            return value
        return None


class InternalServerError(APIError):
    """5xx — a fault on Bulkit's side or an unreachable dependency."""


class APIConnectionError(BulkitError):
    """The request never got an HTTP response (DNS, TLS, connection reset, ...)."""

    cause: BaseException | None

    def __init__(
        self, message: str = "Connection error.", *, cause: BaseException | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.cause = cause
        if cause is not None:
            self.__cause__ = cause


class APIConnectionTimeoutError(APIConnectionError):
    """The request exceeded the configured ``timeout``."""

    def __init__(
        self, message: str = "Request timed out.", *, cause: BaseException | None = None
    ) -> None:
        super().__init__(message, cause=cause)


class APIUserAbortError(BulkitError):
    """The caller aborted the request."""

    def __init__(self, message: str = "Request was aborted.") -> None:
        super().__init__(message)
        self.message = message


class APIResponseValidationError(BulkitError):
    """A 2xx response body could not be decoded or did not match the expected schema."""

    http_response: httpx.Response
    cause: Exception | None

    def __init__(
        self,
        message: str = "Data returned by the API is invalid for the expected schema.",
        *,
        http_response: httpx.Response,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.http_response = http_response
        self.cause = cause
        if cause is not None:
            self.__cause__ = cause

    @property
    def status_code(self) -> int:
        return self.http_response.status_code

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status_code={self.status_code!r}, message={self.message!r})"


class WebhookVerificationError(BulkitError):
    """A webhook delivery failed signature or timestamp verification. Respond 400 and drop it."""


_STATUS_MAP: dict[int, type[APIError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    402: QuotaExceededError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    413: PayloadTooLargeError,
    415: UnsupportedMediaTypeError,
    422: UnprocessableEntityError,
    429: RateLimitError,
}


def _error_class_for(status: int) -> type[APIError]:
    mapped = _STATUS_MAP.get(status)
    if mapped is not None:
        return mapped
    return InternalServerError if status >= 500 else APIError


def _str_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _parse_details(value: object) -> list[FieldError] | None:
    if not isinstance(value, list):
        return None
    parsed: list[FieldError] = []
    for item in value:  # pyright: ignore[reportUnknownVariableType]
        try:
            parsed.append(FieldError.model_validate(item))
        except ValidationError:
            continue
    return parsed
