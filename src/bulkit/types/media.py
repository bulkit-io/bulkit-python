from __future__ import annotations

from collections.abc import Sequence

from typing_extensions import TypedDict

from ._base import BulkitModel


class MediaItem(BulkitModel):
    id: str
    url: str
    file_name: str
    mime_type: str
    size: int
    alt_text: str | None
    created_at: str


class MediaPage(BulkitModel):
    data: list[MediaItem]
    next_cursor: str | None
    has_more: bool


class MediaUpload(BulkitModel):
    id: str
    part_size: int
    part_count: int


class MediaUploadPart(BulkitModel):
    part_number: int
    url: str


class SignMediaUploadPartsRequest(TypedDict):
    part_numbers: Sequence[int]


class StartMediaUploadRequest(TypedDict):
    file_name: str
    mime_type: str
    size: int


class UploadMediaRequest(TypedDict):
    file: str
