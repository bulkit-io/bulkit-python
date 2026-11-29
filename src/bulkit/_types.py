from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import BinaryIO, Literal, TypeVar, Union

import httpx
from typing_extensions import TypeAlias, TypedDict

T = TypeVar("T")


class NotGiven:
    """Sentinel type indicating an optional argument was omitted by the caller.

    Used instead of ``None`` so unset optional fields are stripped completely
    from JSON payloads (required by Bulkit's strict ``forbidNonWhitelisted``
    validation).
    """

    def __bool__(self) -> Literal[False]:
        return False

    def __repr__(self) -> str:
        return "NOT_GIVEN"


NOT_GIVEN = NotGiven()

# Stainless-style aliases
Omit: TypeAlias = NotGiven
OMIT = NOT_GIVEN

NotGivenOr: TypeAlias = Union[T, NotGiven]

Headers: TypeAlias = Mapping[str, str]
QueryValue: TypeAlias = Union[str, int, float, bool, NotGiven, None]
Query: TypeAlias = Mapping[str, Union[QueryValue, Sequence[QueryValue]]]
Timeout: TypeAlias = Union[float, httpx.Timeout]
HTTPMethod: TypeAlias = Literal["GET", "POST", "PUT", "DELETE"]

FileContent: TypeAlias = Union[bytes, BinaryIO, Path, str]
FileTuple: TypeAlias = tuple[str, Union[bytes, BinaryIO], str]
FileTypes: TypeAlias = Union[FileContent, FileTuple]


class RequestOptions(TypedDict, total=False):
    extra_headers: Headers | None
    extra_query: Query | None
    timeout: NotGivenOr[Timeout]
    max_retries: NotGivenOr[int]
    idempotency_key: NotGivenOr[str]
