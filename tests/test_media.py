from __future__ import annotations

import asyncio
import io
import json
import threading
from pathlib import Path
from typing import Any, cast
from uuid import UUID

import httpx
import pytest
import respx
from respx.models import Call

from bulkit import APIConnectionError, AsyncBulkit, Bulkit, BulkitError
from conftest import BASE, KEY, error_body, payload, resolve


@pytest.mark.parametrize("kind", ["path", "str", "bytes", "stream", "tuple"])
async def test_upload(client: Any, tmp_path: Path, kind: str) -> None:
    data = b"nonempty-image-payload"
    path = tmp_path / "photo.jpg"
    path.write_bytes(data)
    inputs: dict[str, Any] = {
        "path": path,
        "str": str(path),
        "bytes": data,
        "stream": io.BytesIO(data),
        "tuple": ("photo.jpg", data, "image/jpeg"),
    }
    with respx.mock(assert_all_called=True) as router:
        route = router.post(BASE + "/media").mock(
            side_effect=[
                httpx.Response(503, json=error_body()),
                httpx.Response(200, json=payload("MediaItem")),
            ]
        )
        result = await resolve(
            client.media.upload(
                inputs[kind], **({"file_name": "photo.jpg"} if kind in ("bytes", "stream") else {})
            )
        )
        assert result.id
        assert route.call_count == 2
        for call in cast("list[Call]", route.calls):
            assert call.request.headers["content-type"].startswith("multipart/form-data; boundary=")
            assert data in call.request.content


async def test_upload_requires_filename(client: Any) -> None:
    with pytest.raises(ValueError, match="file_name"):
        await resolve(client.media.upload(b"data"))


class NonSeekable(io.BytesIO):
    def seekable(self) -> bool:
        return False


@pytest.mark.parametrize(
    "data,options",
    [
        (b"", {"file_name": "empty.mp4"}),
        (b"x", {}),
        (b"x", {"file_name": "unknown.extensionxyz"}),
        (NonSeekable(b"x"), {"file_name": "video.mp4"}),
        (b"x", {"file_name": "video.mp4", "idempotency_key": "x" * 247}),
        (b"x", {"file_name": "video.mp4", "extra_headers": {"Idempotency-Key": "x" * 247}}),
    ],
)
async def test_multipart_invalid_input(client: Any, data: Any, options: dict[str, Any]) -> None:
    with respx.mock(assert_all_called=False) as router:
        route = router.post(BASE + "/media/uploads").respond(200)
        with pytest.raises(ValueError):
            await resolve(client.media.upload_multipart(data, **options))
        assert route.call_count == 0


class MultipartServer:
    def __init__(
        self, data: bytes, *, fail: bool = False, abort_fail: bool = False, key: str = "my-key"
    ) -> None:
        self.data = data
        self.part_size = 3
        self.requests: list[httpx.Request] = []
        self.chunks: dict[int, bytes] = {}
        self.fail = fail
        self.abort_fail = abort_fail
        self.aborted = False
        self.key = key

    def respond(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.host == "storage.test":
            for header in (
                "authorization",
                "x-api-key",
                "idempotency-key",
                "x-sdk-default",
                "x-injected",
                "x-client-secret",
            ):
                assert header not in request.headers
            number = int(request.url.path.rsplit("/", 1)[1])
            self.chunks[number] = request.content
            return httpx.Response(500 if self.fail else 200)
        path = request.url.path
        if request.method == "DELETE":
            assert path.endswith("/media/uploads/u")
            assert "idempotency-key" not in request.headers
            self.aborted = True
            return (
                httpx.Response(400, json=error_body()) if self.abort_fail else httpx.Response(204)
            )
        if path.endswith("/media/uploads"):
            body = json.loads(request.content)
            assert body == {
                "fileName": "video.mp4",
                "mimeType": "video/mp4",
                "size": len(self.data),
            }
            assert request.headers["idempotency-key"] == self.key + ":start"
            return httpx.Response(
                200,
                json={
                    "id": "u",
                    "partSize": self.part_size,
                    "partCount": (len(self.data) + 2) // 3,
                },
            )
        if path.endswith("/parts"):
            numbers = json.loads(request.content)["partNumbers"]
            assert UUID(request.headers["idempotency-key"]).version == 4
            return httpx.Response(
                200,
                json=[{"partNumber": n, "url": f"https://storage.test/part/{n}"} for n in numbers],
            )
        assert path.endswith("/complete")
        assert request.headers["idempotency-key"] == self.key + ":complete"
        assert b"".join(self.chunks[n] for n in sorted(self.chunks)) == self.data
        return httpx.Response(200, json=payload("MediaItem"))


@pytest.mark.parametrize("kind", ["path", "bytes", "stream"])
@pytest.mark.parametrize("concurrency", [0, 4, 250])
@pytest.mark.parametrize("transport", ["respx", "injected"])
async def test_multipart(
    asynchronous: bool,
    tmp_path: Path,
    kind: str,
    concurrency: int,
    transport: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = bytes(range(256)) * 2
    path = tmp_path / "video.mp4"
    path.write_bytes(data)
    original_open: Any = open

    class BoundedReader:
        def __init__(self, handle: Any) -> None:
            self.handle = handle

        def __enter__(self) -> BoundedReader:
            return self

        def __exit__(self, *exc: object) -> None:
            self.handle.close()

        def seek(self, offset: int) -> None:
            self.handle.seek(offset)

        def read(self, size: int = -1) -> bytes:
            assert 0 < size <= 3, "Multipart paths must use bounded part reads"
            return bytes(self.handle.read(size))

    def bounded_open(file: Any, *args: Any, **kwargs: Any) -> Any:
        handle = original_open(file, *args, **kwargs)
        return BoundedReader(handle) if file == path else handle

    if kind == "path":
        monkeypatch.setattr("builtins.open", bounded_open)
    stream = io.BytesIO(b"prefix" + data)
    stream.seek(6)
    source: Any = path if kind == "path" else data if kind == "bytes" else stream
    server = MultipartServer(data)
    http: Any = (httpx.AsyncClient if asynchronous else httpx.Client)(
        transport=httpx.MockTransport(server.respond),
        headers={
            "Authorization": "Bearer wrong",
            "x-api-key": "injected",
            "x-injected": "secret",
            "X-Client-Secret": "leak",
            "Idempotency-Key": "injected",
        },
    )
    cls: Any = AsyncBulkit if asynchronous else Bulkit
    sdk = cls(
        api_key=KEY,
        default_headers={"x-sdk-default": "secret"},
        **({"http_client": http} if transport == "injected" else {}),
    )
    try:
        with respx.mock(
            assert_all_called=transport == "respx", assert_all_mocked=transport == "respx"
        ) as router:
            if transport == "respx":
                router.route().mock(side_effect=server.respond)
            await resolve(
                sdk.media.upload_multipart(
                    source, file_name="video.mp4", concurrency=concurrency, idempotency_key="my-key"
                )
            )
        assert not server.aborted
        assert stream.tell() == 6
        batches = [r for r in server.requests if r.url.path.endswith("/parts")]
        keys = [r.headers["idempotency-key"] for r in batches]
        assert len(set(keys)) == len(keys)
        limit = min(max(concurrency, 1), 100)
        assert all(len(json.loads(r.content)["partNumbers"]) <= limit for r in batches)
        assert len(batches) == (171 + limit - 1) // limit
    finally:
        await resolve(sdk.aclose() if asynchronous else sdk.close())
        await resolve(http.aclose() if asynchronous else http.close())


@pytest.mark.parametrize("abort_fail", [False, True])
async def test_multipart_abort(client: Any, abort_fail: bool) -> None:
    server = MultipartServer(b"abc", fail=True, abort_fail=abort_fail)
    with respx.mock(assert_all_called=True) as router:
        router.route().mock(side_effect=server.respond)
        with pytest.raises(APIConnectionError, match="part 1"):
            await resolve(
                client.media.upload_multipart(
                    b"abc", file_name="video.mp4", idempotency_key="my-key"
                )
            )
    assert server.aborted


async def test_cancelled_part_task_aborts() -> None:
    """A part PUT task that ends cancelled aborts the session instead of completing it."""
    server = MultipartServer(b"abc")

    async def respond(request: httpx.Request) -> httpx.Response:
        if request.url.host == "storage.test":
            raise asyncio.CancelledError
        if request.url.path.endswith("/complete"):
            return httpx.Response(200, json=payload("MediaItem"))
        return server.respond(request)

    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http,
        AsyncBulkit(api_key=KEY, http_client=http) as sdk,
    ):
        with pytest.raises(asyncio.CancelledError):
            await sdk.media.upload_multipart(
                b"abc", file_name="video.mp4", idempotency_key="my-key"
            )
    assert server.aborted


async def test_async_cancellation_aborts() -> None:
    server = MultipartServer(b"abc")
    entered = asyncio.Event()
    release = asyncio.Event()

    async def respond(request: httpx.Request) -> httpx.Response:
        if request.url.host == "storage.test":
            entered.set()
            await release.wait()
        return server.respond(request)

    async with AsyncBulkit(api_key=KEY) as sdk:
        with respx.mock(assert_all_called=True) as router:
            router.route().mock(side_effect=respond)
            task = asyncio.create_task(
                sdk.media.upload_multipart(b"abc", file_name="video.mp4", idempotency_key="my-key")
            )
            await asyncio.wait_for(entered.wait(), timeout=2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    assert server.aborted


@pytest.mark.parametrize("numbers", [[1], [1, 2, 3], [1, 1]])
async def test_multipart_invalid_signed_part_numbers(client: Any, numbers: list[int]) -> None:
    server = MultipartServer(b"abcdef")

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/parts"):
            server.requests.append(request)
            return httpx.Response(
                200,
                json=[{"partNumber": n, "url": f"https://storage.test/part/{n}"} for n in numbers],
            )
        return server.respond(request)

    with respx.mock(assert_all_called=True) as router:
        router.route().mock(side_effect=respond)
        with pytest.raises(BulkitError, match="part number"):
            await resolve(
                client.media.upload_multipart(
                    server.data, file_name="video.mp4", idempotency_key="my-key"
                )
            )
    assert server.aborted
    assert not server.chunks
    assert not any(r.url.path.endswith("/complete") for r in server.requests)


class ShortReader(io.BytesIO):
    def read(self, size: int | None = -1) -> bytes:
        return super().read(2 if size is None or size < 0 else min(size, 2))


async def test_multipart_short_reads(client: Any) -> None:
    data = b"abcdefghijk"
    stream = ShortReader(b"prefix" + data)
    stream.seek(6)
    server = MultipartServer(data)
    with respx.mock(assert_all_called=True) as router:
        router.route().mock(side_effect=server.respond)
        await resolve(
            client.media.upload_multipart(stream, file_name="video.mp4", idempotency_key="my-key")
        )
    assert b"".join(server.chunks[n] for n in sorted(server.chunks)) == data
    assert stream.tell() == 6
    assert not server.aborted


@pytest.mark.parametrize("fail", [False, True])
@pytest.mark.parametrize("key", ["my-key", "x" * 246])
async def test_multipart_header_idempotency_key(client: Any, fail: bool, key: str) -> None:
    server = MultipartServer(b"abc", fail=fail, key=key)
    headers = {"iDeMpOtEnCy-KeY": key, "x-extra": "retained"}
    with respx.mock(assert_all_called=True) as router:
        router.route().mock(side_effect=server.respond)
        if fail:
            with pytest.raises(APIConnectionError):
                await resolve(
                    client.media.upload_multipart(
                        b"abc", file_name="video.mp4", extra_headers=headers
                    )
                )
        else:
            await resolve(
                client.media.upload_multipart(b"abc", file_name="video.mp4", extra_headers=headers)
            )
    assert headers == {"iDeMpOtEnCy-KeY": key, "x-extra": "retained"}
    assert server.aborted is fail
    for request in server.requests:
        if request.url.host != "storage.test":
            assert request.headers["x-extra"] == "retained"


async def test_async_cancel_during_stream_read_restores_after_thread() -> None:
    entered = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    class BlockingReader(io.BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            entered.set()
            if not release.wait(timeout=5):
                raise TimeoutError("Test did not release the reader thread")
            try:
                return super().read(size)
            finally:
                finished.set()

    stream = BlockingReader(b"prefixabcdef")
    stream.seek(6)
    server = MultipartServer(b"abcdef")
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(server.respond)) as http,
        AsyncBulkit(api_key=KEY, http_client=http) as sdk,
    ):
        task = asyncio.create_task(
            sdk.media.upload_multipart(stream, file_name="video.mp4", idempotency_key="my-key")
        )
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            task.cancel()
            # The upload must remain pending until its cursor-moving thread is
            # finished; restoring early lets that thread overwrite the cursor.
            done, _ = await asyncio.wait({task}, timeout=0.05)
            assert not done
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(task, timeout=3)
            assert finished.is_set()
            assert stream.tell() == 6
            assert server.aborted
            assert not any(r.url.path.endswith("/complete") for r in server.requests)
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            await asyncio.to_thread(finished.wait, 2)
