from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import respx

from conftest import BASE, HEADERS, SPEC, method, resolve, sample


@dataclass(frozen=True)
class Endpoint:
    method: str
    path: str
    sdk: str
    args: tuple[object, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=lambda: dict[str, Any]())


ENDPOINTS = [
    Endpoint("get", "/channels", "channels.list"),
    Endpoint("get", "/channels/{id}/capabilities", "channels.capabilities", ("id",)),
    Endpoint(
        "get",
        "/channels/{id}/options/{key}/choices",
        "channels.option_choices",
        ("id", "key"),
        {"q": "search", "value": "v"},
    ),
    Endpoint("get", "/platforms", "platforms.list"),
    Endpoint("get", "/tags", "tags.list"),
    Endpoint("get", "/usage", "usage.retrieve"),
    Endpoint("get", "/stats", "stats.retrieve", kwargs={"from_": "2026-01-01", "to": "2026-02-01"}),
    Endpoint(
        "get",
        "/stats/insights",
        "stats.insights",
        kwargs={
            "from_": "2026-01-01",
            "to": "2026-02-01",
            "channel": ["c"],
            "platform": ["x"],
            "tag": ["t"],
        },
    ),
    Endpoint("get", "/posts", "posts.list", kwargs={"status": ["failed", "draft"], "limit": 2}),
    Endpoint(
        "post",
        "/posts",
        "posts.create",
        kwargs={
            "intent": "draft",
            "channels": [{"channel_id": "c", "blocks": [{"content": "hello"}]}],
        },
    ),
    Endpoint("get", "/posts/{id}", "posts.retrieve", ("id",)),
    Endpoint(
        "put",
        "/posts/{id}",
        "posts.update",
        ("id",),
        {
            "intent": "schedule",
            "scheduled_at": "2026-12-01T10:00:00Z",
            "tag_ids": ["t"],
            "channels": [{"channel_id": "c", "blocks": [{"content": "updated"}]}],
        },
    ),
    Endpoint("delete", "/posts/{id}", "posts.delete", ("id",)),
    Endpoint("post", "/posts/{id}/publish", "posts.publish", ("id",)),
    Endpoint("post", "/posts/{id}/retract", "posts.retract", ("id",)),
    Endpoint(
        "post",
        "/posts/{id}/revise",
        "posts.revise",
        ("id",),
        {"channels": [{"channel_id": "c", "blocks": [{"content": "revised"}]}]},
    ),
    Endpoint("get", "/posts/{id}/metrics", "posts.metrics", ("id",)),
    Endpoint("get", "/posts/{id}/comments", "posts.comments.list", ("id",), {"channel_id": "c"}),
    Endpoint(
        "post",
        "/posts/{id}/comments/{commentId}/replies",
        "posts.comments.reply",
        ("id", "commentId"),
        {"channel_id": "c", "text": "reply"},
    ),
    Endpoint("get", "/media", "media.list"),
    Endpoint("post", "/media", "media.upload", (b"image",), {"file_name": "photo.jpg"}),
    Endpoint("delete", "/media/{id}", "media.delete", ("id",)),
    Endpoint(
        "post",
        "/media/uploads",
        "media.uploads.start",
        kwargs={"file_name": "video.mp4", "mime_type": "video/mp4", "size": 10},
    ),
    Endpoint(
        "post",
        "/media/uploads/{id}/parts",
        "media.uploads.sign_parts",
        ("id",),
        {"part_numbers": [1]},
    ),
    Endpoint("post", "/media/uploads/{id}/complete", "media.uploads.complete", ("id",)),
    Endpoint("delete", "/media/uploads/{id}", "media.uploads.abort", ("id",)),
    Endpoint("get", "/webhooks", "webhooks.list"),
    Endpoint(
        "post",
        "/webhooks",
        "webhooks.create",
        kwargs={
            "url": "https://example.test/hook",
            "description": "test",
            "events": ["post.published"],
        },
    ),
    Endpoint("get", "/webhooks/{id}", "webhooks.retrieve", ("id",)),
    Endpoint(
        "put",
        "/webhooks/{id}",
        "webhooks.update",
        ("id",),
        {
            "enabled": True,
            "description": "updated",
            "url": "https://example.test/hook",
            "events": ["post.failed"],
        },
    ),
    Endpoint("delete", "/webhooks/{id}", "webhooks.delete", ("id",)),
    Endpoint("get", "/webhooks/{id}/deliveries", "webhooks.deliveries", ("id",)),
    Endpoint("post", "/webhooks/{id}/roll-secret", "webhooks.roll_secret", ("id",)),
    Endpoint("post", "/webhooks/{id}/test", "webhooks.test", ("id",)),
]


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda e: e.sdk)
@pytest.mark.parametrize("raw", [False, True], ids=["parsed", "raw"])
async def test_all_endpoints(client: Any, endpoint: Endpoint, raw: bool) -> None:
    operation = SPEC["paths"]["/public/v1" + endpoint.path][endpoint.method]
    status = next(int(s) for s in operation["responses"] if s.startswith("2"))
    schema: Any = (
        operation["responses"][str(status)]
        .get("content", {})
        .get("application/json", {})
        .get("schema")
    )
    body = sample(schema) if schema is not None else None
    if isinstance(body, list):
        assert schema is not None
        if "$ref" in schema:
            schema = SPEC["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
        body = [sample(schema["items"])]
    path = endpoint.path.format(id="id", key="key", commentId="commentId")
    with respx.mock(assert_all_called=True) as router:
        route = router.route(method=endpoint.method.upper(), url=BASE + path).mock(
            return_value=httpx.Response(status, json=body, headers=HEADERS)
            if body is not None
            else httpx.Response(status, headers=HEADERS)
        )
        result = await resolve(
            method(client.with_raw_response if raw else client, endpoint.sdk)(
                *endpoint.args, **endpoint.kwargs
            )
        )
        if raw:
            assert result.request_id == "req_test"
            assert result.status_code == status
            assert result.headers["x-request-id"] == "req_test"
            assert result.rate_limit.limit == 100
            assert result.rate_limit.remaining == 99
            assert result.rate_limit.reset == 123.5
            assert isinstance(result.http_response, httpx.Response)
            assert result.http_response.content == route.calls.last.response.content
            assert result.data is result.parse()
            result = result.parse()
        if body is None:
            assert result is None
        elif isinstance(body, list):
            assert len(result) == 1
            assert result[0].model_dump(by_alias=True) == body[0]
        elif "data" in body:
            assert len(result.data) == len(body["data"])
            assert [item.model_dump(by_alias=True) for item in result.data] == body["data"]
        else:
            assert result.model_dump(by_alias=True) == body
        assert route.call_count == 1
        query = route.calls.last.request.url.params
        if "from_" in endpoint.kwargs:
            assert query["from"] == endpoint.kwargs["from_"]
        if "channel_id" in endpoint.kwargs and endpoint.method == "get":
            assert query["channelId"] == "c"
        if endpoint.sdk == "posts.list":
            assert query.get_list("status") == ["failed", "draft"]
