from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from collections.abc import Mapping, Sequence

from pydantic import TypeAdapter

from bulkit._base_client import AsyncAPIClient, SyncAPIClient, encode_path_param
from bulkit._pagination import AsyncCursorPage, AsyncPaginator, SyncCursorPage
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, NotGivenOr, Query, RequestOptions, Timeout
from bulkit.types.shared import WebhookSubscribableEvent
from bulkit.types.webhook import (
    IssuedWebhookEndpoint,
    WebhookDelivery,
    WebhookEndpoint,
    WebhookEvent,
    WebhookTestResult,
)
from bulkit.webhooks import verify_webhook

__all__ = ["AsyncWebhooks", "AsyncWebhooksWithRawResponse", "Webhooks", "WebhooksWithRawResponse"]

_WEBHOOKS_ADAPTER: TypeAdapter[list[WebhookEndpoint]] = TypeAdapter(list[WebhookEndpoint])


class Webhooks(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = WebhooksWithRawResponse(self)

    def create(
        self,
        *,
        url: str,
        events: Sequence[WebhookSubscribableEvent],
        description: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> IssuedWebhookEndpoint:
        return self._with_raw_response.create(
            url=url,
            events=events,
            description=description,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def retrieve(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> WebhookEndpoint:
        return self._with_raw_response.retrieve(
            webhook_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[WebhookEndpoint]:
        return self._with_raw_response.list(
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def update(
        self,
        webhook_id: str,
        *,
        url: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        events: NotGivenOr[Sequence[WebhookSubscribableEvent]] = NOT_GIVEN,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> WebhookEndpoint:
        return self._with_raw_response.update(
            webhook_id,
            url=url,
            description=description,
            events=events,
            enabled=enabled,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def delete(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> None:
        return self._with_raw_response.delete(
            webhook_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def deliveries(
        self,
        webhook_id: str,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> SyncCursorPage[WebhookDelivery]:
        return self._with_raw_response.deliveries(
            webhook_id,
            cursor=cursor,
            limit=limit,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def roll_secret(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> IssuedWebhookEndpoint:
        return self._with_raw_response.roll_secret(
            webhook_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def test(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> WebhookTestResult:
        return self._with_raw_response.test(
            webhook_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def unwrap(
        self,
        payload: str | bytes,
        headers: Mapping[str, str | Sequence[str]],
        *,
        secret: str,
        tolerance_seconds: int | None = 300,
    ) -> WebhookEvent:
        return verify_webhook(payload, headers, secret=secret, tolerance_seconds=tolerance_seconds)


class WebhooksWithRawResponse:
    def __init__(self, resource: Webhooks) -> None:
        self._resource = resource
        self._client = resource._client

    def create(
        self,
        *,
        url: str,
        events: Sequence[WebhookSubscribableEvent],
        description: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[IssuedWebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            "/webhooks",
            cast_to=IssuedWebhookEndpoint,
            query=None,
            json_body={"url": url, "events": list(events), "description": description},
            options=options,
        )

    def retrieve(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=WebhookEndpoint,
            query=None,
            json_body=None,
            options=options,
        )

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[WebhookEndpoint]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            "/webhooks",
            cast_to=_WEBHOOKS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )

    def update(
        self,
        webhook_id: str,
        *,
        url: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        events: NotGivenOr[Sequence[WebhookSubscribableEvent]] = NOT_GIVEN,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "PUT",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=WebhookEndpoint,
            query=None,
            json_body={
                "url": url,
                "description": description,
                "events": events if isinstance(events, NotGiven) else list(events),
                "enabled": enabled,
            },
            options=options,
        )

    def delete(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[None]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "DELETE",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=type(None),
            query=None,
            json_body=None,
            options=options,
        )

    def deliveries(
        self,
        webhook_id: str,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[SyncCursorPage[WebhookDelivery]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list_raw(
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/deliveries",
            item_type=WebhookDelivery,
            query={"cursor": cursor, "limit": limit},
            options=options,
        )

    def roll_secret(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[IssuedWebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/roll-secret",
            cast_to=IssuedWebhookEndpoint,
            query=None,
            json_body=None,
            options=options,
        )

    def test(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookTestResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/test",
            cast_to=WebhookTestResult,
            query=None,
            json_body=None,
            options=options,
        )


class AsyncWebhooks(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncWebhooksWithRawResponse(self)

    async def create(
        self,
        *,
        url: str,
        events: Sequence[WebhookSubscribableEvent],
        description: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> IssuedWebhookEndpoint:
        return (
            await self._with_raw_response.create(
                url=url,
                events=events,
                description=description,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def retrieve(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> WebhookEndpoint:
        return (
            await self._with_raw_response.retrieve(
                webhook_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> list[WebhookEndpoint]:
        return (
            await self._with_raw_response.list(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def update(
        self,
        webhook_id: str,
        *,
        url: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        events: NotGivenOr[Sequence[WebhookSubscribableEvent]] = NOT_GIVEN,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> WebhookEndpoint:
        return (
            await self._with_raw_response.update(
                webhook_id,
                url=url,
                description=description,
                events=events,
                enabled=enabled,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def delete(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> None:
        return (
            await self._with_raw_response.delete(
                webhook_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    def deliveries(
        self,
        webhook_id: str,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> AsyncPaginator[WebhookDelivery]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list(
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/deliveries",
            item_type=WebhookDelivery,
            query={"cursor": cursor, "limit": limit},
            options=options,
        )

    async def roll_secret(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> IssuedWebhookEndpoint:
        return (
            await self._with_raw_response.roll_secret(
                webhook_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def test(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> WebhookTestResult:
        return (
            await self._with_raw_response.test(
                webhook_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    def unwrap(
        self,
        payload: str | bytes,
        headers: Mapping[str, str | Sequence[str]],
        *,
        secret: str,
        tolerance_seconds: int | None = 300,
    ) -> WebhookEvent:
        return verify_webhook(payload, headers, secret=secret, tolerance_seconds=tolerance_seconds)


class AsyncWebhooksWithRawResponse:
    def __init__(self, resource: AsyncWebhooks) -> None:
        self._resource = resource
        self._client = resource._client

    async def create(
        self,
        *,
        url: str,
        events: Sequence[WebhookSubscribableEvent],
        description: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[IssuedWebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            "/webhooks",
            cast_to=IssuedWebhookEndpoint,
            query=None,
            json_body={"url": url, "events": list(events), "description": description},
            options=options,
        )

    async def retrieve(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=WebhookEndpoint,
            query=None,
            json_body=None,
            options=options,
        )

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[list[WebhookEndpoint]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            "/webhooks",
            cast_to=_WEBHOOKS_ADAPTER,
            query=None,
            json_body=None,
            options=options,
        )

    async def update(
        self,
        webhook_id: str,
        *,
        url: NotGivenOr[str] = NOT_GIVEN,
        description: NotGivenOr[str] = NOT_GIVEN,
        events: NotGivenOr[Sequence[WebhookSubscribableEvent]] = NOT_GIVEN,
        enabled: NotGivenOr[bool] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "PUT",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=WebhookEndpoint,
            query=None,
            json_body={
                "url": url,
                "description": description,
                "events": events if isinstance(events, NotGiven) else list(events),
                "enabled": enabled,
            },
            options=options,
        )

    async def delete(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[None]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "DELETE",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}",
            cast_to=type(None),
            query=None,
            json_body=None,
            options=options,
        )

    async def deliveries(
        self,
        webhook_id: str,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[AsyncCursorPage[WebhookDelivery]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._get_api_list_raw(
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/deliveries",
            item_type=WebhookDelivery,
            query={"cursor": cursor, "limit": limit},
            options=options,
        )

    async def roll_secret(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[IssuedWebhookEndpoint]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/roll-secret",
            cast_to=IssuedWebhookEndpoint,
            query=None,
            json_body=None,
            options=options,
        )

    async def test(
        self,
        webhook_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[WebhookTestResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/webhooks/{encode_path_param(webhook_id, 'webhook_id')}/test",
            cast_to=WebhookTestResult,
            query=None,
            json_body=None,
            options=options,
        )
