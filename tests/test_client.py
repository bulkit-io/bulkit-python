from __future__ import annotations

from typing import Any

import httpx
import pytest
import respx

import bulkit
from bulkit import APIError, APIResponseValidationError, AsyncBulkit, Bulkit, BulkitError
from conftest import BASE, KEY, error_body, resolve


@pytest.mark.parametrize("key", [None, "", "   "])
@pytest.mark.parametrize("cls", [Bulkit, AsyncBulkit])
def test_missing_key(cls: Any, key: str | None) -> None:
    with pytest.raises(BulkitError, match="API key"):
        cls(api_key=key)


@pytest.mark.parametrize("key", ["bk_test_SECRET\r\nX: 1", "bk_test_a b", "bk_test_é"])
@pytest.mark.parametrize("env", [False, True])
@pytest.mark.parametrize("cls", [Bulkit, AsyncBulkit])
def test_invalid_key_rejected_before_http(
    cls: Any, key: str, env: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BULKIT_API_KEY", key)
    with respx.mock(assert_all_called=False) as router:
        router.route().respond(200)
        with pytest.raises(BulkitError) as caught:
            cls(**({} if env else {"api_key": key}))
        assert key not in str(caught.value)
        assert "SECRET" not in str(caught.value)
        assert not router.calls


@pytest.mark.parametrize("env", [False, True])
async def test_configuration(
    asynchronous: bool, monkeypatch: pytest.MonkeyPatch, env: bool
) -> None:
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    options: dict[str, Any] = {
        "api_key": "  bk_live_explicit  ",
        "base_url": "https://explicit.test///",
    }
    monkeypatch.setenv("BULKIT_API_KEY", "  bk_test_environment  ")
    monkeypatch.setenv("BULKIT_BASE_URL", " https://env.test/// ")
    sdk = cls(**({} if env else options))
    try:
        assert sdk.base_url == ("https://env.test" if env else "https://explicit.test")
        assert sdk.is_test_mode is env
        with respx.mock(assert_all_called=True) as router:
            route = router.get(sdk.base_url + "/public/v1/probe").respond(200, json={})
            await resolve(sdk.get("/probe"))
            assert route.calls.last.request.headers["authorization"] == (
                "Bearer bk_test_environment" if env else "Bearer bk_live_explicit"
            )
    finally:
        await resolve(sdk.aclose() if asynchronous else sdk.close())


@pytest.mark.parametrize("casing", ["authorization", "Authorization", "AUTHORIZATION"])
async def test_headers_and_secret_safety(asynchronous: bool, casing: str) -> None:
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    sdk = cls(
        api_key=KEY,
        max_retries=0,
        default_headers={casing: "wrong", "x-default": "one", "x-order": "default"},
    )
    try:
        assert sdk.base_url == "https://api.bulkit.io"
        assert KEY not in repr(sdk) + str(sdk) + str(sdk._client.headers)
        with respx.mock(assert_all_called=True) as router:
            route = router.get(BASE + "/probe").respond(401, json=error_body())
            with pytest.raises(APIError) as caught:
                await resolve(
                    sdk.get("/probe", extra_headers={casing: "also-wrong", "x-order": "extra"})
                )
            headers = route.calls.last.request.headers
            assert headers["authorization"] == "Bearer " + KEY
            assert headers.get_list("authorization") == ["Bearer " + KEY]
            assert headers["accept"] == "application/json"
            assert headers["user-agent"] == f"bulkit-python/{bulkit.__version__}"
            assert headers["x-default"] == "one"
            assert headers["x-order"] == "extra"
            assert KEY not in repr(caught.value) + str(caught.value)
    finally:
        await resolve(sdk.aclose() if asynchronous else sdk.close())


@pytest.mark.parametrize("injected", [False, True])
async def test_lifecycle(asynchronous: bool, injected: bool) -> None:
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    http: Any = (httpx.AsyncClient if asynchronous else httpx.Client)(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))
    )
    sdk = cls(api_key=KEY, **({"http_client": http} if injected else {}))
    if asynchronous:
        async with sdk:
            assert not sdk._client.is_closed
    else:
        with sdk:
            assert not sdk._client.is_closed
    assert sdk._client.is_closed is not injected
    await resolve(sdk.aclose() if asynchronous else sdk.close())
    assert sdk._client.is_closed is not injected
    await resolve(http.aclose() if asynchronous else http.close())


@pytest.mark.parametrize(
    "name,verb",
    [("get", "GET"), ("post", "POST"), ("put", "PUT"), ("delete", "DELETE"), ("request", "GET")],
)
async def test_escape_hatches(client: Any, name: str, verb: str) -> None:
    with respx.mock(assert_all_called=True) as router:
        route = router.route(method=verb, url=BASE + "/probe").respond(200, json={"ok": True})
        args = (verb, "/probe") if name == "request" else ("/probe",)
        assert await resolve(getattr(client, name)(*args)) == {"ok": True}
        assert route.call_count == 1


@pytest.mark.parametrize(
    "status,error",
    [
        (400, "BadRequestError"),
        (401, "AuthenticationError"),
        (402, "QuotaExceededError"),
        (403, "PermissionDeniedError"),
        (404, "NotFoundError"),
        (409, "ConflictError"),
        (413, "PayloadTooLargeError"),
        (415, "UnsupportedMediaTypeError"),
        (422, "UnprocessableEntityError"),
        (429, "RateLimitError"),
        (500, "InternalServerError"),
        (503, "InternalServerError"),
        (418, "APIError"),
    ],
)
async def test_status_mapping(client: Any, status: int, error: str) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/probe").respond(status, json=error_body())
        with pytest.raises(getattr(bulkit, error)) as caught:
            await resolve(client.get("/probe", max_retries=0))
        err = caught.value
        assert type(err).__name__ == error
        assert err.status_code == status
        assert err.code == "invalid_request"
        assert err.request_id == "req_error"
        assert err.field == "channels"
        assert err.error.code == err.code
        assert err.details[0].field == "channels"


async def test_non_json_error(client: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/probe").respond(
            418, text="teapot", headers={"x-request-id": "req_fallback"}
        )
        with pytest.raises(APIError) as caught:
            await resolve(client.get("/probe"))
        assert caught.value.request_id == "req_fallback"


@pytest.mark.parametrize("content", [b"{invalid", b'{"id": 12}'])
async def test_invalid_response(client: Any, content: bytes) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/posts/p").respond(
            200, content=content, headers={"content-type": "application/json"}
        )
        with pytest.raises(APIResponseValidationError) as caught:
            await resolve(client.posts.retrieve("p"))
        assert caught.value.status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"error": "failure"},
        {
            "error": {
                "code": "future_code",
                "message": "Bad input",
                "requestId": 12,
                "details": [{"field": "name", "message": "Required"}, {"field": 12}],
            }
        },
    ],
)
async def test_malformed_error_envelopes(client: Any, body: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        response = httpx.Response(
            400,
            headers={"x-request-id": "fallback"},
            **({"json": body} if body is not None else {}),
        )
        router.get(BASE + "/probe").mock(return_value=response)
        with pytest.raises(APIError) as caught:
            await resolve(client.get("/probe"))
        assert caught.value.request_id == "fallback"
        if body and isinstance(body.get("error"), dict):
            assert caught.value.code == "future_code"
            assert caught.value.details is not None
            assert len(caught.value.details) == 1


async def test_request_options(client: Any) -> None:
    assert client.timeout == 60.0
    assert client.max_retries == 2
    with respx.mock(assert_all_called=True) as router:
        route = router.get(BASE + "/probe").respond(200, json={"ok": True})
        await resolve(
            client.get(
                "probe", query={"a": "old"}, extra_query={"a": "new"}, timeout=3.0, max_retries=0
            )
        )
        assert route.calls.last.request.url.params["a"] == "new"
        assert route.calls.last.request.extensions["timeout"] == {
            "connect": 3.0,
            "read": 3.0,
            "write": 3.0,
            "pool": 3.0,
        }
        route.respond(503, json=error_body())
        with pytest.raises(APIError):
            await resolve(client.get("/probe", max_retries=-1))
        assert route.call_count == 2  # Negative request overrides clamp to zero retries.


@pytest.mark.parametrize("cls", [Bulkit, AsyncBulkit])
def test_invalid_constructor_retries(cls: Any) -> None:
    with pytest.raises(ValueError):
        cls(api_key=KEY, max_retries=-1)
