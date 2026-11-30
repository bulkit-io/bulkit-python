from __future__ import annotations

import os
from typing import Any

import pytest

from bulkit import AsyncBulkit, Bulkit
from conftest import method, resolve


@pytest.mark.live
@pytest.mark.skipif(
    not os.environ.get("BULKIT_TEST_API_KEY"),
    reason="Set BULKIT_TEST_API_KEY to run live smoke tests",
)
@pytest.mark.parametrize(
    ("endpoint", "kwargs"),
    [
        ("platforms.list", {}),
        ("channels.list", {}),
        ("usage.retrieve", {}),
        ("tags.list", {}),
        ("posts.list", {"limit": 5}),
        ("media.list", {"limit": 5}),
        ("webhooks.list", {}),
        ("stats.retrieve", {"from_": "2026-01-01T00:00:00Z", "to": "2026-12-31T23:59:59Z"}),
        ("stats.insights", {"from_": "2026-01-01T00:00:00Z", "to": "2026-12-31T23:59:59Z"}),
    ],
)
async def test_live_read_only(asynchronous: bool, endpoint: str, kwargs: dict[str, Any]) -> None:
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    client = cls(api_key=os.environ["BULKIT_TEST_API_KEY"])
    try:
        result = await resolve(method(client, endpoint)(**kwargs))
        assert result is not None
    finally:
        await resolve(client.aclose() if asynchronous else client.close())
