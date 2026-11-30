from __future__ import annotations

import json
from typing import Any

import pytest

from bulkit import SIGNATURE_HEADER, WebhookVerificationError, sign_webhook_payload, verify_webhook
from bulkit.types.webhook import (
    UnknownWebhookEvent,
    WebhookChannelNeedsReconnectEvent,
    WebhookPostEvent,
    WebhookTestEvent,
)
from conftest import payload

SECRET = "whsec_test"


def event_body(event: str) -> bytes:
    data: dict[str, Any] = {}
    if event in ("post.published", "post.failed", "post.partially_failed"):
        data = payload("WebhookPostData")
    elif event == "channel.needs_reconnect":
        data = payload("WebhookChannelData")
    return json.dumps(
        {"id": "evt_1", "type": event, "createdAt": "2026-01-01T00:00:00Z", "data": data}
    ).encode()


@pytest.mark.parametrize(
    "event,model",
    [
        ("post.published", WebhookPostEvent),
        ("post.failed", WebhookPostEvent),
        ("post.partially_failed", WebhookPostEvent),
        ("channel.needs_reconnect", WebhookChannelNeedsReconnectEvent),
        ("webhook.test", WebhookTestEvent),
        ("post.archived", UnknownWebhookEvent),
    ],
)
@pytest.mark.parametrize("as_bytes", [True, False])
async def test_events_and_unwrap(
    client: Any, event: str, model: type[object], as_bytes: bool
) -> None:
    raw = event_body(event)
    body = raw if as_bytes else raw.decode()
    headers = {SIGNATURE_HEADER: sign_webhook_payload(body, SECRET)}
    assert SIGNATURE_HEADER == "x-bulkit-signature"
    parsed = verify_webhook(body, headers, secret=SECRET)
    assert type(parsed) is model
    assert type(client.webhooks.unwrap(body, headers, secret=SECRET)) is model


@pytest.mark.parametrize("name", [SIGNATURE_HEADER, "X-Bulkit-Signature", "X-BULKIT-SIGNATURE"])
@pytest.mark.parametrize("sequence", [False, True])
def test_headers(name: str, sequence: bool) -> None:
    body = event_body("webhook.test")
    signature = sign_webhook_payload(body, SECRET, timestamp=100)
    signature = signature.replace("v1=", "v1=wrong,v1=")
    assert (
        verify_webhook(
            body, {name: [signature] if sequence else signature}, secret=SECRET, _now=lambda: 100
        ).id
        == "evt_1"
    )


@pytest.mark.parametrize(
    "header",
    [
        "t=+5,v1=x",
        "t= 5,v1=x",
        "t=5_0,v1=x",
        "t=\u0665,v1=x",
        "v1=x",
        "t=5",
        "t=5,v1=",
        "t=5,v1=é",
        "nonsense",
        "t=" + "9" * 5000 + ",v1=x",
    ],
)
def test_malformed_signature(header: str) -> None:
    with pytest.raises(WebhookVerificationError):
        verify_webhook(
            event_body("webhook.test"),
            {SIGNATURE_HEADER: header},
            secret=SECRET,
            tolerance_seconds=None,
        )


@pytest.mark.parametrize("failure", ["missing", "tampered", "secret", "expired", "future"])
def test_rejected_delivery(failure: str) -> None:
    body = event_body("webhook.test")
    headers = (
        {}
        if failure == "missing"
        else {SIGNATURE_HEADER: sign_webhook_payload(body, SECRET, timestamp=1000)}
    )
    with pytest.raises(WebhookVerificationError):
        verify_webhook(
            body + b" " if failure == "tampered" else body,
            headers,
            secret="wrong" if failure == "secret" else SECRET,
            _now=lambda: 2000 if failure == "expired" else 0 if failure == "future" else 1000,
        )
    if failure in ("expired", "future"):
        assert verify_webhook(body, headers, secret=SECRET, tolerance_seconds=None).id == "evt_1"


@pytest.mark.parametrize("body", [b"not JSON", b"[]", b"null", b"42", b"{}"])
def test_invalid_event_body(body: bytes) -> None:
    with pytest.raises(WebhookVerificationError):
        verify_webhook(body, {SIGNATURE_HEADER: sign_webhook_payload(body, SECRET)}, secret=SECRET)


@pytest.mark.parametrize("kind", ["length", "signatures"])
def test_signature_resource_caps(kind: str) -> None:
    body = event_body("webhook.test")
    signature = sign_webhook_payload(body, SECRET)
    header = signature + ("," + "x" * 8192 if kind == "length" else ",v1=x" * 16)
    with pytest.raises(WebhookVerificationError):
        verify_webhook(body, {SIGNATURE_HEADER: header}, secret=SECRET)


@pytest.mark.parametrize("event", ["post.published", "channel.needs_reconnect"])
def test_authentic_schema_drift_preserves_envelope(event: str) -> None:
    envelope = json.loads(event_body(event))
    envelope["data"] = {"future": [1, {"field": "value"}]}
    body = json.dumps(envelope).encode()
    parsed = verify_webhook(
        body, {SIGNATURE_HEADER: sign_webhook_payload(body, SECRET)}, secret=SECRET
    )
    assert type(parsed) is UnknownWebhookEvent
    assert parsed.id == envelope["id"]
    assert parsed.type == envelope["type"]
    assert parsed.created_at == envelope["createdAt"]
    assert parsed.data == envelope["data"]


@pytest.mark.parametrize("missing", ["id", "type", "createdAt"])
def test_authentic_incomplete_envelope(missing: str) -> None:
    envelope = json.loads(event_body("post.published"))
    del envelope[missing]
    body = json.dumps(envelope).encode()
    with pytest.raises(WebhookVerificationError):
        verify_webhook(body, {SIGNATURE_HEADER: sign_webhook_payload(body, SECRET)}, secret=SECRET)


def test_empty_header_sequence() -> None:
    with pytest.raises(WebhookVerificationError):
        verify_webhook(event_body("webhook.test"), {"X-Bulkit-Signature": []}, secret=SECRET)


def test_non_mapping_headers() -> None:
    body = event_body("webhook.test")

    class EnvironHeaders:
        def items(self) -> list[tuple[str, str]]:
            return [("X-Bulkit-Signature", sign_webhook_payload(body, SECRET))]

    assert verify_webhook(body, EnvironHeaders(), secret=SECRET).id == "evt_1"
