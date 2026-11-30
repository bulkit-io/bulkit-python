from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from pydantic import TypeAdapter

from bulkit._base_client import AsyncAPIClient, SyncAPIClient, encode_path_param
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, NotGivenOr, Query, RequestOptions, Timeout
from bulkit.types.channel import Channel, ChannelCapabilities, OptionChoices
from bulkit.types.shared import OptionChoice

__all__ = ["AsyncChannels", "AsyncChannelsWithRawResponse", "Channels", "ChannelsWithRawResponse"]

_CHANNELS_ADAPTER: TypeAdapter[list[Channel]] = TypeAdapter(list[Channel])
_OPTION_CHOICES_ADAPTER: TypeAdapter[OptionChoices] = TypeAdapter(list[OptionChoice])


class Channels(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = ChannelsWithRawResponse(self)

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Channel]:
        return self._with_raw_response.list(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def capabilities(
        self,
        channel_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> ChannelCapabilities:
        return self._with_raw_response.capabilities(
            channel_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def option_choices(
        self,
        channel_id: str,
        key: str,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        value: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> OptionChoices:
        return self._with_raw_response.option_choices(
            channel_id,
            key,
            q=q,
            value=value,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class ChannelsWithRawResponse:
    def __init__(self, resource: Channels) -> None:
        self._resource = resource
        self._client = resource._client

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Channel]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            "/channels",
            cast_to=_CHANNELS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )

    def capabilities(
        self,
        channel_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[ChannelCapabilities]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            f"/channels/{encode_path_param(channel_id, 'channel_id')}/capabilities",
            cast_to=ChannelCapabilities,
            query=None,
            json_body=None,
            options=options,
        )

    def option_choices(
        self,
        channel_id: str,
        key: str,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        value: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[OptionChoices]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            f"/channels/{encode_path_param(channel_id, 'channel_id')}/options/{encode_path_param(key, 'key')}/choices",
            cast_to=_OPTION_CHOICES_ADAPTER,
            query={"q": q, "value": value},
            json_body=None,
            options=options,
        )


class AsyncChannels(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncChannelsWithRawResponse(self)

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[Channel]:
        return (
            await self._with_raw_response.list(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def capabilities(
        self,
        channel_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> ChannelCapabilities:
        return (
            await self._with_raw_response.capabilities(
                channel_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def option_choices(
        self,
        channel_id: str,
        key: str,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        value: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> OptionChoices:
        return (
            await self._with_raw_response.option_choices(
                channel_id,
                key,
                q=q,
                value=value,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncChannelsWithRawResponse:
    def __init__(self, resource: AsyncChannels) -> None:
        self._resource = resource
        self._client = resource._client

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[Channel]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            "/channels",
            cast_to=_CHANNELS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )

    async def capabilities(
        self,
        channel_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[ChannelCapabilities]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            f"/channels/{encode_path_param(channel_id, 'channel_id')}/capabilities",
            cast_to=ChannelCapabilities,
            query=None,
            json_body=None,
            options=options,
        )

    async def option_choices(
        self,
        channel_id: str,
        key: str,
        *,
        q: NotGivenOr[str] = NOT_GIVEN,
        value: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[OptionChoices]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            f"/channels/{encode_path_param(channel_id, 'channel_id')}/options/{encode_path_param(key, 'key')}/choices",
            cast_to=_OPTION_CHOICES_ADAPTER,
            query={"q": q, "value": value},
            json_body=None,
            options=options,
        )
