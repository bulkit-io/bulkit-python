from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
from collections.abc import Sequence

from bulkit._base_client import AsyncAPIClient, SyncAPIClient, encode_path_param
from bulkit._pagination import AsyncCursorPage, AsyncPaginator, SyncCursorPage
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import NOT_GIVEN, Headers, NotGiven, NotGivenOr, Query, RequestOptions, Timeout
from bulkit.types.comment import Comment, CommentReply
from bulkit.types.post import (
    CreatePostChannelParam,
    Post,
    PostMetrics,
    RetractResult,
    RevisePostChannelParam,
    ReviseResult,
    serialize_create_post_body,
    serialize_revise_post_body,
)
from bulkit.types.shared import PostIntent, PostListStatus

__all__ = [
    "AsyncComments",
    "AsyncCommentsWithRawResponse",
    "AsyncPosts",
    "AsyncPostsWithRawResponse",
    "Comments",
    "CommentsWithRawResponse",
    "Posts",
    "PostsWithRawResponse",
]


class Comments(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = CommentsWithRawResponse(self)

    def list(
        self,
        post_id: str,
        *,
        channel_id: str,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> SyncCursorPage[Comment]:
        return self._with_raw_response.list(
            post_id,
            channel_id=channel_id,
            cursor=cursor,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def reply(
        self,
        post_id: str,
        comment_id: str,
        *,
        channel_id: str,
        text: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> CommentReply:
        return self._with_raw_response.reply(
            post_id,
            comment_id,
            channel_id=channel_id,
            text=text,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()


class CommentsWithRawResponse:
    def __init__(self, resource: Comments) -> None:
        self._resource = resource
        self._client = resource._client

    def list(
        self,
        post_id: str,
        *,
        channel_id: str,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[SyncCursorPage[Comment]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list_raw(
            f"/posts/{encode_path_param(post_id, 'post_id')}/comments",
            item_type=Comment,
            query={"channelId": channel_id, "cursor": cursor},
            options=options,
        )

    def reply(
        self,
        post_id: str,
        comment_id: str,
        *,
        channel_id: str,
        text: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[CommentReply]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/comments/{encode_path_param(comment_id, 'comment_id')}/replies",
            cast_to=CommentReply,
            query=None,
            json_body={"channelId": channel_id, "text": text},
            options=options,
        )


class AsyncComments(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncCommentsWithRawResponse(self)

    def list(
        self,
        post_id: str,
        *,
        channel_id: str,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> AsyncPaginator[Comment]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list(
            f"/posts/{encode_path_param(post_id, 'post_id')}/comments",
            item_type=Comment,
            query={"channelId": channel_id, "cursor": cursor},
            options=options,
        )

    async def reply(
        self,
        post_id: str,
        comment_id: str,
        *,
        channel_id: str,
        text: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> CommentReply:
        return (
            await self._with_raw_response.reply(
                post_id,
                comment_id,
                channel_id=channel_id,
                text=text,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()


class AsyncCommentsWithRawResponse:
    def __init__(self, resource: AsyncComments) -> None:
        self._resource = resource
        self._client = resource._client

    async def list(
        self,
        post_id: str,
        *,
        channel_id: str,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[AsyncCursorPage[Comment]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._get_api_list_raw(
            f"/posts/{encode_path_param(post_id, 'post_id')}/comments",
            item_type=Comment,
            query={"channelId": channel_id, "cursor": cursor},
            options=options,
        )

    async def reply(
        self,
        post_id: str,
        comment_id: str,
        *,
        channel_id: str,
        text: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[CommentReply]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/comments/{encode_path_param(comment_id, 'comment_id')}/replies",
            cast_to=CommentReply,
            query=None,
            json_body={"channelId": channel_id, "text": text},
            options=options,
        )


class Posts(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self.comments = Comments(client)
        self._with_raw_response = PostsWithRawResponse(self)

    def create(
        self,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return self._with_raw_response.create(
            intent=intent,
            channels=channels,
            scheduled_at=scheduled_at,
            tag_ids=tag_ids,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def retrieve(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Post:
        return self._with_raw_response.retrieve(
            post_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[Sequence[PostListStatus]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> SyncCursorPage[Post]:
        return self._with_raw_response.list(
            cursor=cursor,
            limit=limit,
            status=status,
            tag=tag,
            from_=from_,
            to=to,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def update(
        self,
        post_id: str,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return self._with_raw_response.update(
            post_id,
            intent=intent,
            channels=channels,
            scheduled_at=scheduled_at,
            tag_ids=tag_ids,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def delete(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> None:
        return self._with_raw_response.delete(
            post_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def publish(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return self._with_raw_response.publish(
            post_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def retract(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> RetractResult:
        return self._with_raw_response.retract(
            post_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def revise(
        self,
        post_id: str,
        *,
        channels: Sequence[RevisePostChannelParam],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> ReviseResult:
        return self._with_raw_response.revise(
            post_id,
            channels=channels,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def metrics(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> PostMetrics:
        return self._with_raw_response.metrics(
            post_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


class PostsWithRawResponse:
    def __init__(self, resource: Posts) -> None:
        self._resource = resource
        self._client = resource._client
        self.comments = CommentsWithRawResponse(resource.comments)

    def create(
        self,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            "/posts",
            cast_to=Post,
            query=None,
            json_body=serialize_create_post_body(
                intent=intent, channels=channels, scheduled_at=scheduled_at, tag_ids=tag_ids
            ),
            options=options,
        )

    def retrieve(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=Post,
            query=None,
            json_body=None,
            options=options,
        )

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[Sequence[PostListStatus]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[SyncCursorPage[Post]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list_raw(
            "/posts",
            item_type=Post,
            query={
                "cursor": cursor,
                "limit": limit,
                "status": status,
                "tag": tag,
                "from": from_,
                "to": to,
            },
            options=options,
        )

    def update(
        self,
        post_id: str,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "PUT",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=Post,
            query=None,
            json_body=serialize_create_post_body(
                intent=intent, channels=channels, scheduled_at=scheduled_at, tag_ids=tag_ids
            ),
            options=options,
        )

    def delete(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[None]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "DELETE",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=type(None),
            query=None,
            json_body=None,
            options=options,
        )

    def publish(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/publish",
            cast_to=Post,
            query=None,
            json_body=None,
            options=options,
        )

    def retract(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[RetractResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/retract",
            cast_to=RetractResult,
            query=None,
            json_body=None,
            options=options,
        )

    def revise(
        self,
        post_id: str,
        *,
        channels: Sequence[RevisePostChannelParam],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[ReviseResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/revise",
            cast_to=ReviseResult,
            query=None,
            json_body=serialize_revise_post_body(channels=channels),
            options=options,
        )

    def metrics(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[PostMetrics]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._request(
            "GET",
            f"/posts/{encode_path_param(post_id, 'post_id')}/metrics",
            cast_to=PostMetrics,
            query=None,
            json_body=None,
            options=options,
        )


class AsyncPosts(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self.comments = AsyncComments(client)
        self._with_raw_response = AsyncPostsWithRawResponse(self)

    async def create(
        self,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return (
            await self._with_raw_response.create(
                intent=intent,
                channels=channels,
                scheduled_at=scheduled_at,
                tag_ids=tag_ids,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def retrieve(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> Post:
        return (
            await self._with_raw_response.retrieve(
                post_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[Sequence[PostListStatus]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> AsyncPaginator[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return self._client._get_api_list(
            "/posts",
            item_type=Post,
            query={
                "cursor": cursor,
                "limit": limit,
                "status": status,
                "tag": tag,
                "from": from_,
                "to": to,
            },
            options=options,
        )

    async def update(
        self,
        post_id: str,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return (
            await self._with_raw_response.update(
                post_id,
                intent=intent,
                channels=channels,
                scheduled_at=scheduled_at,
                tag_ids=tag_ids,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def delete(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> None:
        return (
            await self._with_raw_response.delete(
                post_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()

    async def publish(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> Post:
        return (
            await self._with_raw_response.publish(
                post_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def retract(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> RetractResult:
        return (
            await self._with_raw_response.retract(
                post_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def revise(
        self,
        post_id: str,
        *,
        channels: Sequence[RevisePostChannelParam],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> ReviseResult:
        return (
            await self._with_raw_response.revise(
                post_id,
                channels=channels,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            )
        ).parse()

    async def metrics(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> PostMetrics:
        return (
            await self._with_raw_response.metrics(
                post_id,
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        ).parse()


class AsyncPostsWithRawResponse:
    def __init__(self, resource: AsyncPosts) -> None:
        self._resource = resource
        self._client = resource._client
        self.comments = AsyncCommentsWithRawResponse(resource.comments)

    async def create(
        self,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            "/posts",
            cast_to=Post,
            query=None,
            json_body=serialize_create_post_body(
                intent=intent, channels=channels, scheduled_at=scheduled_at, tag_ids=tag_ids
            ),
            options=options,
        )

    async def retrieve(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=Post,
            query=None,
            json_body=None,
            options=options,
        )

    async def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        status: NotGivenOr[Sequence[PostListStatus]] = NOT_GIVEN,
        tag: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        from_: NotGivenOr[str] = NOT_GIVEN,
        to: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[AsyncCursorPage[Post]]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._get_api_list_raw(
            "/posts",
            item_type=Post,
            query={
                "cursor": cursor,
                "limit": limit,
                "status": status,
                "tag": tag,
                "from": from_,
                "to": to,
            },
            options=options,
        )

    async def update(
        self,
        post_id: str,
        *,
        intent: PostIntent,
        channels: Sequence[CreatePostChannelParam],
        scheduled_at: NotGivenOr[str] = NOT_GIVEN,
        tag_ids: NotGivenOr[Sequence[str]] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "PUT",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=Post,
            query=None,
            json_body=serialize_create_post_body(
                intent=intent, channels=channels, scheduled_at=scheduled_at, tag_ids=tag_ids
            ),
            options=options,
        )

    async def delete(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[None]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "DELETE",
            f"/posts/{encode_path_param(post_id, 'post_id')}",
            cast_to=type(None),
            query=None,
            json_body=None,
            options=options,
        )

    async def publish(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[Post]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/publish",
            cast_to=Post,
            query=None,
            json_body=None,
            options=options,
        )

    async def retract(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[RetractResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/retract",
            cast_to=RetractResult,
            query=None,
            json_body=None,
            options=options,
        )

    async def revise(
        self,
        post_id: str,
        *,
        channels: Sequence[RevisePostChannelParam],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | NotGiven = NOT_GIVEN,
    ) -> APIResponse[ReviseResult]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
            "idempotency_key": idempotency_key,
        }
        return await self._client._request(
            "POST",
            f"/posts/{encode_path_param(post_id, 'post_id')}/revise",
            cast_to=ReviseResult,
            query=None,
            json_body=serialize_revise_post_body(channels=channels),
            options=options,
        )

    async def metrics(
        self,
        post_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: Timeout | NotGiven = NOT_GIVEN,
        max_retries: int | NotGiven = NOT_GIVEN,
    ) -> APIResponse[PostMetrics]:
        options: RequestOptions = {
            "extra_headers": extra_headers,
            "extra_query": extra_query,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        return await self._client._request(
            "GET",
            f"/posts/{encode_path_param(post_id, 'post_id')}/metrics",
            cast_to=PostMetrics,
            query=None,
            json_body=None,
            options=options,
        )
