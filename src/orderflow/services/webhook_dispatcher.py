"""Outbound webhook signing and retry dispatcher."""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from collections.abc import Callable
from typing import Any

import httpx

from orderflow.models import WebhookDeliveryRecord
from orderflow.repository import OrderFlowRepository


class WebhookDispatcher:
    """Signs and dispatches order/inventory events with bounded retries."""

    def __init__(
        self,
        repository: OrderFlowRepository,
        signing_secret: str,
        max_retries: int = 3,
        timeout_seconds: float = 5.0,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self._repo = repository
        self._secret = signing_secret.encode("utf-8")
        self._max_retries = max(1, max_retries)
        self._timeout = timeout_seconds
        self._transport = transport
        self._sleep = sleep_fn or (lambda _seconds: None)

    def sign_payload(self, payload_bytes: bytes) -> str:
        """Compute hex HMAC-SHA256 signature for an outbound webhook payload."""
        digest = hmac.new(self._secret, payload_bytes, hashlib.sha256).hexdigest()
        return f"sha256={digest}"

    @staticmethod
    def verify_signature(payload_bytes: bytes, signature: str, secret: str) -> bool:
        """Verify an HMAC-SHA256 webhook signature."""
        expected = "sha256=" + hmac.new(
            secret.encode("utf-8"), payload_bytes, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    def dispatch(
        self,
        event_type: str,
        target_url: str,
        payload: dict[str, Any],
        order_id: str | None = None,
    ) -> WebhookDeliveryRecord:
        """Deliver an event to target_url with exponential backoff on 5xx/429 errors."""
        encoded = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
        headers = {
            "Content-Type": "application/json",
            "X-OrderFlow-Event": event_type,
            "X-OrderFlow-Signature": self.sign_payload(encoded),
        }

        last_status = 0
        last_error: str | None = None
        delivered = False
        attempts = 0

        with httpx.Client(
            timeout=self._timeout, transport=self._transport
        ) as client:
            for attempt in range(1, self._max_retries + 1):
                attempts = attempt
                try:
                    response = client.post(target_url, content=encoded, headers=headers)
                    last_status = response.status_code
                    if 200 <= response.status_code < 300:
                        delivered = True
                        last_error = None
                        break
                    last_error = f"Unexpected HTTP status {response.status_code}"
                    if response.status_code not in (429, 500, 502, 503, 504):
                        break
                except httpx.HTTPError as exc:
                    last_status = 0
                    last_error = str(exc)

                if attempt < self._max_retries:
                    self._sleep(0.25 * (2 ** (attempt - 1)))

        record = WebhookDeliveryRecord(
            delivery_id=f"WHK-{uuid.uuid4().hex[:8].upper()}",
            event_type=event_type,
            order_id=order_id,
            target_url=target_url,
            status_code=last_status,
            attempt_count=attempts,
            delivered=delivered,
            last_error=last_error,
        )
        self._repo.add_webhook_delivery(record)
        return record
