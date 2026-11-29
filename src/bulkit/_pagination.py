from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable, Coroutine, Generator, Iterator
from typing import Any, Generic, TypeVar

import httpx

from bulkit._exceptions import BulkitError

__all__ = [
    "AsyncCursorPage",
    "AsyncPaginator",
    "SyncCursorPage",
    "build_async_cursor_page",
    "build_sync_cursor_page",
]

T = TypeVar("T")

_NO_NEXT_PAGE = "No next page; check has_next_page() before calling get_next_page()."


def _split_page_body(
    body: Any, http_response: httpx.Response
) -> tuple[list[Any], str | None, bool | None]:
    """Validate a ``{ data, nextCursor, hasMore? }`` body and return its raw parts.

    A server that predates paging for an endpoint answers with a bare array (or some other
    shape). Fail loudly rather than read a missing ``nextCursor`` as "another page" and
    re-request page one forever.
    """
    if not isinstance(body, dict) or not isinstance(body.get("data"), list):  # pyright: ignore[reportUnknownMemberType]
        url = _safe_url(http_response)
        raise BulkitError(
            f"Expected a paged response ({{ data, nextCursor }}) from {url}, but got something "
            "else. The server may be running an older API version."
        )
    raw: dict[str, Any] = body  # pyright: ignore[reportUnknownVariableType]
    items: list[Any] = raw["data"]
    next_cursor = raw.get("nextCursor")
    has_more = raw.get("hasMore")
    return (
        items,
        next_cursor if isinstance(next_cursor, str) else None,
        has_more if isinstance(has_more, bool) else None,
    )


def _safe_url(http_response: httpx.Response) -> str:
    try:
        return str(http_response.request.url.copy_with(query=None))
    except RuntimeError:
        return "the API"


class SyncCursorPage(Generic[T]):
    """One page of a cursor-paginated list.

    Iterate it to walk every item across every page, or page manually with
    :meth:`has_next_page` / :meth:`get_next_page`.
    """

    data: list[T]
    next_cursor: str | None
    """Opaque. Pass it back as ``cursor``; never parse or construct one."""
    has_more: bool | None
    http_response: httpx.Response

    def __init__(
        self,
        *,
        data: list[T],
        next_cursor: str | None,
        has_more: bool | None,
        http_response: httpx.Response,
        fetch_page: Callable[[str], SyncCursorPage[T]],
    ) -> None:
        self.data = data
        self.next_cursor = next_cursor
        self.has_more = has_more
        self.http_response = http_response
        self._fetch_page = fetch_page

    def has_next_page(self) -> bool:
        """A ``None`` ``next_cursor`` — not an empty ``data`` — is the end of the list."""
        return self.next_cursor is not None

    def get_next_page(self) -> SyncCursorPage[T]:
        if self.next_cursor is None:
            raise BulkitError(_NO_NEXT_PAGE)
        return self._fetch_page(self.next_cursor)

    def iter_pages(self) -> Iterator[SyncCursorPage[T]]:
        """Yield this page and every page after it."""
        page = self
        yield page
        while page.has_next_page():
            page = page.get_next_page()
            yield page

    def __iter__(self) -> Iterator[T]:
        for page in self.iter_pages():
            yield from page.data

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(data=<{len(self.data)} items>, "
            f"next_cursor={self.next_cursor!r}, has_more={self.has_more!r})"
        )


class AsyncCursorPage(Generic[T]):
    """One page of a cursor-paginated list (async).

    ``async for`` it to walk every item across every page, or page manually with
    :meth:`has_next_page` / :meth:`get_next_page`.
    """

    data: list[T]
    next_cursor: str | None
    """Opaque. Pass it back as ``cursor``; never parse or construct one."""
    has_more: bool | None
    http_response: httpx.Response

    def __init__(
        self,
        *,
        data: list[T],
        next_cursor: str | None,
        has_more: bool | None,
        http_response: httpx.Response,
        fetch_page: Callable[[str], Awaitable[AsyncCursorPage[T]]],
    ) -> None:
        self.data = data
        self.next_cursor = next_cursor
        self.has_more = has_more
        self.http_response = http_response
        self._fetch_page = fetch_page

    def has_next_page(self) -> bool:
        """A ``None`` ``next_cursor`` — not an empty ``data`` — is the end of the list."""
        return self.next_cursor is not None

    async def get_next_page(self) -> AsyncCursorPage[T]:
        if self.next_cursor is None:
            raise BulkitError(_NO_NEXT_PAGE)
        return await self._fetch_page(self.next_cursor)

    async def iter_pages(self) -> AsyncIterator[AsyncCursorPage[T]]:
        """Yield this page and every page after it."""
        page = self
        yield page
        while page.has_next_page():
            page = await page.get_next_page()
            yield page

    async def __aiter__(self) -> AsyncIterator[T]:
        async for page in self.iter_pages():
            for item in page.data:
                yield item

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(data=<{len(self.data)} items>, "
            f"next_cursor={self.next_cursor!r}, has_more={self.has_more!r})"
        )


class AsyncPaginator(Generic[T]):
    """Awaitable for the first page, and directly async-iterable over every item.

    ```python
    page = await client.posts.list()          # AsyncCursorPage[Post]
    async for post in client.posts.list():    # every Post, across every page
        ...
    ```
    """

    def __init__(
        self, fetch_first_page: Callable[[], Coroutine[Any, Any, AsyncCursorPage[T]]]
    ) -> None:
        self._fetch_first_page = fetch_first_page

    def __await__(self) -> Generator[Any, None, AsyncCursorPage[T]]:
        return self._fetch_first_page().__await__()

    async def __aiter__(self) -> AsyncIterator[T]:
        page = await self._fetch_first_page()
        async for item in page:
            yield item


def build_sync_cursor_page(
    body: Any,
    *,
    http_response: httpx.Response,
    parse_item: Callable[[Any], T],
    fetch_page: Callable[[str], SyncCursorPage[T]],
) -> SyncCursorPage[T]:
    """Validate a decoded page body and build a :class:`SyncCursorPage` from it."""
    items, next_cursor, has_more = _split_page_body(body, http_response)
    return SyncCursorPage(
        data=[parse_item(item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
        http_response=http_response,
        fetch_page=fetch_page,
    )


def build_async_cursor_page(
    body: Any,
    *,
    http_response: httpx.Response,
    parse_item: Callable[[Any], T],
    fetch_page: Callable[[str], Awaitable[AsyncCursorPage[T]]],
) -> AsyncCursorPage[T]:
    """Validate a decoded page body and build an :class:`AsyncCursorPage` from it."""
    items, next_cursor, has_more = _split_page_body(body, http_response)
    return AsyncCursorPage(
        data=[parse_item(item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
        http_response=http_response,
        fetch_page=fetch_page,
    )
