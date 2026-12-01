from __future__ import annotations

from typing import Literal, Union

from ._base import BulkitModel
from .shared import MediaKind, MediaLimits, OptionChoice, PlatformId


class PlatformUserTagLimits(BulkitModel):
    max_items: int
    kinds: list[MediaKind]
    positioned: bool


class PlatformTitleLimits(BulkitModel):
    max_characters: int
    label: str
    required: bool
    stands_alone: bool


class PlatformOptionDefinitionMedia(BulkitModel):
    mime_types: list[str]
    max_bytes: int | None


class PlatformOptionDefinitionRulesOut(BulkitModel):
    key: str
    values: list[str] | None
    reason: str


class PlatformOptionDefinitionRequires(BulkitModel):
    key: str
    reason: str


class PlatformOptionDefinitionRequiredWithMedia(BulkitModel):
    kind: MediaKind
    reason: str


class PlatformOptionDefinitionRequiresAnyOf(BulkitModel):
    keys: list[str]
    reason: str


class PlatformOptionDefinition(BulkitModel):
    key: str
    label: str
    type: Union[Literal["text", "url", "choice", "boolean", "list", "media", "search"], str]
    required: bool
    help: str | None
    help_when_on: str | None
    max_characters: int | None
    min_items: int | None
    max_items: int | None
    media: PlatformOptionDefinitionMedia | None
    choices: list[OptionChoice] | None
    rules_out: list[PlatformOptionDefinitionRulesOut]
    rules_out_media: str | None
    requires: list[PlatformOptionDefinitionRequires]
    required_with_media: PlatformOptionDefinitionRequiredWithMedia | None
    revealed_by: str | None
    requires_any_of: PlatformOptionDefinitionRequiresAnyOf | None


class PlatformRemoteEditLimits(BulkitModel):
    fields: list[Union[Literal["content", "title", "options"], str]]
    window_ms: int | None


class PlatformLimits(BulkitModel):
    max_characters: int
    max_characters_per_account: int | None = None
    url_weight: int | None = None
    max_media: int
    max_media_on_continuation: int
    max_reply_characters: int | None = None
    max_blocks: int
    requires_media: bool
    accepted_mime_types: list[str]
    supports_alt_text: bool
    user_tags: PlatformUserTagLimits | None = None
    publishes_content: bool
    title: PlatformTitleLimits | None
    options: list[PlatformOptionDefinition]
    media: MediaLimits | None
    remote_edit: PlatformRemoteEditLimits | None
    supports_remote_delete: bool


class PostType(BulkitModel):
    key: str
    label: str
    help: str | None
    limits: PlatformLimits


class Platform(BulkitModel):
    id: PlatformId
    name: str
    limits: PlatformLimits
    post_types: list[PostType]
    continuation_noun: str
    deletes_data_on_disconnect: bool = False
