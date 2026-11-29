from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from collections.abc import Callable, Mapping, Sequence

from pydantic import ValidationError

from bulkit._exceptions import WebhookVerificationError
from bulkit.types.webhook import WEBHOOK_EVENT_ADAPTER, WebhookEvent

__all__ = ["SIGNATURE_HEADER", "sign_webhook_payload", "verify_webhook"]

SIGNATURE_HEADER = "x-bulkit-signature"
DEFAULT_TOLERANCE_SECONDS = 300

_TIMESTAMP_RE = re.compile(r"[0-9]+")


def _to_bytes(payload: str | bytes) -> bytes:
    return payload.encode("utf-8") if isinstance(payload, str) else bytes(payload)


def _compute_signature(secret: str, timestamp: int, raw: bytes) -> str:
    message = f"{timestamp}.".encode() + raw
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _get_header(headers: Mapping[str, str | Sequence[str]], name: str) -> str | None:
    lowered = name.lower()
    for key, value in headers.items():
        if key.lower() != lowered:
            continue
        if isinstance(value, str):
            return value
        if len(value) > 0:
            first = value[0]
            return first if isinstance(first, str) else None  # pyright: ignore[reportUnnecessaryIsInstance]
        return None
    return None


def _parse_signature_header(header: str) -> tuple[int, list[str]]:
    timestamp: int | None = None
    signatures: list[str] = []
    for part in header.split(","):
        key, sep, value = part.strip().partition("=")
        if not sep:
            continue
        if key == "t":
            timestamp = int(value) if _TIMESTAMP_RE.fullmatch(value) else None
        elif key == "v1" and value:
            signatures.append(value)
    if timestamp is None or not signatures:
        raise WebhookVerificationError(f"Malformed {SIGNATURE_HEADER} header.")
    return timestamp, signatures


def verify_webhook(
    payload: str | bytes,
    headers: Mapping[str, str | Sequence[str]],
    *,
    secret: str,
    tolerance_seconds: int | None = DEFAULT_TOLERANCE_SECONDS,
    _now: Callable[[], float] | None = None,
) -> WebhookEvent:
    """Verify a webhook delivery and return the parsed event.

    ``payload`` MUST be the raw request body exactly as received — re-serialized JSON has
    different key order and whitespace and so produces a different signature.

    Pass ``tolerance_seconds=None`` to disable the replay-window check.

    Raises:
        WebhookVerificationError: if the header, timestamp, signature or body does not check out.
    """
    raw = _to_bytes(payload)

    header = _get_header(headers, SIGNATURE_HEADER)
    if not header:
        raise WebhookVerificationError(f"Missing {SIGNATURE_HEADER} header.")

    timestamp, signatures = _parse_signature_header(header)

    if tolerance_seconds is not None:
        now = int(_now() if _now is not None else time.time())
        if abs(now - timestamp) > tolerance_seconds:
            raise WebhookVerificationError("Webhook timestamp is outside the tolerance window.")

    expected = _compute_signature(secret, timestamp, raw).encode("ascii")
    # Compare bytes, not str: compare_digest raises TypeError on non-ASCII str input.
    matched = False
    for candidate in signatures:
        if hmac.compare_digest(expected, candidate.encode("utf-8")):
            matched = True
    if not matched:
        raise WebhookVerificationError("Webhook signature does not match.")

    try:
        parsed: object = json.loads(raw)
    except ValueError as exc:
        raise WebhookVerificationError("Webhook body is not valid JSON.") from exc
    if not isinstance(parsed, dict):
        raise WebhookVerificationError("Webhook body is not valid JSON.")

    try:
        return WEBHOOK_EVENT_ADAPTER.validate_python(parsed)
    except ValidationError as exc:
        raise WebhookVerificationError("Webhook body does not match the event schema.") from exc


def sign_webhook_payload(payload: str | bytes, secret: str, timestamp: int | None = None) -> str:
    """Compute the ``x-bulkit-signature`` header value for a payload. Useful for testing receivers."""
    ts = int(time.time()) if timestamp is None else timestamp
    return f"t={ts},v1={_compute_signature(secret, ts, _to_bytes(payload))}"
