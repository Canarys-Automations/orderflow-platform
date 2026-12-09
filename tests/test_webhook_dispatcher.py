"""Unit tests for WebhookDispatcher."""

from __future__ import annotations

import httpx

from orderflow.repository import OrderFlowRepository
from orderflow.services.webhook_dispatcher import WebhookDispatcher


def test_webhook_signature_round_trip(seeded_repo: OrderFlowRepository) -> None:
    dispatcher = WebhookDispatcher(seeded_repo, signing_secret="super-secret-key")
    payload = b'{"event":"order.confirmed","order_id":"ORD-1"}'
    sig = dispatcher.sign_payload(payload)

    assert sig.startswith("sha256=")
    assert WebhookDispatcher.verify_signature(payload, sig, "super-secret-key") is True
    assert WebhookDispatcher.verify_signature(payload, sig, "wrong-secret") is False


def test_webhook_retries_transient_503_and_succeeds(
    seeded_repo: OrderFlowRepository,
) -> None:
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        assert "X-OrderFlow-Signature" in request.headers
        if attempts["count"] < 3:
            return httpx.Response(503, json={"error": "upstream busy"})
        return httpx.Response(200, json={"ok": True})

    dispatcher = WebhookDispatcher(
        repository=seeded_repo,
        signing_secret="secret-abc",
        max_retries=3,
        transport=httpx.MockTransport(handler),
    )
    record = dispatcher.dispatch(
        event_type="order.confirmed",
        target_url="https://hooks.demo.example.com/orders",
        payload={"order_id": "ORD-2026-0002"},
        order_id="ORD-2026-0002",
    )

    assert record.delivered is True
    assert record.attempt_count == 3
    assert record.status_code == 200
