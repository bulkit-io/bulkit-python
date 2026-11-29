from __future__ import annotations

from ._base import BulkitModel
from .shared import UsagePlan


class UsageMetric(BulkitModel):
    used: int
    limit: int | None


class UsagePosts(BulkitModel):
    created: UsageMetric
    published: int
    included: int | None


class UsageStorage(BulkitModel):
    bytes_used: int
    bytes_limit: int | None


class Usage(BulkitModel):
    plan: UsagePlan
    period_start: str
    period_end: str
    posts: UsagePosts
    channels: UsageMetric
    storage: UsageStorage
