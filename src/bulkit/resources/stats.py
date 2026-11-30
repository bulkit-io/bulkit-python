from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from collections.abc import Sequence

from bulkit._base_client import AsyncAPIClient, SyncAPIClient
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, NotGivenOr, Query, RequestOptions, Timeout
from bulkit.types.shared import PlatformParam
from bulkit.types.stats import Stats, StatsInsights

__all__ = [
    "AsyncStatsResource",
    "AsyncStatsResourceWithRawResponse",
    "StatsResource",
    "StatsResourceWithRawResponse",
]


class StatsResource(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = StatsResourceWithRawResponse(self)

    def retrieve(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Stats:
        return self._with_raw_response.retrieve(
            from_=from_,
            to=to,
            timezone=timezone,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def insights(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        platform: NotGivenOr[Sequence[PlatformParam]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> StatsInsights:
        return self._with_raw_response.insights(
            from_=from_,
            to=to,
            timezone=timezone,
            channel=channel,
            platform=platform,
            tag=tag,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class StatsResourceWithRawResponse:
    def __init__(self, resource: StatsResource) -> None:
        self._resource = resource
        self._client = resource._client

    def retrieve(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Stats]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            "/stats",
            cast_to=Stats,
            query={"from": from_, "to": to, "timezone": timezone},
            json_body=None,
            options=options,
        )

    def insights(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        platform: NotGivenOr[Sequence[PlatformParam]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[StatsInsights]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            "/stats/insights",
            cast_to=StatsInsights,
            query={
                "from": from_,
                "to": to,
                "timezone": timezone,
                "channel": channel,
                "platform": platform,
                "tag": tag,
            },
            json_body=None,
            options=options,
        )


class AsyncStatsResource(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncStatsResourceWithRawResponse(self)

    async def retrieve(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Stats:
        return (
            await self._with_raw_response.retrieve(
                from_=from_,
                to=to,
                timezone=timezone,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def insights(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        platform: NotGivenOr[Sequence[PlatformParam]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> StatsInsights:
        return (
            await self._with_raw_response.insights(
                from_=from_,
                to=to,
                timezone=timezone,
                channel=channel,
                platform=platform,
                tag=tag,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncStatsResourceWithRawResponse:
    def __init__(self, resource: AsyncStatsResource) -> None:
        self._resource = resource
        self._client = resource._client

    async def retrieve(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Stats]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            "/stats",
            cast_to=Stats,
            query={"from": from_, "to": to, "timezone": timezone},
            json_body=None,
            options=options,
        )

    async def insights(
        self,
        *,
        from_: str,
        to: str,
        timezone: NotGivenOr[str] = NOT_GIVEN,
        channel: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        platform: NotGivenOr[Sequence[PlatformParam]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[StatsInsights]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            "/stats/insights",
            cast_to=StatsInsights,
            query={
                "from": from_,
                "to": to,
                "timezone": timezone,
                "channel": channel,
                "platform": platform,
                "tag": tag,
            },
            json_body=None,
            options=options,
        )
