from __future__ import annotations

from ._base import BulkitModel


class Tag(BulkitModel):
    id: str
    name: str
    color: str
    post_count: int | None = None
