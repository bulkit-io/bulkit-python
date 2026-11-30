from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from pydantic import TypeAdapter

from bulkit._base_client import AsyncAPIClient, SyncAPIClient
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, Query, RequestOptions, Timeout
from bulkit.types.tag import Tag

__all__ = ["AsyncTags", "AsyncTagsWithRawResponse", "Tags", "TagsWithRawResponse"]

_TAGS_ADAPTER: TypeAdapter[list[Tag]] = TypeAdapter(list[Tag])


class Tags(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = TagsWithRawResponse(self)

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Tag]:
        return self._with_raw_response.list(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class TagsWithRawResponse:
    def __init__(self, resource: Tags) -> None:
        self._resource = resource
        self._client = resource._client

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Tag]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET", "/tags", cast_to=_TAGS_ADAPTER, query=None, json_body=None, options=options
        )


class AsyncTags(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncTagsWithRawResponse(self)

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Tag]:
        return (
            await self._with_raw_response.list(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncTagsWithRawResponse:
    def __init__(self, resource: AsyncTags) -> None:
        self._resource = resource
        self._client = resource._client

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Tag]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET", "/tags", cast_to=_TAGS_ADAPTER, query=None, json_body=None, options=options
        )
