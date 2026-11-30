from __future__ import annotations

import json
from typing import Any

import pytest
import respx

from bulkit import NOT_GIVEN, OMIT
from bulkit._base_client import encode_path_param, encode_query
from conftest import BASE, payload, resolve


async def test_struct_aliases_and_map_keys(client: Any) -> None:
    assert not NOT_GIVEN
    assert OMIT is NOT_GIVEN
    channels = [
        {
            "channel_id": "c",
            "post_type": "photo",
            "options": {"location_id": "loc_1", "tag_list": ["a", "b"]},
            "blocks": [
                {
                    "media_ids": ["med_abc_1"],
                    "media_alt_text": {"med_abc_1": "alt"},
                    "media_user_tags": {"med_abc_1": [{"username": "ada", "x": 0.25, "y": 0.75}]},
                }
            ],
        }
    ]
    with respx.mock(assert_all_called=True) as router:
        route = router.post(BASE + "/posts").respond(200, json=payload("Post"))
        await resolve(client.posts.create(intent="draft", channels=channels))
        body = json.loads(route.calls.last.request.content)
        assert set(body) == {"intent", "channels"}
        ch = body["channels"][0]
        assert ch["channelId"] == "c"
        assert ch["postType"] == "photo"
        assert ch["options"] == channels[0]["options"]
        assert ch["blocks"][0] == {
            "mediaIds": ["med_abc_1"],
            "mediaAltText": {"med_abc_1": "alt"},
            "mediaUserTags": {"med_abc_1": [{"username": "ada", "x": 0.25, "y": 0.75}]},
        }
        update = router.put(BASE + "/webhooks/w").respond(200, json=payload("WebhookEndpoint"))
        await resolve(client.webhooks.update("w", enabled=True))
        assert json.loads(update.calls.last.request.content) == {"enabled": True}


@pytest.mark.parametrize(
    "value,encoded", [("a/b", "a%2Fb"), ("a b", "a%20b"), ("?#%", "%3F%23%25")]
)
def test_path_encoding(value: str, encoded: str) -> None:
    assert encode_path_param(value) == encoded


def test_empty_path_and_query() -> None:
    with pytest.raises(ValueError):
        encode_path_param("")
    assert encode_query(
        {
            "absent": None,
            "omit": NOT_GIVEN,
            "status": ["failed", None, NOT_GIVEN, "draft"],
            "yes": True,
            "no": False,
            "override": "old",
        },
        {"override": "new"},
    ) == [
        ("status", "failed"),
        ("status", "draft"),
        ("yes", "true"),
        ("no", "false"),
        ("override", "new"),
    ]


async def test_query_on_wire(client: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        route = router.get(BASE + "/stats").respond(200, json=payload("Stats"))
        await resolve(
            client.stats.retrieve(
                from_="2026-01-01",
                to="2026-02-01",
                extra_query={"timezone": "UTC", "from": "override"},
            )
        )
        assert dict(route.calls.last.request.url.params) == {
            "from": "override",
            "to": "2026-02-01",
            "timezone": "UTC",
        }


@pytest.mark.parametrize(
    "status,content,ctype,expected",
    [
        (204, b"", "application/json", None),
        (200, b"", "application/json", None),
        (200, b"hello", "text/plain", "hello"),
    ],
)
async def test_body_parsing(
    client: Any, status: int, content: bytes, ctype: str, expected: object
) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/probe").respond(
            status, content=content, headers={"content-type": ctype}
        )
        assert await resolve(client.get("/probe")) == expected


async def test_forward_compatible_model(client: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/posts/p").respond(
            200, json=payload("Post", status="future_status", futureField=123)
        )
        post = await resolve(client.posts.retrieve("p"))
        assert post.status == "future_status"
        assert not hasattr(post, "future_field")
