from __future__ import annotations

from typing_extensions import TypeAlias

from ._base import BulkitModel
from .shared import (
    ChannelFeatureStatus,
    ChannelMetricsStatus,
    MediaLimits,
    PlatformId,
)
from .shared import (
    OptionChoice as OptionChoice,
)


class Channel(BulkitModel):
    id: str
    platform: PlatformId
    name: str
    username: str | None
    needs_reconnect: bool
    revoked_at: str | None = None
    metrics_status: ChannelMetricsStatus
    manage_status: ChannelFeatureStatus
    continuation_status: ChannelFeatureStatus
    comments_status: ChannelFeatureStatus
    connected_at: str


class ChannelCapabilityOption(BulkitModel):
    key: str
    choices: list[OptionChoice] | None
    forced_value: str | None
    unavailable: bool
    required: bool
    reason: str | None


class ChannelAccount(BulkitModel):
    name: str | None
    avatar_url: str | None


class ChannelCapabilities(BulkitModel):
    options: list[ChannelCapabilityOption]
    max_characters: int | None
    media: MediaLimits | None
    account: ChannelAccount | None
    posting_paused: str | None


OptionChoices: TypeAlias = list[OptionChoice]
