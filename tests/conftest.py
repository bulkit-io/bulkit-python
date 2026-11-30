from __future__ import annotations

import inspect
import json
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any, cast

import pytest
import respx

from bulkit import AsyncBulkit, Bulkit

BASE = "https://api.bulkit.io/public/v1"
KEY = "bk_test_suite_secret"
HEADERS = {
    "x-request-id": "req_test",
    "x-ratelimit-limit": "100",
    "x-ratelimit-remaining": "99",
    "x-ratelimit-reset": "123.5",
}
SPEC: dict[str, Any] = json.loads(
    (Path(__file__).resolve().parents[1] / "spec/openapi.json").read_text()
)


def sample(schema: dict[str, Any], *, refs: tuple[str, ...] = ()) -> Any:
    """Build a small canonical wire payload from the checked-in API contract."""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        return sample(SPEC["components"]["schemas"][name], refs=(*refs, name))
    if "allOf" in schema:
        result: dict[str, Any] = {}
        for part in schema["allOf"]:
            result.update(sample(part, refs=refs))
        return result
    for union in ("anyOf", "oneOf"):
        if union in schema:
            return sample(
                next(part for part in schema[union] if part.get("type") != "null"), refs=refs
            )
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "array":
        item = schema["items"]
        name = item.get("$ref", "").rsplit("/", 1)[-1]
        return [] if name and refs.count(name) >= 2 else [sample(item, refs=refs)]
    if kind == "object" or "properties" in schema:
        result = {
            key: sample(value, refs=refs) for key, value in schema.get("properties", {}).items()
        }
        additional = schema.get("additionalProperties")
        if isinstance(additional, dict):
            result["test"] = sample(cast("dict[str, Any]", additional), refs=refs)
        return result
    if kind in ("integer", "number"):
        return 1
    if kind == "boolean":
        return False
    return "2026-01-01T00:00:00Z" if schema.get("format") == "date-time" else "test"


def payload(name: str, **overrides: Any) -> dict[str, Any]:
    result: dict[str, Any] = sample({"$ref": f"#/components/schemas/{name}"})
    result.update(overrides)
    return result


def error_body(code: str = "invalid_request") -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": "Request refused",
            "requestId": "req_error",
            "field": "channels",
            "details": [{"field": "channels", "message": "Required"}],
        }
    }


async def resolve(value: Any) -> Any:
    return await value if inspect.isawaitable(value) else value


def method(root: Any, path: str) -> Any:
    for name in path.split("."):
        root = getattr(root, name)
    return root


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def asynchronous(request: pytest.FixtureRequest) -> bool:
    return bool(request.param)


@pytest.fixture
def sleeps() -> list[float]:
    return []


@pytest.fixture
async def client(
    asynchronous: bool, sleeps: list[float], monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[Any]:
    async def asleep(self: AsyncBulkit, seconds: float) -> None:
        sleeps.append(seconds)

    def sleep(self: Bulkit, seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(Bulkit, "_sleep", sleep)
    monkeypatch.setattr(AsyncBulkit, "_asleep", asleep)
    sdk: Any = AsyncBulkit(api_key=KEY) if asynchronous else Bulkit(api_key=KEY)
    yield sdk
    await resolve(sdk.aclose() if asynchronous else sdk.close())


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BULKIT_API_KEY", raising=False)
    monkeypatch.delenv("BULKIT_BASE_URL", raising=False)


@pytest.fixture(autouse=True)
def block_unmocked_network(request: pytest.FixtureRequest) -> Iterator[None]:
    if request.node.get_closest_marker("live"):
        yield
    else:
        with respx.mock(assert_all_called=False):
            yield


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    # pytest-asyncio reads this during its own configure hook; keep loop scope explicit.
    if not config.getini("asyncio_default_fixture_loop_scope"):
        internal: Any = config
        internal._inicache["asyncio_default_fixture_loop_scope"] = "function"
