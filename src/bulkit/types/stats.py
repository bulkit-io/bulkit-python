from __future__ import annotations

from pydantic import Field

from ._base import BulkitModel
from .shared import InsightFormatKind, InsightThreadKind, PlatformId


class InsightFormat(BulkitModel):
    format: InsightFormatKind
    posts: int
    score: float


class InsightHour(BulkitModel):
    hour: int
    posts: int
    score: float


class InsightSlot(BulkitModel):
    weekday: int
    hour: int
    posts: int
    score: float


class InsightTag(BulkitModel):
    tag_id: str
    posts: int
    score: float


class InsightThread(BulkitModel):
    kind: InsightThreadKind
    posts: int
    score: float


class InsightWeekday(BulkitModel):
    weekday: int
    posts: int
    score: float


class StatsTotals(BulkitModel):
    published: int
    failed: int


class StatsEngagementTotals(BulkitModel):
    values: dict[str, int]
    reported: dict[str, int]
    measured: int


class StatsQueue(BulkitModel):
    scheduled: int
    drafts: int


class StatsEngagement(BulkitModel):
    values: dict[str, int]
    measured: int


class StatsDay(BulkitModel):
    date: str
    published: int
    failed: int
    engagement: StatsEngagement


class StatsChannel(BulkitModel):
    channel_id: str | None
    platform: PlatformId | None
    published: int
    failed: int
    engagement: StatsEngagement


class StatsTag(BulkitModel):
    tag_id: str
    published: int
    failed: int
    engagement: StatsEngagement


class Stats(BulkitModel):
    from_: str = Field(alias="from")
    to: str
    timezone: str
    totals: StatsTotals
    engagement: StatsEngagementTotals
    metrics: list[str]
    queue: StatsQueue
    daily: list[StatsDay]
    channels: list[StatsChannel]
    tags: list[StatsTag]


class StatsInsights(BulkitModel):
    from_: str = Field(alias="from")
    to: str
    timezone: str
    compared: int
    formats: list[InsightFormat]
    threads: list[InsightThread]
    weekdays: list[InsightWeekday]
    hours: list[InsightHour]
    slots: list[InsightSlot]
    tags: list[InsightTag]
