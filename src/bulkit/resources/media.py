from __future__ import annotations

# Resources intentionally share the SDK's internal transport contract.
# pyright: reportPrivateUsage=false
import asyncio
import contextlib
import mimetypes
import os
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import BinaryIO, Union, cast

import httpx
from pydantic import TypeAdapter
from typing_extensions import TypeAlias

from bulkit._base_client import AsyncAPIClient, SyncAPIClient, encode_path_param
from bulkit._constants import MAX_MULTIPART_IDEMPOTENCY_KEY_LENGTH
from bulkit._exceptions import APIConnectionError, BulkitError
from bulkit._pagination import AsyncCursorPage, AsyncPaginator, SyncCursorPage
from bulkit._resource import AsyncAPIResource, SyncAPIResource
from bulkit._response import APIResponse
from bulkit._types import (
    NOT_GIVEN,
    FileContent,
    FileTypes,
    Headers,
    NotGiven,
    NotGivenOr,
    Query,
    RequestOptions,
    Timeout,
)
from bulkit.types.media import MediaItem, MediaUpload, MediaUploadPart

__all__ = [
    "AsyncMedia",
    "AsyncMediaUploads",
    "AsyncMediaUploadsWithRawResponse",
    "AsyncMediaWithRawResponse",
    "Media",
    "MediaUploads",
    "MediaUploadsWithRawResponse",
    "MediaWithRawResponse",
]

_MEDIA_UPLOAD_PART_LIST_ADAPTER: TypeAdapter[list[MediaUploadPart]] = TypeAdapter(
    list[MediaUploadPart]
)

_DEFAULT_MIME_TYPE = "application/octet-stream"
_MAX_PARTS_PER_SIGN_REQUEST = 100
_IDEMPOTENCY_HEADER = "idempotency-key"

_PathLike: TypeAlias = Union[str, "os.PathLike[str]"]


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _options(
    *,
    extra_headers: Headers | None,
    extra_query: Query | None,
    timeout: NotGivenOr[Timeout],
    max_retries: NotGivenOr[int],
    idempotency_key: NotGivenOr[str] = NOT_GIVEN,
) -> RequestOptions:
    options: RequestOptions = {}
    if extra_headers is not None:
        options["extra_headers"] = extra_headers
    if extra_query is not None:
        options["extra_query"] = extra_query
    if not isinstance(timeout, NotGiven):
        options["timeout"] = timeout
    if not isinstance(max_retries, NotGiven):
        options["max_retries"] = max_retries
    if not isinstance(idempotency_key, NotGiven):
        options["idempotency_key"] = idempotency_key
    return options


def _stream_name(stream: object) -> str | None:
    name = getattr(stream, "name", None)
    if isinstance(name, str) and name:
        resolved = Path(name).name
        return resolved or None
    return None


def _default_file_name(file: object) -> str | None:
    if isinstance(file, bytes):
        return None
    if isinstance(file, (str, os.PathLike)):
        name = Path(cast("_PathLike", file)).name
        return name or None
    return _stream_name(file)


def _require_file_name(file_name: NotGivenOr[str], fallback: str | None) -> str:
    resolved = fallback if isinstance(file_name, NotGiven) else file_name
    if not resolved:
        raise ValueError("file_name is required when uploading raw bytes or an unnamed stream.")
    return resolved


def _resolve_upload_mime(mime_type: NotGivenOr[str], fallback: str | None, file_name: str) -> str:
    if not isinstance(mime_type, NotGiven) and mime_type:
        return mime_type
    if fallback:
        return fallback
    return mimetypes.guess_type(file_name)[0] or _DEFAULT_MIME_TYPE


def _read_path(path: _PathLike) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _read_exact(stream: BinaryIO, length: int) -> bytes:
    """Read up to ``length`` bytes, looping over short reads; stops early only at EOF."""
    chunks: list[bytes] = []
    total = 0
    while total < length:
        chunk = stream.read(length - total)
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def _read_path_range(path: _PathLike, offset: int, length: int) -> bytes:
    with open(path, "rb") as f:
        f.seek(offset)
        return _read_exact(f, length)


def _strip_idempotency_header(headers: Headers | None) -> Headers | None:
    if not headers:
        return headers
    return {k: v for k, v in headers.items() if k.lower() != _IDEMPOTENCY_HEADER}


def _header_idempotency_key(headers: Headers | None) -> str | None:
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == _IDEMPOTENCY_HEADER:
            return value
    return None


def _resolve_multipart_key(
    idempotency_key: NotGivenOr[str], extra_headers: Headers | None
) -> str | None:
    key = (
        _header_idempotency_key(extra_headers)
        if isinstance(idempotency_key, NotGiven)
        else idempotency_key
    )
    if key is not None and len(key) > MAX_MULTIPART_IDEMPOTENCY_KEY_LENGTH:
        raise ValueError(
            f"idempotency_key must be at most {MAX_MULTIPART_IDEMPOTENCY_KEY_LENGTH} characters "
            f"for upload_multipart (got {len(key)}), leaving room for the ':start' and "
            "':complete' step suffixes."
        )
    return key


def _step_key(key: str | None, step: str) -> NotGivenOr[str]:
    return f"{key}:{step}" if key is not None else NOT_GIVEN


def _resolve_multipart_mime(mime_type: NotGivenOr[str], file_name: str) -> str:
    if not isinstance(mime_type, NotGiven) and mime_type:
        return mime_type
    guessed = mimetypes.guess_type(file_name)[0]
    if not guessed:
        raise ValueError("mime_type is required when it cannot be inferred from file_name.")
    return guessed


def _validate_session(session: MediaUpload, size: int) -> None:
    if not (
        session.part_size > 0
        and session.part_count >= 1
        and session.part_count * session.part_size >= size
        and (session.part_count - 1) * session.part_size < size
    ):
        raise BulkitError(
            f"Upload session {session.id!r} has an invalid part layout "
            f"(part_count={session.part_count}, part_size={session.part_size}) "
            f"for a file of {size} bytes."
        )


def _part_range(session: MediaUpload, part_number: int, size: int) -> tuple[int, int]:
    if part_number < 1 or part_number > session.part_count:
        raise BulkitError(f"Server signed unexpected part number {part_number}.")
    offset = (part_number - 1) * session.part_size
    return offset, min(session.part_size, size - offset)


def _batches(part_count: int, batch_size: int) -> list[list[int]]:
    numbers = list(range(1, part_count + 1))
    return [numbers[i : i + batch_size] for i in range(0, part_count, batch_size)]


def _check_chunk(chunk: bytes, length: int, part_number: int) -> bytes:
    if len(chunk) != length:
        raise BulkitError(
            f"Read {len(chunk)} bytes for part {part_number}, expected {length}; "
            "the file changed during upload."
        )
    return chunk


def _put_failure(resp: httpx.Response, part_number: int) -> APIConnectionError | None:
    if resp.is_success:
        return None
    return APIConnectionError(
        f"Uploading part {part_number} failed with status {resp.status_code}."
    )


class _PartSource:
    """Random-access reader over a multipart upload source that never loads it whole."""

    def __init__(
        self,
        *,
        size: int,
        default_name: str | None,
        read: Callable[[int, int], bytes],
        is_stream: bool,
        blocking: bool,
        restore: Callable[[], None] | None = None,
    ) -> None:
        self.size = size
        self.default_name = default_name
        self.read = read
        self.is_stream = is_stream
        self.blocking = blocking
        self._restore = restore

    def restore(self) -> None:
        if self._restore is not None:
            self._restore()


def _part_source(file: FileContent) -> _PartSource:
    if isinstance(file, bytes):
        data = file
        return _PartSource(
            size=len(data),
            default_name=None,
            read=lambda offset, length: data[offset : offset + length],
            is_stream=False,
            blocking=False,
        )
    if isinstance(file, (str, os.PathLike)):
        path: _PathLike = file
        return _PartSource(
            size=os.path.getsize(path),
            default_name=_default_file_name(path),
            read=lambda offset, length: _read_path_range(path, offset, length),
            is_stream=False,
            blocking=True,
        )
    stream: BinaryIO = file
    if not stream.seekable():
        raise ValueError("BinaryIO stream must be seekable for multipart upload.")
    start = stream.tell()
    end = stream.seek(0, os.SEEK_END)
    stream.seek(start)
    # Seek+read and restore must never interleave, even with a reader thread that outlived
    # its (cancelled) async task.
    cursor_lock = threading.Lock()

    def read_stream(offset: int, length: int) -> bytes:
        with cursor_lock:
            stream.seek(start + offset)
            return _read_exact(stream, length)

    def restore_stream() -> None:
        with cursor_lock:
            stream.seek(start)

    return _PartSource(
        size=end - start,
        default_name=_stream_name(stream),
        read=read_stream,
        is_stream=True,
        blocking=True,
        restore=restore_stream,
    )


def _materialize(file: FileTypes) -> tuple[bytes, str | None, str | None]:
    """Read upload content into memory once. Returns ``(content, name, mime_type)`` hints."""
    if isinstance(file, tuple):
        name, content, mime = file
        data = content if isinstance(content, bytes) else content.read()
        return data, name or None, mime or None
    if isinstance(file, bytes):
        return file, None, None
    if isinstance(file, (str, os.PathLike)):
        return _read_path(file), _default_file_name(file), None
    return file.read(), _stream_name(file), None


async def _amaterialize(file: FileTypes) -> tuple[bytes, str | None, str | None]:
    if isinstance(file, bytes):
        return file, None, None
    if isinstance(file, tuple) and isinstance(file[1], bytes):
        return file[1], file[0] or None, file[2] or None
    return await asyncio.to_thread(_materialize, file)


# ---------------------------------------------------------------------------
# Sync: media.uploads
# ---------------------------------------------------------------------------


class MediaUploadsWithRawResponse:
    def __init__(self, resource: MediaUploads) -> None:
        self._resource = resource
        self._client = resource._client

    def start(
        self,
        *,
        file_name: str,
        mime_type: str,
        size: int,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaUpload]:
        return self._client._request(
            "POST",
            "/media/uploads",
            cast_to=MediaUpload,
            json_body={"fileName": file_name, "mimeType": mime_type, "size": size},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    def sign_parts(
        self,
        upload_id: str,
        *,
        part_numbers: Sequence[int],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[list[MediaUploadPart]]:
        return self._client._request(
            "POST",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}/parts",
            cast_to=_MEDIA_UPLOAD_PART_LIST_ADAPTER,
            json_body={"partNumbers": list(part_numbers)},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    def complete(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaItem]:
        return self._client._request(
            "POST",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}/complete",
            cast_to=MediaItem,
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    def abort(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[None]:
        return self._client._request(
            "DELETE",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}",
            cast_to=type(None),
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )


class MediaUploads(SyncAPIResource):
    """Low-level upload-session calls. ``media.upload_multipart()`` drives them for you."""

    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = MediaUploadsWithRawResponse(self)

    def start(
        self,
        *,
        file_name: str,
        mime_type: str,
        size: int,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaUpload:
        """Open an upload session for a file of ``size`` bytes."""
        return self._with_raw_response.start(
            file_name=file_name,
            mime_type=mime_type,
            size=size,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def sign_parts(
        self,
        upload_id: str,
        *,
        part_numbers: Sequence[int],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> list[MediaUploadPart]:
        """Signed PUT URLs for up to 100 parts. Valid for an hour, so ask as you go."""
        return self._with_raw_response.sign_parts(
            upload_id,
            part_numbers=part_numbers,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def complete(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaItem:
        """Finish the session. Returns the new media item."""
        return self._with_raw_response.complete(
            upload_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def abort(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> None:
        """Abort the session and discard any uploaded parts."""
        self._with_raw_response.abort(
            upload_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


# ---------------------------------------------------------------------------
# Sync: media
# ---------------------------------------------------------------------------


class MediaWithRawResponse:
    def __init__(self, resource: Media) -> None:
        self._resource = resource
        self._client = resource._client
        self.uploads = MediaUploadsWithRawResponse(resource.uploads)

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[SyncCursorPage[MediaItem]]:
        return self._client._get_api_list_raw(
            "/media",
            item_type=MediaItem,
            query={"cursor": cursor, "limit": limit},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )

    def upload(
        self,
        file: FileTypes,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaItem]:
        # Resolve the name first so a missing name fails before any file I/O.
        name_hint = file[0] if isinstance(file, tuple) else _default_file_name(file)
        resolved_name = _require_file_name(file_name, name_hint)
        content, _, mime_hint = _materialize(file)
        resolved_mime = _resolve_upload_mime(mime_type, mime_hint, resolved_name)
        return self._client._request(
            "POST",
            "/media",
            cast_to=MediaItem,
            files={"file": (resolved_name, content, resolved_mime)},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    def delete(
        self,
        media_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[None]:
        return self._client._request(
            "DELETE",
            f"/media/{encode_path_param(media_id, 'media_id')}",
            cast_to=type(None),
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )


class Media(SyncAPIResource):
    def __init__(self, client: SyncAPIClient) -> None:
        super().__init__(client)
        self.uploads = MediaUploads(client)
        self._with_raw_response = MediaWithRawResponse(self)

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> SyncCursorPage[MediaItem]:
        """The workspace's media library, newest first. Iterate the page for every file."""
        return self._with_raw_response.list(
            cursor=cursor,
            limit=limit,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()

    def upload(
        self,
        file: FileTypes,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaItem:
        """Upload a file in one request (images up to 10 MB, video and PDFs up to 100 MB).

        ``file`` may be a path, raw ``bytes``, a binary stream, or a
        ``(file_name, content, mime_type)`` tuple. Content is read into memory once so
        retries never resend an exhausted stream. For larger video, use
        :meth:`upload_multipart`.
        """
        return self._with_raw_response.upload(
            file,
            file_name=file_name,
            mime_type=mime_type,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        ).parse()

    def upload_multipart(
        self,
        file: FileContent,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        concurrency: int = 4,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> MediaItem:
        """Upload a large file through an upload session, streaming parts from disk.

        Starts a session, PUTs every part to its presigned URL (``concurrency`` at a time),
        then completes it. The session is aborted if any step after ``start`` fails.

        An ``idempotency_key`` is split per step (``<key>:start``, ``<key>:complete``), so
        it must be at most 246 characters. Part signing always uses a fresh key.
        """
        key = _resolve_multipart_key(idempotency_key, extra_headers)
        source = _part_source(file)
        if source.size < 1:
            raise ValueError("File must not be empty (size >= 1 byte).")
        resolved_name = _require_file_name(file_name, source.default_name)
        resolved_mime = _resolve_multipart_mime(mime_type, resolved_name)
        size = source.size
        headers = _strip_idempotency_header(extra_headers)

        session = self.uploads.start(
            file_name=resolved_name,
            mime_type=resolved_mime,
            size=size,
            idempotency_key=_step_key(key, "start"),
            extra_headers=headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )
        stream_lock = threading.Lock()
        try:
            _validate_session(session, size)
            effective_concurrency = max(1, min(concurrency, _MAX_PARTS_PER_SIGN_REQUEST))
            cancelled = threading.Event()

            def read_chunk(part_number: int) -> bytes:
                offset, length = _part_range(session, part_number, size)
                if source.is_stream:
                    with stream_lock:
                        chunk = source.read(offset, length)
                else:
                    chunk = source.read(offset, length)
                return _check_chunk(chunk, length, part_number)

            def put_part(part: MediaUploadPart) -> None:
                if cancelled.is_set():
                    return
                chunk = read_chunk(part.part_number)
                if cancelled.is_set():
                    return
                resp = self._client._send_external_put(part.url, content=chunk, timeout=timeout)
                resp.close()
                failure = _put_failure(resp, part.part_number)
                if failure is not None:
                    raise failure

            executor = ThreadPoolExecutor(
                max_workers=effective_concurrency, thread_name_prefix="bulkit-upload"
            )
            try:
                for batch in _batches(session.part_count, effective_concurrency):
                    # Signed URLs expire, so sign each batch just before uploading it.
                    # Signing changes nothing, so it always gets a fresh auto key.
                    parts = self.uploads.sign_parts(
                        session.id,
                        part_numbers=batch,
                        idempotency_key=NOT_GIVEN,
                        extra_headers=headers,
                        extra_query=extra_query,
                        timeout=timeout,
                        max_retries=max_retries,
                    )
                    if sorted(p.part_number for p in parts) != batch:
                        raise BulkitError(
                            "Server returned unexpected signed part numbers "
                            f"{[p.part_number for p in parts]} for requested batch {batch}."
                        )
                    futures: list[Future[None]] = [executor.submit(put_part, p) for p in parts]
                    for future in as_completed(futures):
                        future.result()
            except BaseException:
                # Stop siblings and wait for in-flight PUTs so none races with abort().
                cancelled.set()
                executor.shutdown(wait=True, cancel_futures=True)
                raise
            finally:
                executor.shutdown(wait=True)

            return self.uploads.complete(
                session.id,
                idempotency_key=_step_key(key, "complete"),
                extra_headers=headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        except BaseException:
            with contextlib.suppress(Exception):
                self.uploads.abort(
                    session.id,
                    extra_headers=headers,
                    extra_query=extra_query,
                    timeout=timeout,
                    max_retries=max_retries,
                )
            raise
        finally:
            if source.is_stream:
                with stream_lock:
                    source.restore()

    def delete(
        self,
        media_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> None:
        """Delete a file from the media library."""
        self._with_raw_response.delete(
            media_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        ).parse()


# ---------------------------------------------------------------------------
# Async: media.uploads
# ---------------------------------------------------------------------------


class AsyncMediaUploadsWithRawResponse:
    def __init__(self, resource: AsyncMediaUploads) -> None:
        self._resource = resource
        self._client = resource._client

    async def start(
        self,
        *,
        file_name: str,
        mime_type: str,
        size: int,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaUpload]:
        return await self._client._request(
            "POST",
            "/media/uploads",
            cast_to=MediaUpload,
            json_body={"fileName": file_name, "mimeType": mime_type, "size": size},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    async def sign_parts(
        self,
        upload_id: str,
        *,
        part_numbers: Sequence[int],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[list[MediaUploadPart]]:
        return await self._client._request(
            "POST",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}/parts",
            cast_to=_MEDIA_UPLOAD_PART_LIST_ADAPTER,
            json_body={"partNumbers": list(part_numbers)},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    async def complete(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaItem]:
        return await self._client._request(
            "POST",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}/complete",
            cast_to=MediaItem,
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    async def abort(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[None]:
        return await self._client._request(
            "DELETE",
            f"/media/uploads/{encode_path_param(upload_id, 'upload_id')}",
            cast_to=type(None),
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )


class AsyncMediaUploads(AsyncAPIResource):
    """Low-level upload-session calls. ``media.upload_multipart()`` drives them for you."""

    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self._with_raw_response = AsyncMediaUploadsWithRawResponse(self)

    async def start(
        self,
        *,
        file_name: str,
        mime_type: str,
        size: int,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaUpload:
        """Open an upload session for a file of ``size`` bytes."""
        raw = await self._with_raw_response.start(
            file_name=file_name,
            mime_type=mime_type,
            size=size,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        return raw.parse()

    async def sign_parts(
        self,
        upload_id: str,
        *,
        part_numbers: Sequence[int],
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> list[MediaUploadPart]:
        """Signed PUT URLs for up to 100 parts. Valid for an hour, so ask as you go."""
        raw = await self._with_raw_response.sign_parts(
            upload_id,
            part_numbers=part_numbers,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        return raw.parse()

    async def complete(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaItem:
        """Finish the session. Returns the new media item."""
        raw = await self._with_raw_response.complete(
            upload_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        return raw.parse()

    async def abort(
        self,
        upload_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> None:
        """Abort the session and discard any uploaded parts."""
        raw = await self._with_raw_response.abort(
            upload_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )
        raw.parse()


# ---------------------------------------------------------------------------
# Async: media
# ---------------------------------------------------------------------------


class AsyncMediaWithRawResponse:
    def __init__(self, resource: AsyncMedia) -> None:
        self._resource = resource
        self._client = resource._client
        self.uploads = AsyncMediaUploadsWithRawResponse(resource.uploads)

    async def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[AsyncCursorPage[MediaItem]]:
        return await self._client._get_api_list_raw(
            "/media",
            item_type=MediaItem,
            query={"cursor": cursor, "limit": limit},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )

    async def upload(
        self,
        file: FileTypes,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> APIResponse[MediaItem]:
        name_hint = file[0] if isinstance(file, tuple) else _default_file_name(file)
        resolved_name = _require_file_name(file_name, name_hint)
        content, _, mime_hint = await _amaterialize(file)
        resolved_mime = _resolve_upload_mime(mime_type, mime_hint, resolved_name)
        return await self._client._request(
            "POST",
            "/media",
            cast_to=MediaItem,
            files={"file": (resolved_name, content, resolved_mime)},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
                idempotency_key=idempotency_key,
            ),
        )

    async def delete(
        self,
        media_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> APIResponse[None]:
        return await self._client._request(
            "DELETE",
            f"/media/{encode_path_param(media_id, 'media_id')}",
            cast_to=type(None),
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )


class AsyncMedia(AsyncAPIResource):
    def __init__(self, client: AsyncAPIClient) -> None:
        super().__init__(client)
        self.uploads = AsyncMediaUploads(client)
        self._with_raw_response = AsyncMediaWithRawResponse(self)

    def list(
        self,
        *,
        cursor: NotGivenOr[str] = NOT_GIVEN,
        limit: NotGivenOr[int] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> AsyncPaginator[MediaItem]:
        """The workspace's media library, newest first.

        Await it for one page, or ``async for`` over it for every file.
        """
        return self._client._get_api_list(
            "/media",
            item_type=MediaItem,
            query={"cursor": cursor, "limit": limit},
            options=_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            ),
        )

    async def upload(
        self,
        file: FileTypes,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
    ) -> MediaItem:
        """Upload a file in one request (images up to 10 MB, video and PDFs up to 100 MB).

        ``file`` may be a path, raw ``bytes``, a binary stream, or a
        ``(file_name, content, mime_type)`` tuple. Disk reads run in a worker thread and
        content is read once so retries never resend an exhausted stream.
        """
        raw = await self._with_raw_response.upload(
            file,
            file_name=file_name,
            mime_type=mime_type,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
        )
        return raw.parse()

    async def upload_multipart(
        self,
        file: FileContent,
        *,
        file_name: NotGivenOr[str] = NOT_GIVEN,
        mime_type: NotGivenOr[str] = NOT_GIVEN,
        concurrency: int = 4,
        idempotency_key: NotGivenOr[str] = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> MediaItem:
        """Upload a large file through an upload session, streaming parts from disk.

        Starts a session, PUTs every part to its presigned URL (``concurrency`` at a time),
        then completes it. The session is aborted if any step after ``start`` fails,
        including cancellation of the calling task.

        An ``idempotency_key`` is split per step (``<key>:start``, ``<key>:complete``), so
        it must be at most 246 characters. Part signing always uses a fresh key.
        """
        key = _resolve_multipart_key(idempotency_key, extra_headers)
        source = (
            _part_source(file)
            if isinstance(file, bytes)
            else await asyncio.to_thread(_part_source, file)
        )
        if source.size < 1:
            raise ValueError("File must not be empty (size >= 1 byte).")
        resolved_name = _require_file_name(file_name, source.default_name)
        resolved_mime = _resolve_multipart_mime(mime_type, resolved_name)
        size = source.size
        headers = _strip_idempotency_header(extra_headers)
        part_source = source

        session = await self.uploads.start(
            file_name=resolved_name,
            mime_type=resolved_mime,
            size=size,
            idempotency_key=_step_key(key, "start"),
            extra_headers=headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )
        stream_lock = asyncio.Lock()
        try:
            _validate_session(session, size)
            effective_concurrency = max(1, min(concurrency, _MAX_PARTS_PER_SIGN_REQUEST))
            semaphore = asyncio.Semaphore(effective_concurrency)

            async def read_chunk(part_number: int) -> bytes:
                offset, length = _part_range(session, part_number, size)
                if not part_source.blocking:
                    chunk = part_source.read(offset, length)
                elif part_source.is_stream:
                    async with stream_lock:
                        # Shield the reader thread and wait it out on cancellation, so the
                        # lock is never released while a thread still moves the cursor.
                        fut = asyncio.ensure_future(
                            asyncio.to_thread(part_source.read, offset, length)
                        )
                        try:
                            chunk = await asyncio.shield(fut)
                        except BaseException:
                            await asyncio.wait({fut})
                            raise
                else:
                    chunk = await asyncio.to_thread(part_source.read, offset, length)
                return _check_chunk(chunk, length, part_number)

            async def put_part(part: MediaUploadPart) -> None:
                async with semaphore:
                    chunk = await read_chunk(part.part_number)
                    resp = await self._client._send_external_put(
                        part.url, content=chunk, timeout=timeout
                    )
                    await resp.aclose()
                    failure = _put_failure(resp, part.part_number)
                    if failure is not None:
                        raise failure

            for batch in _batches(session.part_count, effective_concurrency):
                # Signed URLs expire, so sign each batch just before uploading it.
                # Signing changes nothing, so it always gets a fresh auto key.
                parts = await self.uploads.sign_parts(
                    session.id,
                    part_numbers=batch,
                    idempotency_key=NOT_GIVEN,
                    extra_headers=headers,
                    extra_query=extra_query,
                    timeout=timeout,
                    max_retries=max_retries,
                )
                if sorted(p.part_number for p in parts) != batch:
                    raise BulkitError(
                        "Server returned unexpected signed part numbers "
                        f"{[p.part_number for p in parts]} for requested batch {batch}."
                    )
                tasks = [asyncio.create_task(put_part(p)) for p in parts]
                try:
                    if tasks:
                        done, pending = await asyncio.wait(
                            tasks, return_when=asyncio.FIRST_EXCEPTION
                        )
                        # result() re-raises a failed part's exception, and raises
                        # CancelledError for a cancelled part, so neither reaches complete().
                        for task in tasks:
                            if task in done:
                                task.result()
                        if pending:
                            raise BulkitError(
                                f"{len(pending)} part upload(s) did not finish; aborting."
                            )
                finally:
                    # Cancel siblings and wait for them so no PUT races with abort().
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)

            return await self.uploads.complete(
                session.id,
                idempotency_key=_step_key(key, "complete"),
                extra_headers=headers,
                extra_query=extra_query,
                timeout=timeout,
                max_retries=max_retries,
            )
        except BaseException:
            # Shielded so abort still reaches the server when the caller's task is cancelled.
            with contextlib.suppress(BaseException):
                await asyncio.shield(
                    self.uploads.abort(
                        session.id,
                        extra_headers=headers,
                        extra_query=extra_query,
                        timeout=timeout,
                        max_retries=max_retries,
                    )
                )
            raise
        finally:
            if part_source.is_stream:
                part_source.restore()

    async def delete(
        self,
        media_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: NotGivenOr[Timeout] = NOT_GIVEN,
        max_retries: NotGivenOr[int] = NOT_GIVEN,
    ) -> None:
        """Delete a file from the media library."""
        raw = await self._with_raw_response.delete(
            media_id,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
            max_retries=max_retries,
        )
        raw.parse()
