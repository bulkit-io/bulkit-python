from __future__ import annotations

from collections.abc import Mapping

import httpx

from bulkit._base_client import AsyncAPIClient, SyncAPIClient
from bulkit._constants import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT
from bulkit._types import Timeout
from bulkit.resources.channels import (
    AsyncChannels,
    AsyncChannelsWithRawResponse,
    Channels,
    ChannelsWithRawResponse,
)
from bulkit.resources.media import (
    AsyncMedia,
    AsyncMediaWithRawResponse,
    Media,
    MediaWithRawResponse,
)
from bulkit.resources.platforms import (
    AsyncPlatforms,
    AsyncPlatformsWithRawResponse,
    Platforms,
    PlatformsWithRawResponse,
)
from bulkit.resources.posts import (
    AsyncPosts,
    AsyncPostsWithRawResponse,
    Posts,
    PostsWithRawResponse,
)
from bulkit.resources.stats import (
    AsyncStatsResource,
    AsyncStatsResourceWithRawResponse,
    StatsResource,
    StatsResourceWithRawResponse,
)
from bulkit.resources.tags import AsyncTags, AsyncTagsWithRawResponse, Tags, TagsWithRawResponse
from bulkit.resources.usage import (
    AsyncUsageResource,
    AsyncUsageResourceWithRawResponse,
    UsageResource,
    UsageResourceWithRawResponse,
)
from bulkit.resources.webhooks import (
    AsyncWebhooks,
    AsyncWebhooksWithRawResponse,
    Webhooks,
    WebhooksWithRawResponse,
)

__all__ = ["AsyncBulkit", "AsyncBulkitWithRawResponse", "Bulkit", "BulkitWithRawResponse"]


class Bulkit(SyncAPIClient):
    """Client for the Bulkit public API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            http_client=http_client,
        )
        self.channels = Channels(self)
        self.platforms = Platforms(self)
        self.posts = Posts(self)
        self.media = Media(self)
        self.tags = Tags(self)
        self.stats = StatsResource(self)
        self.usage = UsageResource(self)
        self.webhooks = Webhooks(self)
        self.with_raw_response = BulkitWithRawResponse(self)


class BulkitWithRawResponse:
    """Resource methods returning response metadata and lazily parsed data."""

    def __init__(self, client: Bulkit) -> None:
        self.channels = ChannelsWithRawResponse(client.channels)
        self.platforms = PlatformsWithRawResponse(client.platforms)
        self.posts = PostsWithRawResponse(client.posts)
        self.media = MediaWithRawResponse(client.media)
        self.tags = TagsWithRawResponse(client.tags)
        self.stats = StatsResourceWithRawResponse(client.stats)
        self.usage = UsageResourceWithRawResponse(client.usage)
        self.webhooks = WebhooksWithRawResponse(client.webhooks)


class AsyncBulkit(AsyncAPIClient):
    """Client for the Bulkit public API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            http_client=http_client,
        )
        self.channels = AsyncChannels(self)
        self.platforms = AsyncPlatforms(self)
        self.posts = AsyncPosts(self)
        self.media = AsyncMedia(self)
        self.tags = AsyncTags(self)
        self.stats = AsyncStatsResource(self)
        self.usage = AsyncUsageResource(self)
        self.webhooks = AsyncWebhooks(self)
        self.with_raw_response = AsyncBulkitWithRawResponse(self)


class AsyncBulkitWithRawResponse:
    """Resource methods returning response metadata and lazily parsed data."""

    def __init__(self, client: AsyncBulkit) -> None:
        self.channels = AsyncChannelsWithRawResponse(client.channels)
        self.platforms = AsyncPlatformsWithRawResponse(client.platforms)
        self.posts = AsyncPostsWithRawResponse(client.posts)
        self.media = AsyncMediaWithRawResponse(client.media)
        self.tags = AsyncTagsWithRawResponse(client.tags)
        self.stats = AsyncStatsResourceWithRawResponse(client.stats)
        self.usage = AsyncUsageResourceWithRawResponse(client.usage)
        self.webhooks = AsyncWebhooksWithRawResponse(client.webhooks)
