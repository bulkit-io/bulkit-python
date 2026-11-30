from __future__ import annotations

import asyncio
from typing import Any, cast
from uuid import UUID

import httpx
import pytest
import respx
from respx.models import Call

from bulkit import (
    NOT_GIVEN,
    APIConnectionError,
    APIConnectionTimeoutError,
    APIError,
    APIUserAbortError,
    BulkitError,
    RateLimitError,
)
from conftest import BASE, error_body, resolve

METHODS = ["GET", "POST", "PUT", "DELETE"]


@pytest.mark.parametrize("verb", ["POST", "PUT"])
@pytest.mark.parametrize(
    "options", [{"idempotency_key": ""}, {"extra_headers": {"Idempotency-Key": ""}}]
)
async def test_empty_idempotency_key(client: Any, verb: str, options: dict[str, Any]) -> None:
    with respx.mock(assert_all_called=False) as router:
        router.route().respond(200)
        with pytest.raises(ValueError, match="empty"):
            await resolve(client.request(verb, "/probe", **options))
        assert not router.calls


@pytest.mark.parametrize("verb", METHODS)
@pytest.mark.parametrize(
    "status,code",
    [
        (408, "timeout"),
        (429, "rate_limited"),
        (502, "error"),
        (503, "error"),
        (504, "error"),
        (409, "request_in_progress"),
        (409, "conflict"),
        (500, "error"),
        *[(s, "error") for s in [400, 401, 402, 403, 404, 413, 415, 422]],
    ],
)
async def test_retry_matrix(
    client: Any, sleeps: list[float], verb: Any, status: int, code: str
) -> None:
    retry = (
        status in (408, 429, 502, 503, 504)
        or (status == 409 and code == "request_in_progress")
        or (status == 500 and verb in ("GET", "DELETE"))
    )
    with respx.mock(assert_all_called=True) as router:
        route = router.route(method=verb, url=BASE + "/probe").respond(
            status, json=error_body(code)
        )
        with pytest.raises(APIError):
            await resolve(client.request(verb, "/probe"))
        assert route.call_count == (3 if retry else 1)
    assert len(sleeps) == (2 if retry else 0)
    for attempt, delay in enumerate(sleeps):
        assert 0.75 * min(0.5 * 2**attempt, 8) <= delay <= min(0.5 * 2**attempt, 8)


@pytest.mark.parametrize("retries", [0, 1, 4])
async def test_retry_override(client: Any, sleeps: list[float], retries: int) -> None:
    with respx.mock(assert_all_called=True) as router:
        route = router.get(BASE + "/probe").respond(503, json=error_body())
        with pytest.raises(APIError):
            await resolve(client.get("/probe", max_retries=retries))
        assert route.call_count == retries + 1
    assert len(sleeps) == retries


@pytest.mark.parametrize(
    "header,expected",
    [
        ("3", 3.0),
        ("120", 60.0),
        ("0", 0.0),
        (None, None),
        ("Wed, 21 Oct 2015 07:28:00 GMT", None),
        ("-5", None),
    ],
)
async def test_retry_after(
    client: Any, sleeps: list[float], header: str | None, expected: float | None
) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/probe").respond(
            429, json=error_body(), headers={} if header is None else {"Retry-After": header}
        )
        with pytest.raises(RateLimitError) as caught:
            await resolve(client.get("/probe"))
    assert caught.value.retry_after == (
        float(header) if expected is not None and header is not None else None
    )
    if expected is not None:
        assert sleeps == [expected, expected]
    else:
        assert 0.375 <= sleeps[0] <= 0.5
        assert 0.75 <= sleeps[1] <= 1


@pytest.mark.parametrize(
    "exc_type,expected,retry",
    [
        (httpx.ConnectError, APIConnectionError, True),
        (httpx.TimeoutException, APIConnectionTimeoutError, True),
        (httpx.UnsupportedProtocol, BulkitError, False),
        (httpx.InvalidURL, httpx.InvalidURL, False),
        (APIUserAbortError, APIUserAbortError, False),
        (asyncio.CancelledError, asyncio.CancelledError, False),
    ],
)
async def test_transport_errors(
    client: Any, sleeps: list[float], exc_type: Any, expected: Any, retry: bool
) -> None:
    attempts = 0
    # RESPX does not record BaseException side effects in its call history.
    with respx.mock(assert_all_called=exc_type is not asyncio.CancelledError) as router:

        def fail(request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            raise exc_type("failure")

        router.get(BASE + "/probe").mock(side_effect=fail)
        with pytest.raises(expected):
            await resolve(client.get("/probe"))
        assert attempts == (3 if retry else 1)
    assert len(sleeps) == (2 if retry else 0)


@pytest.mark.parametrize("verb", METHODS)
@pytest.mark.parametrize("key", [None, "caller", "header"])
async def test_idempotency_and_exact_bytes(client: Any, verb: Any, key: str | None) -> None:
    options: dict[str, Any] = {}
    if key == "caller":
        options["idempotency_key"] = "my-key"
    elif key == "header":
        options["extra_headers"] = {"Idempotency-Key": "header-key"}
    with respx.mock(assert_all_called=True) as router:
        route = router.route(method=verb, url=BASE + "/probe").mock(
            side_effect=[httpx.Response(503, json=error_body()), httpx.Response(200, json={})]
        )
        await resolve(
            client.request(verb, "/probe", body={"z": 1, "omitted": NOT_GIVEN, "a": "é"}, **options)
        )
        requests = [call.request for call in cast("list[Call]", route.calls)]
        assert [r.content for r in requests] == [b'{"z":1,"a":"\xc3\xa9"}'] * 2
        keys = [r.headers.get("Idempotency-Key") for r in requests]
        if verb in ("GET", "DELETE"):
            assert keys == [None, None]
        else:
            assert keys[0] == keys[1]
            if key is None:
                assert UUID(str(keys[0])).version == 4
            else:
                assert keys[0] == ("my-key" if key == "caller" else "header-key")


async def test_invalid_body_and_key(client: Any) -> None:
    with respx.mock(assert_all_called=False) as router:
        route = router.post(BASE + "/probe").respond(200)
        with pytest.raises(ValueError):
            await resolve(client.post("/probe", body={"value": float("nan")}))
        with pytest.raises(ValueError):
            await resolve(client.post("/probe", idempotency_key="x" * 256))
        with pytest.raises(ValueError):
            await resolve(client.put("/probe", extra_headers={"Idempotency-Key": "x" * 256}))
        assert route.call_count == 0


async def test_deterministic_backoff_cap(
    client: Any, sleeps: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    def jitter(low: float, high: float) -> float:
        assert (low, high) == (0.75, 1.0)
        return 0.8

    monkeypatch.setattr("bulkit._base_client.random.uniform", jitter)
    with respx.mock(assert_all_called=True) as router:
        route = router.get(BASE + "/probe").respond(503, json=error_body())
        with pytest.raises(APIError):
            await resolve(client.get("/probe", max_retries=6))
        assert route.call_count == 7
    assert sleeps == [0.4, 0.8, 1.6, 3.2, 6.4, 6.4]
