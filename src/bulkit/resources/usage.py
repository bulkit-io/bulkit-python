from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from bulkit._base_client import AsyncAPIClient, SyncAPIClient
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, Query, RequestOptions, Timeout
from bulkit.types.usage import Usage

__all__ = [
    "AsyncUsageResource",
    "AsyncUsageResourceWithRawResponse",
    "UsageResource",
    "UsageResourceWithRawResponse",
]


class UsageResource(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = UsageResourceWithRawResponse(self)

    def retrieve(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Usage:
        return self._with_raw_response.retrieve(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class UsageResourceWithRawResponse:
    def __init__(self, resource: UsageResource) -> None:
        self._resource = resource
        self._client = resource._client

    def retrieve(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Usage]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET", "/usage", cast_to=Usage, query=None, json_body=None, options=options
        )


class AsyncUsageResource(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncUsageResourceWithRawResponse(self)

    async def retrieve(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Usage:
        return (
            await self._with_raw_response.retrieve(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncUsageResourceWithRawResponse:
    def __init__(self, resource: AsyncUsageResource) -> None:
        self._resource = resource
        self._client = resource._client

    async def retrieve(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Usage]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET", "/usage", cast_to=Usage, query=None, json_body=None, options=options
        )
