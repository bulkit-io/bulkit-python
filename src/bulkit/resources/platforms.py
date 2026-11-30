from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from pydantic import TypeAdapter

from bulkit._base_client import AsyncAPIClient, SyncAPIClient
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, Query, RequestOptions, Timeout
from bulkit.types.platform import Platform

__all__ = [
    "AsyncPlatforms",
    "AsyncPlatformsWithRawResponse",
    "Platforms",
    "PlatformsWithRawResponse",
]

_PLATFORMS_ADAPTER: TypeAdapter[list[Platform]] = TypeAdapter(list[Platform])


class Platforms(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = PlatformsWithRawResponse(self)

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Platform]:
        return self._with_raw_response.list(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class PlatformsWithRawResponse:
    def __init__(self, resource: Platforms) -> None:
        self._resource = resource
        self._client = resource._client

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Platform]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            "/platforms",
            cast_to=_PLATFORMS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )


class AsyncPlatforms(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncPlatformsWithRawResponse(self)

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Platform]:
        return (
            await self._with_raw_response.list(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncPlatformsWithRawResponse:
    def __init__(self, resource: AsyncPlatforms) -> None:
        self._resource = resource
        self._client = resource._client

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Platform]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            "/platforms",
            cast_to=_PLATFORMS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )
