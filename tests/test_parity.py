from __future__ import annotations

import inspect
from typing import Any, get_args

import pytest

from bulkit import AsyncBulkit, Bulkit
from bulkit.types._errors import ApiErrorCode
from conftest import KEY, SPEC, method
from test_resources import ENDPOINTS

RESOURCES = [
    "channels",
    "platforms",
    "posts",
    "posts.comments",
    "media",
    "media.uploads",
    "tags",
    "stats",
    "usage",
    "webhooks",
]


def public_methods(resource: Any) -> set[str]:
    return {
        name
        for name in dir(resource)
        if not name.startswith("_") and callable(getattr(resource, name))
    }


@pytest.mark.parametrize("raw", [False, True])
@pytest.mark.parametrize("resource", RESOURCES)
async def test_resource_parity(raw: bool, resource: str) -> None:
    with Bulkit(api_key=KEY) as sync:
        async with AsyncBulkit(api_key=KEY) as asynchronous:
            left = method(sync.with_raw_response if raw else sync, resource)
            right = method(asynchronous.with_raw_response if raw else asynchronous, resource)
            assert {n for n in dir(left) if not n.startswith("_")} == {
                n for n in dir(right) if not n.startswith("_")
            }
            assert public_methods(left) == public_methods(right)
            for name in public_methods(left):
                a, b = getattr(left, name), getattr(right, name)
                assert [
                    (p.name, p.kind, p.default) for p in inspect.signature(a).parameters.values()
                ] == [(p.name, p.kind, p.default) for p in inspect.signature(b).parameters.values()]
                sync_exception = name == "unwrap" or (
                    not raw
                    and (resource, name)
                    in {
                        ("posts", "list"),
                        ("posts.comments", "list"),
                        ("media", "list"),
                        ("webhooks", "deliveries"),
                    }
                )
                assert inspect.iscoroutinefunction(b) is not sync_exception


@pytest.mark.parametrize("name", ["get", "post", "put", "delete", "request"])
def test_escape_hatch_parity(name: str) -> None:
    left, right = getattr(Bulkit, name), getattr(AsyncBulkit, name)
    assert [(p.name, p.kind, p.default) for p in inspect.signature(left).parameters.values()] == [
        (p.name, p.kind, p.default) for p in inspect.signature(right).parameters.values()
    ]
    assert inspect.iscoroutinefunction(right)


def test_spec_operations_and_error_literals() -> None:
    operations = {
        (verb, path.removeprefix("/public/v1"))
        for path, item in SPEC["paths"].items()
        for verb in item
        if verb in {"get", "post", "put", "delete"}
    }
    assert len(operations) == 34
    assert {(e.method, e.path) for e in ENDPOINTS} == operations
    literals = {value for union in get_args(ApiErrorCode) for value in get_args(union)}
    assert len(literals) == 83
    assert literals == set(
        SPEC["components"]["schemas"]["ErrorDetail"]["properties"]["code"]["enum"]
    )
