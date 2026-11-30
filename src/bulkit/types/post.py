from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Union

from typing_extensions import NotRequired, TypeAlias, TypedDict

from bulkit._types import NOT_GIVEN, NotGiven, NotGivenOr

from ._base import BulkitModel
from .shared import (
    ChannelOperationOutcome,
    MediaUserTag,
    PlatformId,
    PostIntent,
    PostStatus,
)
from .shared import (
    MediaUserTagParam as MediaUserTagParam,
)
from .tag import Tag


class Attachment(BulkitModel):
    id: str
    url: str
    file_name: str
    mime_type: str
    size: int
    alt_text: str | None


class CreatePostBlockParam(TypedDict):
    content: NotRequired[str]
    media_ids: NotRequired[Sequence[str]]
    media_alt_text: NotRequired[Mapping[str, str]]
    media_user_tags: NotRequired[Mapping[str, Sequence[MediaUserTagParam]]]


class CreatePostChannelParam(TypedDict):
    channel_id: str
    title: NotRequired[str]
    post_type: NotRequired[str]
    options: NotRequired[Mapping[str, Union[str, Sequence[str]]]]
    blocks: Sequence[CreatePostBlockParam]


class CreatePostRequest(TypedDict):
    intent: PostIntent
    scheduled_at: NotRequired[str]
    channels: Sequence[CreatePostChannelParam]
    tag_ids: NotRequired[Sequence[str]]


class PostBlock(BulkitModel):
    content: str
    media: list[Attachment]
    media_user_tags: dict[str, list[MediaUserTag]]
    remote_url: str | None


class PostChannel(BulkitModel):
    channel_id: str | None
    platform: PlatformId | None
    title: str | None = None
    post_type: str | None = None
    options: dict[str, Union[str, list[str]]] | None = None
    status: PostStatus
    error: str | None
    published_at: str | None
    remote_url: str | None
    blocks: list[PostBlock]


class Post(BulkitModel):
    id: str
    status: PostStatus
    scheduled_at: str | None
    published_at: str | None
    channels: list[PostChannel]
    tags: list[Tag]
    created_at: str
    updated_at: str


class PostMetricReading(BulkitModel):
    captured_at: str
    values: dict[str, int]


class PostMetricsChannel(BulkitModel):
    channel_id: str | None
    platform: PlatformId | None
    metrics: list[str]
    readings: list[PostMetricReading]


class PostMetrics(BulkitModel):
    post_id: str
    metrics: list[str]
    channels: list[PostMetricsChannel]


class PostPage(BulkitModel):
    data: list[Post]
    next_cursor: str | None
    has_more: bool


class RetractResult(BulkitModel):
    removed: list[ChannelOperationOutcome]
    remaining: list[ChannelOperationOutcome]


class RevisePostBlockParam(TypedDict):
    content: NotRequired[str]


class RevisePostChannelParam(TypedDict):
    channel_id: str
    title: NotRequired[str]
    options: NotRequired[Mapping[str, Union[str, Sequence[str]]]]
    blocks: Sequence[RevisePostBlockParam]


class RevisePostRequest(TypedDict):
    channels: Sequence[RevisePostChannelParam]


class ReviseResult(BulkitModel):
    revised: list[ChannelOperationOutcome]
    unchanged: list[ChannelOperationOutcome]


CreatePostBlock: TypeAlias = CreatePostBlockParam


CreatePostChannel: TypeAlias = CreatePostChannelParam


RevisePostBlock: TypeAlias = RevisePostBlockParam


RevisePostChannel: TypeAlias = RevisePostChannelParam


def _serialize_struct(
    value: Mapping[str, Any],
    aliases: Mapping[str, str],
) -> dict[str, Any]:
    """Serialize a known struct while keeping user-controlled map keys intact."""
    unexpected = [key for key in value if key not in aliases]
    if unexpected:
        snake_case_keys = {alias: key for key, alias in aliases.items()}
        details: list[str] = []
        for key in unexpected:
            detail = repr(key)
            if key in snake_case_keys:
                detail += f" (did you mean {snake_case_keys[key]!r}?)"
            details.append(detail)
        expected = ", ".join(repr(key) for key in aliases)
        raise ValueError(
            f"Unexpected key(s) in request payload: {', '.join(details)}. Expected keys: {expected}"
        )
    result: dict[str, Any] = {}
    for key, alias in aliases.items():
        item = value.get(key, NOT_GIVEN)
        if isinstance(item, NotGiven):
            continue
        if key == "blocks":
            item = [
                _serialize_struct(
                    block,
                    _REVISE_BLOCK_ALIASES if aliases is _REVISE_CHANNEL_ALIASES else _BLOCK_ALIASES,
                )
                for block in item
                if not isinstance(block, NotGiven)
            ]
        elif key == "media_user_tags":
            item = {
                media_id: [
                    _serialize_struct(tag, _USER_TAG_ALIASES)
                    for tag in tags
                    if not isinstance(tag, NotGiven)
                ]
                for media_id, tags in item.items()
                if not isinstance(tags, NotGiven)
            }
        elif key in ("options", "media_alt_text"):
            item = {
                map_key: list(map_value) if not isinstance(map_value, str) else map_value
                for map_key, map_value in item.items()
                if not isinstance(map_value, NotGiven)
            }
        elif key == "media_ids":
            item = [entry for entry in item if not isinstance(entry, NotGiven)]
        result[alias] = item
    return result


_BLOCK_ALIASES = {
    "content": "content",
    "media_ids": "mediaIds",
    "media_alt_text": "mediaAltText",
    "media_user_tags": "mediaUserTags",
}
_REVISE_BLOCK_ALIASES = {"content": "content"}
_USER_TAG_ALIASES = {"username": "username", "x": "x", "y": "y"}
_CREATE_CHANNEL_ALIASES = {
    "channel_id": "channelId",
    "blocks": "blocks",
    "title": "title",
    "post_type": "postType",
    "options": "options",
}
_REVISE_CHANNEL_ALIASES = {
    "channel_id": "channelId",
    "blocks": "blocks",
    "title": "title",
    "options": "options",
}


def serialize_create_post_body(
    *,
    intent: PostIntent,
    channels: Sequence[CreatePostChannelParam],
    scheduled_at: NotGivenOr[str] = NOT_GIVEN,
    tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
) -> dict[str, Any]:
    """Build a create/update payload using only the API's structural aliases."""
    result: dict[str, Any] = {
        "intent": intent,
        "channels": [_serialize_struct(channel, _CREATE_CHANNEL_ALIASES) for channel in channels],
    }
    if not isinstance(scheduled_at, NotGiven):
        result["scheduledAt"] = scheduled_at
    if not isinstance(tag_ids, NotGiven):
        result["tagIds"] = list(tag_ids)
    return result


def serialize_revise_post_body(
    *,
    channels: Sequence[RevisePostChannelParam],
) -> dict[str, Any]:
    """Build a revision payload without changing arbitrary option names."""
    return {
        "channels": [_serialize_struct(channel, _REVISE_CHANNEL_ALIASES) for channel in channels],
    }
