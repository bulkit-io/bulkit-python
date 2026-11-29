from __future__ import annotations

from typing_extensions import TypedDict

from ._base import BulkitModel


class Comment(BulkitModel):
    id: str
    parent_id: str | None
    author_name: str
    author_handle: str | None
    text: str
    created_at: str
    like_count: int | None
    url: str | None
    replies: list[Comment]


class CommentPage(BulkitModel):
    data: list[Comment]
    next_cursor: str | None


class CommentReply(BulkitModel):
    id: str
    url: str | None


class ReplyToCommentRequest(TypedDict):
    channel_id: str
    text: str


Comment.model_rebuild()
