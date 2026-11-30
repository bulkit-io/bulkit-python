from __future__ import annotations

from typing import Literal, Union

from typing_extensions import NotRequired, TypeAlias, TypedDict

from ._base import BulkitModel

PlatformId: TypeAlias = Union[
    Literal[
        "x",
        "linkedin",
        "linkedin_page",
        "instagram",
        "facebook",
        "threads",
        "tiktok",
        "youtube",
        "vimeo",
        "pinterest",
        "bluesky",
        "reddit",
    ],
    str,
]
PostStatus: TypeAlias = Union[
    Literal["draft", "scheduled", "publishing", "published", "partially_published", "failed"], str
]
ChannelMetricsStatus: TypeAlias = Union[Literal["reporting", "needs-reconnect", "unsupported"], str]
ChannelFeatureStatus: TypeAlias = Union[Literal["available", "needs-reconnect", "unsupported"], str]
MediaKind: TypeAlias = Union[Literal["image", "video", "document", "caption"], str]
UsagePlan: TypeAlias = Union[Literal["free", "pro", "enterprise"], str]
InsightFormatKind: TypeAlias = Union[Literal["text", "image", "video"], str]
InsightThreadKind: TypeAlias = Union[Literal["single", "thread"], str]
WebhookEndpointStatus: TypeAlias = Union[Literal["enabled", "disabled"], str]
WebhookDeliveryStatus: TypeAlias = Union[Literal["pending", "succeeded", "failed"], str]
WebhookEventType: TypeAlias = Union[
    Literal[
        "post.published",
        "post.failed",
        "post.partially_failed",
        "channel.needs_reconnect",
        "webhook.test",
    ],
    str,
]
PlatformParam: TypeAlias = Literal[
    "x",
    "linkedin",
    "linkedin_page",
    "instagram",
    "facebook",
    "threads",
    "tiktok",
    "youtube",
    "vimeo",
    "pinterest",
    "bluesky",
    "reddit",
]
PostIntent: TypeAlias = Literal["draft", "schedule", "now"]
PostListStatus: TypeAlias = Literal["draft", "scheduled", "publishing", "published", "failed"]
WebhookSubscribableEvent: TypeAlias = Literal[
    "post.published", "post.failed", "post.partially_failed", "channel.needs_reconnect"
]


class MediaKindLimits(BulkitModel):
    max_count: int | None
    max_bytes: int | None
    alone: bool
    min_aspect_ratio: float | None
    max_aspect_ratio: float | None
    max_pixels: int | None


class MediaPerKindLimits(BulkitModel):
    image: MediaKindLimits | None
    video: MediaKindLimits | None
    document: MediaKindLimits | None
    caption: MediaKindLimits | None


class MediaTypeLimits(BulkitModel):
    max_bytes: int | None
    max_count: int | None
    alone: bool
    noun: str | None


class MediaLimits(BulkitModel):
    max_duration_seconds: float | None
    min_duration_seconds: float | None
    min_aspect_ratio: float | None
    max_aspect_ratio: float | None
    max_pixels: int | None
    duration_is_per_account: bool
    per_kind: MediaPerKindLimits | None
    per_type: dict[str, MediaTypeLimits] | None


class OptionChoice(BulkitModel):
    value: str
    label: str
    help: str | None = None


class MediaUserTag(BulkitModel):
    username: str
    x: float | None = None
    y: float | None = None


class MediaUserTagParam(TypedDict):
    username: str
    x: NotRequired[float]
    y: NotRequired[float]


class ChannelOperationOutcome(BulkitModel):
    channel_id: str | None = None
    platform: PlatformId | None = None
    reason: str | None = None
