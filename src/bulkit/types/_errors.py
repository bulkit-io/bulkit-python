from __future__ import annotations

from typing import Literal, Union

from typing_extensions import TypeAlias

from ._base import BulkitModel

ApiErrorCode: TypeAlias = Union[
    Literal[
        "unauthorized",
        "forbidden",
        "invalid_request",
        "not_found",
        "conflict",
        "payload_too_large",
        "unsupported_media_type",
        "no_channels",
        "duplicate_channel",
        "content_empty",
        "content_too_long",
        "too_many_blocks",
        "threads_not_supported",
        "continuation_not_granted",
        "too_many_attachments",
        "attachments_not_supported",
        "attachment_type_unsupported",
        "media_required",
        "title_required",
        "title_too_long",
        "title_not_supported",
        "option_required",
        "option_too_long",
        "option_invalid",
        "option_too_many",
        "option_too_few",
        "option_not_supported",
        "post_type_not_supported",
        "post_type_invalid",
        "alt_text_unattached",
        "user_tags_not_supported",
        "user_tags_kind_unsupported",
        "user_tags_unattached",
        "too_many_user_tags",
        "user_tag_position_invalid",
        "tag_not_found",
        "tag_name_taken",
        "tag_limit_reached",
        "hashtag_set_name_taken",
        "hashtag_set_limit_reached",
        "channel_group_name_taken",
        "channel_group_limit_reached",
        "channel_group_channel_not_found",
        "attachment_too_long",
        "attachment_too_short",
        "attachment_aspect_unsupported",
        "attachment_too_many_pixels",
        "attachment_too_large",
        "too_many_attachments_of_kind",
        "attachment_kinds_mixed",
        "too_many_attachments_of_type",
        "attachment_types_mixed",
        "utm_not_supported",
        "utm_too_long",
        "utm_invalid",
        "webhook_url_invalid",
        "webhook_events_invalid",
        "webhook_limit_reached",
        "schedule_required",
        "schedule_in_past",
        "schedule_too_far",
        "schedule_invalid",
        "edit_not_supported",
        "edit_window_expired",
        "revision_structure_changed",
        "retract_failed",
        "comments_not_supported",
        "comments_not_granted",
        "comment_not_found",
        "platform_refused",
        "platform_error",
        "post_already_published",
        "post_publishing",
        "post_changed",
        "post_not_published",
        "post_test_mode",
        "channel_not_connected",
        "request_in_progress",
        "quota_exceeded",
        "workspace_locked",
        "rate_limited",
        "service_unavailable",
        "internal_error",
    ],
    str,
]


class FieldError(BulkitModel):
    field: str
    message: str


class ErrorDetail(BulkitModel):
    code: ApiErrorCode
    message: str
    field: str | None = None
    details: list[FieldError] | None = None
    request_id: str | None = None


class Error(BulkitModel):
    error: ErrorDetail
