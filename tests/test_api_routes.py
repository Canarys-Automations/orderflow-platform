"""API integration tests for OrderFlow HTTP endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_and_readiness_probes(client: TestClient) -> None:
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert "X-Request-ID" in health.headers

    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "catalog_skus": 8}


def test_create_get_and_cancel_order_flow(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": "api-test-idem-01"},
        json={
            "customer_id": "CUST-B2B-102",
            "currency": "USD",
            "items": [{"sku": "SKU-NET-1001", "quantity": 2}],
        },
    )
    assert create_resp.status_code == 201
    created_order = create_resp.json()
    order_id = created_order["order_id"]

    replay_resp = client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": "api-test-idem-01"},
        json={
            "customer_id": "CUST-B2B-102",
            "currency": "USD",
            "items": [{"sku": "SKU-NET-1001", "quantity": 2}],
        },
    )
    assert replay_resp.status_code == 200
    assert replay_resp.json()["order_id"] == order_id

    get_resp = client.get(f"/api/v1/orders/{order_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "CONFIRMED"

    cancel_resp = client.post(f"/api/v1/orders/{order_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "CANCELLED"


def test_list_orders_filtered_by_status(client: TestClient) -> None:
    resp = client.get("/api/v1/orders", params={"status": "DELIVERED"})
    assert resp.status_code == 200
    orders = resp.json()
    assert len(orders) == 1
    assert orders[0]["order_id"] == "ORD-2026-0001"


def test_list_webhook_deliveries(client: TestClient) -> None:
    resp = client.get("/api/v1/webhooks/deliveries")
    assert resp.status_code == 200
    assert len(resp.json()) == 3
