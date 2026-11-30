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
    "endpoint", ["platforms.list", "channels.list", "usage.retrieve", "tags.list"]
)
async def test_live_read_only(asynchronous: bool, endpoint: str) -> None:
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    client = cls(api_key=os.environ["BULKIT_TEST_API_KEY"])
    try:
        result = await resolve(method(client, endpoint)())
        assert result is not None
    finally:
        await resolve(client.aclose() if asynchronous else client.close())
