from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Annotated, Any, Literal, Union, cast

from pydantic import Discriminator, Tag, TypeAdapter
from typing_extensions import NotRequired, TypeAlias, TypedDict

from ._base import BulkitModel
from .channel import Channel
from .post import Post
from .shared import (
    PlatformId,
    WebhookDeliveryStatus,
    WebhookEndpointStatus,
    WebhookEventType,
    WebhookSubscribableEvent,
)


class CreateWebhookRequest(TypedDict):
    url: str
    description: NotRequired[str]
    events: Sequence[WebhookSubscribableEvent]


class WebhookEndpoint(BulkitModel):
    id: str
    url: str
    description: str | None
    events: list[WebhookEventType]
    status: WebhookEndpointStatus
    disabled_reason: str | None
    disabled_at: str | None
    secret_last4: str
    created_at: str
    updated_at: str


class IssuedWebhookEndpoint(BulkitModel):
    secret: str
    endpoint: WebhookEndpoint


class UpdateWebhookRequest(TypedDict):
    url: NotRequired[str]
    description: NotRequired[str]
    events: NotRequired[Sequence[WebhookSubscribableEvent]]
    enabled: NotRequired[bool]


class WebhookChannelData(BulkitModel):
    channel: Channel
    reason: str


class WebhookDelivery(BulkitModel):
    id: str
    event_id: str
    event_type: WebhookEventType
    endpoint_id: str
    status: WebhookDeliveryStatus
    attempts: int
    response_status: int | None
    error: str | None
    duration_ms: int | None
    last_attempt_at: str | None
    created_at: str


class WebhookDeliveryPage(BulkitModel):
    data: list[WebhookDelivery]
    next_cursor: str | None
    has_more: bool


class WebhookPostData(BulkitModel):
    post: Post
    channel_id: str | None
    platform: PlatformId | None
    blocks_published: int
    blocks_total: int
    error: str | None


class WebhookTestResult(BulkitModel):
    ok: bool
    response_status: int | None
    error: str | None
    duration_ms: int


class WebhookPostEvent(BulkitModel):
    id: str
    type: Literal["post.published", "post.failed", "post.partially_failed"]
    created_at: str
    data: WebhookPostData


class WebhookChannelNeedsReconnectEvent(BulkitModel):
    id: str
    type: Literal["channel.needs_reconnect"]
    created_at: str
    data: WebhookChannelData


class WebhookTestEvent(BulkitModel):
    id: str
    type: Literal["webhook.test"]
    created_at: str
    data: Any


class UnknownWebhookEvent(BulkitModel):
    id: str
    type: str
    created_at: str
    data: Any


def _webhook_event_discriminator(v: Any) -> str:
    event_type = (
        cast(Mapping[str, Any], v).get("type")
        if isinstance(v, Mapping)
        else getattr(v, "type", None)
    )
    if event_type in ("post.published", "post.failed", "post.partially_failed"):
        return "post"
    if event_type == "channel.needs_reconnect":
        return "channel"
    if event_type == "webhook.test":
        return "test"
    return "unknown"


WebhookEvent: TypeAlias = Annotated[
    Union[
        Annotated[WebhookPostEvent, Tag("post")],
        Annotated[WebhookChannelNeedsReconnectEvent, Tag("channel")],
        Annotated[WebhookTestEvent, Tag("test")],
        Annotated[UnknownWebhookEvent, Tag("unknown")],
    ],
    Discriminator(_webhook_event_discriminator),
]
WEBHOOK_EVENT_ADAPTER: TypeAdapter[WebhookEvent] = TypeAdapter(cast(Any, WebhookEvent))
