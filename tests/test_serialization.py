from __future__ import annotations

import json
from typing import Any

import pytest
import respx

from bulkit import NOT_GIVEN, OMIT, APIResponseValidationError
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


@pytest.mark.parametrize("operation", ["create", "update", "revise"])
@pytest.mark.parametrize(
    "location,bad,hint",
    [
        ("channel", "channelId", "channel_id"),
        ("channel", "postType", "post_type"),
        ("channel", "unknown_channel", "channel_id"),
        ("block", "mediaIds", "media_ids"),
        ("block", "mediaAltText", "media_alt_text"),
        ("block", "mediaUserTags", "media_user_tags"),
        ("block", "unknown_block", "content"),
        ("tag", "unknown_tag", "username"),
    ],
)
async def test_unexpected_post_struct_keys(
    client: Any, operation: str, location: str, bad: str, hint: str
) -> None:
    block: dict[str, Any] = {"content": "hello"}
    channel: dict[str, Any] = {"channel_id": "c", "blocks": [block]}
    if location == "channel":
        channel[bad] = "wrong"
    elif location == "block":
        block[bad] = []
    else:
        block["media_user_tags"] = {"m": [{"username": "ada", bad: True}]}
    options: dict[str, Any] = {"channels": [channel]}
    if operation != "revise":
        options["intent"] = "draft"
    args = () if operation == "create" else ("p",)
    with respx.mock(assert_all_called=False) as router:
        router.route().respond(200)
        with pytest.raises(ValueError) as caught:
            await resolve(getattr(client.posts, operation)(*args, **options))
        message = str(caught.value)
        # Revision blocks deliberately permit only content, so the enclosing
        # forbidden media_user_tags field is reported before inspecting its tags.
        expected = "media_user_tags" if operation == "revise" and location == "tag" else bad
        assert expected in message
        if operation != "revise" or (location == "channel" and bad != "postType"):
            assert hint in message
        assert not router.calls


def test_query_expands_general_sequence_but_not_binary_or_text() -> None:
    assert encode_query({"part": range(1, 4)}) == [("part", "1"), ("part", "2"), ("part", "3")]
    for value in ("abc", b"abc", bytearray(b"abc")):
        assert encode_query({"value": value}) == [("value", str(value))]


@pytest.mark.parametrize("resource", ["posts", "channels"])
async def test_empty_typed_response_rejected(client: Any, resource: str) -> None:
    path = "/posts/p" if resource == "posts" else "/channels"
    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + path).respond(200, content=b"")
        with pytest.raises(APIResponseValidationError):
            await resolve(
                client.posts.retrieve("p") if resource == "posts" else client.channels.list()
            )


async def test_empty_delete_response(client: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        router.delete(BASE + "/posts/p").respond(204)
        assert await resolve(client.posts.delete("p")) is None


def test_populated_recursive_comment_fixture() -> None:
    comment = payload("Comment")
    assert comment["parentId"] is not None
    assert len(comment["replies"]) == 1
    assert comment["replies"][0]["replies"] == []


def test_populated_nested_post_fixture() -> None:
    post = payload("Post")
    channel = post["channels"][0]
    assert channel["channelId"] is not None
    assert channel["platform"] is not None
    block = channel["blocks"][0]
    assert block["media"][0]["altText"] is not None
    assert block["mediaUserTags"]["test"][0]["username"]


def test_live_schema_drift_regressions() -> None:
    from bulkit import Platform, Post

    platform_body = payload("Platform")
    platform_body["limits"]["media"]["minDurationSeconds"] = 0.5
    platform_body["limits"]["media"]["maxDurationSeconds"] = 140.5
    parsed_platform = Platform.model_validate(platform_body)
    assert parsed_platform.limits.media is not None
    assert parsed_platform.limits.media.min_duration_seconds == 0.5
    assert parsed_platform.limits.media.max_duration_seconds == 140.5

    post_body = payload("Post")
    post_body["tags"] = [{"id": "tag_1", "name": "Launch", "color": "#16a34a"}]
    parsed_post = Post.model_validate(post_body)
    assert len(parsed_post.tags) == 1
    assert parsed_post.tags[0].post_count is None
