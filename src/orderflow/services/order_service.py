"""Order creation, idempotency, and lifecycle state machine service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from orderflow.exceptions import (
    InvalidOrderTransitionError,
    OrderNotFoundError,
    SkuNotFoundError,
)
from orderflow.models import CreateOrderRequest, Order, OrderLineItem, OrderStatus
from orderflow.repository import OrderFlowRepository
from orderflow.services.inventory_service import InventoryService

_CANCELLABLE_STATES = {OrderStatus.PENDING, OrderStatus.CONFIRMED}


class OrderService:
    """Coordinates order lifecycle transitions and stock reservations."""

    def __init__(
        self,
        repository: OrderFlowRepository,
        inventory_service: InventoryService,
    ) -> None:
        self._repo = repository
        self._inventory = inventory_service

    def list_orders(self, status: OrderStatus | None = None) -> list[Order]:
        """List orders optionally filtered by lifecycle status."""
        orders = self._repo.list_orders()
        if status is None:
            return orders
        return [order for order in orders if order.status == status]

    def get_order(self, order_id: str) -> Order:
        """Fetch an order or raise OrderNotFoundError."""
        order = self._repo.get_order(order_id)
        if order is None:
            raise OrderNotFoundError(f"Order '{order_id}' not found")
        return order

    def create_order(
        self,
        request: CreateOrderRequest,
        idempotency_key: str | None = None,
    ) -> tuple[Order, bool]:
        """Create an order and reserve stock, returning (order, created_new)."""
        if idempotency_key:
            existing = self._repo.get_order_by_idempotency_key(idempotency_key)
            if existing is not None:
                return existing, False

        resolved_items: list[OrderLineItem] = []
        reserved_pairs: list[tuple[str, int]] = []

        try:
            for req_item in request.items:
                catalog_item = self._repo.get_inventory(req_item.sku)
                if catalog_item is None:
                    raise SkuNotFoundError(f"SKU '{req_item.sku}' not found in catalog")

                self._inventory.reserve_stock(req_item.sku, req_item.quantity)
                reserved_pairs.append((req_item.sku, req_item.quantity))
                resolved_items.append(
                    OrderLineItem(
                        sku=req_item.sku,
                        quantity=req_item.quantity,
                        unit_price_cents=catalog_item.unit_price_cents,
                    )
                )
        except Exception:
            # Roll back partial stock reservations when a subsequent line item fails.
            for sku, qty in reserved_pairs:
                self._inventory.release_stock(sku, qty)
            raise

        total_cents = sum(
            item.quantity * item.unit_price_cents for item in resolved_items
        )
        now = datetime.now(UTC)
        order = Order(
            order_id=f"ORD-{now.year}-{uuid.uuid4().hex[:8].upper()}",
            customer_id=request.customer_id,
            idempotency_key=idempotency_key,
            status=OrderStatus.CONFIRMED,
            currency=request.currency,
            items=resolved_items,
            total_cents=total_cents,
            created_at=now,
            updated_at=now,
            audit_trail=[
                "Order created in PENDING state",
                f"Reserved inventory for {len(resolved_items)} line item(s)",
                "Order confirmed",
            ],
        )
        self._repo.save_order(order)
        return order, True

    def cancel_order(self, order_id: str) -> Order:
        """Cancel an eligible order and release its reserved stock."""
        order = self.get_order(order_id)
        if order.status not in _CANCELLABLE_STATES:
            raise InvalidOrderTransitionError(
                f"Cannot cancel order '{order_id}' in state '{order.status.value}'"
            )

        for item in order.items:
            self._inventory.release_stock(item.sku, item.quantity)

        updated = order.model_copy(
            update={
                "status": OrderStatus.CANCELLED,
                "updated_at": datetime.now(UTC),
                "audit_trail": [
                    *order.audit_trail,
                    "Order cancelled; released reserved inventory",
                ],
            }
        )
        self._repo.save_order(updated)
        return updated
