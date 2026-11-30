from __future__ import annotations

from typing import Any

import httpx
import pytest
import respx

from bulkit import BulkitError
from conftest import BASE, HEADERS, method, payload, resolve

PAGES: list[tuple[str, str, str, tuple[str, ...], dict[str, str]]] = [
    ("posts.list", "/posts", "Post", (), {}),
    ("posts.comments.list", "/posts/p/comments", "Comment", ("p",), {"channel_id": "c"}),
    ("media.list", "/media", "MediaItem", (), {}),
    ("webhooks.deliveries", "/webhooks/w/deliveries", "WebhookDelivery", ("w",), {}),
]


@pytest.mark.parametrize("endpoint,path,model,args,kwargs", PAGES)
@pytest.mark.parametrize("style", ["direct", "pages", "manual", "raw"])
async def test_pagination(
    client: Any,
    asynchronous: bool,
    endpoint: str,
    path: str,
    model: str,
    args: tuple[str, ...],
    kwargs: dict[str, str],
    style: str,
) -> None:
    seen: list[str | None] = []

    def respond(request: httpx.Request) -> httpx.Response:
        cursor = request.url.params.get("cursor")
        seen.append(cursor)
        if "comments" in endpoint:
            assert request.url.params["channelId"] == "c"
        data = (
            [] if cursor == "cur_2" else [payload(model, id="first" if cursor is None else "last")]
        )
        body: dict[str, Any] = {
            "data": data,
            "nextCursor": "cur_2" if cursor is None else "cur_3" if cursor == "cur_2" else None,
        }
        if "comments" not in endpoint:
            body["hasMore"] = cursor != "cur_3"
        return httpx.Response(200, json=body, headers=HEADERS)

    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + path).mock(side_effect=respond)
        initial = method(client.with_raw_response if style == "raw" else client, endpoint)(
            *args, **kwargs
        )
        if style == "direct":
            ids = (
                [item.id async for item in initial]
                if asynchronous
                else [item.id for item in initial]
            )
        else:
            page = await resolve(initial)
            if style == "raw":
                assert page.request_id == "req_test"
                assert page.rate_limit.remaining == 99
                assert page.http_response.status_code == 200
                page = page.parse()
            if "comments" in endpoint:
                assert page.has_more is None
            if style == "pages":
                pages = (
                    [p async for p in page.iter_pages()]
                    if asynchronous
                    else list(page.iter_pages())
                )
                assert [len(p.data) for p in pages] == [1, 0, 1]
                ids = [item.id for p in pages for item in p.data]
                page = pages[-1]
            else:
                ids = [item.id for item in page.data]
                while page.has_next_page():
                    page = await resolve(page.get_next_page())
                    ids.extend(item.id for item in page.data)
            assert not page.has_next_page()
            with pytest.raises(BulkitError, match="No next page"):
                await resolve(page.get_next_page())
        assert ids == ["first", "last"]
        assert seen == [None, "cur_2", "cur_3"]


@pytest.mark.parametrize("endpoint,path,model,args,kwargs", PAGES)
@pytest.mark.parametrize("body", [{"data": []}, [{"id": "m1"}]])
async def test_pagination_shape(
    client: Any,
    endpoint: str,
    path: str,
    model: str,
    args: tuple[str, ...],
    kwargs: dict[str, str],
    body: Any,
) -> None:
    with respx.mock(assert_all_called=True) as router:
        route = router.get(BASE + path).respond(200, json=body)
        if isinstance(body, list):
            with pytest.raises(BulkitError, match="paged response"):
                await resolve(method(client, endpoint)(*args, **kwargs))
        else:
            page = await resolve(method(client, endpoint)(*args, **kwargs))
            assert page.next_cursor is None
            assert not page.has_next_page()
        assert route.call_count == 1


async def test_extra_cursor_does_not_pin_subsequent_pages(client: Any) -> None:
    with respx.mock(assert_all_called=True) as router:
        first = router.get(BASE + "/posts", params={"cursor": "first", "limit": "2"}).respond(
            200, json={"data": [], "nextCursor": "second"}
        )
        last = router.get(BASE + "/posts", params={"cursor": "second", "limit": "2"}).respond(
            200, json={"data": [], "nextCursor": None}
        )
        page = await resolve(client.posts.list(extra_query={"cursor": "first", "limit": 2}))
        page = await resolve(page.get_next_page())
        assert not page.has_next_page()
        assert first.call_count == last.call_count == 1


async def test_invalid_page_item(client: Any) -> None:
    from bulkit import APIResponseValidationError

    with respx.mock(assert_all_called=True) as router:
        router.get(BASE + "/posts").respond(200, json={"data": [{"id": 12}], "nextCursor": None})
        with pytest.raises(APIResponseValidationError):
            await resolve(client.posts.list())
