from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar, cast

import httpx

__all__ = ["APIResponse", "RateLimitInfo", "rate_limit_from_headers"]

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class RateLimitInfo:
    """Rate-limit state reported by the ``x-ratelimit-*`` response headers."""

    limit: int | None
    remaining: int | None
    reset: float | None


def _parse_float(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        value = float(raw.strip())
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _parse_int(raw: str | None) -> int | None:
    value = _parse_float(raw)
    if value is None or not value.is_integer():
        return None
    return int(value)


def rate_limit_from_headers(headers: httpx.Headers) -> RateLimitInfo:
    """Parse ``x-ratelimit-limit``/``-remaining``/``-reset``; anything invalid becomes ``None``."""
    return RateLimitInfo(
        limit=_parse_int(headers.get("x-ratelimit-limit")),
        remaining=_parse_int(headers.get("x-ratelimit-remaining")),
        reset=_parse_float(headers.get("x-ratelimit-reset")),
    )


class APIResponse(Generic[T]):
    """A raw HTTP response together with its lazily parsed, cached payload."""

    http_response: httpx.Response
    request_id: str | None
    rate_limit: RateLimitInfo

    def __init__(self, http_response: httpx.Response, parser: Callable[[], T]) -> None:
        self.http_response = http_response
        self.request_id = http_response.headers.get("x-request-id")
        self.rate_limit = rate_limit_from_headers(http_response.headers)
        self._parser = parser
        self._parsed: T | None = None
        self._is_parsed = False

    @property
    def status_code(self) -> int:
        return self.http_response.status_code

    @property
    def headers(self) -> httpx.Headers:
        return self.http_response.headers

    @property
    def data(self) -> T:
        return self.parse()

    def parse(self) -> T:
        """Return the parsed payload, parsing on first call and caching thereafter."""
        if not self._is_parsed:
            self._parsed = self._parser()
            self._is_parsed = True
        return cast(T, self._parsed)

    def __repr__(self) -> str:
        return f"<APIResponse [{self.status_code}] request_id={self.request_id!r}>"
