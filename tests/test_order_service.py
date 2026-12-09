"""Unit tests for OrderService."""

from __future__ import annotations

import pytest

from orderflow.exceptions import InsufficientStockError, InvalidOrderTransitionError
from orderflow.models import CreateOrderRequest, OrderLineItemRequest, OrderStatus
from orderflow.services.inventory_service import InventoryService
from orderflow.services.order_service import OrderService


def test_create_order_reserves_stock_and_computes_total(
    order_service: OrderService,
    inventory_service: InventoryService,
) -> None:
    before_item = next(
        i for i in inventory_service.list_items() if i.sku == "SKU-PER-3002"
    )
    request = CreateOrderRequest(
        customer_id="CUST-B2B-101",
        items=[OrderLineItemRequest(sku="SKU-PER-3002", quantity=3)],
    )
    order, created = order_service.create_order(request, idempotency_key="idem-new-01")

    assert created is True
    assert order.status == OrderStatus.CONFIRMED
    assert order.total_cents == 3 * 5500

    after_item = next(
        i for i in inventory_service.list_items() if i.sku == "SKU-PER-3002"
    )
    assert after_item.available == before_item.available - 3


def test_create_order_returns_existing_for_duplicate_idempotency_key(
    order_service: OrderService,
) -> None:
    request = CreateOrderRequest(
        customer_id="CUST-B2B-101",
        items=[OrderLineItemRequest(sku="SKU-CAB-5001", quantity=2)],
    )
    first, created_first = order_service.create_order(
        request, idempotency_key="idem-repeat-01"
    )
    second, created_second = order_service.create_order(
        request, idempotency_key="idem-repeat-01"
    )

    assert created_first is True
    assert created_second is False
    assert first.order_id == second.order_id


def test_create_order_rolls_back_partial_reservations_on_failure(
    order_service: OrderService,
    inventory_service: InventoryService,
) -> None:
    before = next(
        i for i in inventory_service.list_items() if i.sku == "SKU-CAB-5001"
    ).available
    request = CreateOrderRequest(
        customer_id="CUST-B2B-101",
        items=[
            OrderLineItemRequest(sku="SKU-CAB-5001", quantity=5),
            OrderLineItemRequest(sku="SKU-PWR-4001", quantity=500),
        ],
    )
    with pytest.raises(InsufficientStockError):
        order_service.create_order(request)

    after = next(
        i for i in inventory_service.list_items() if i.sku == "SKU-CAB-5001"
    ).available
    assert after == before


def test_cancel_shipped_order_raises_transition_error(
    order_service: OrderService,
) -> None:
    with pytest.raises(InvalidOrderTransitionError):
        order_service.cancel_order("ORD-2026-0004")
