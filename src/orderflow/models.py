"""Domain models and request/response schemas for OrderFlow."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field


class OrderStatus(str, Enum):
    """Supported states in the order lifecycle."""

    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class OrderLineItemRequest(BaseModel):
    """Line item submitted when creating an order."""

    sku: str = Field(..., min_length=3, max_length=64)
    quantity: int = Field(..., gt=0, le=1000)


class CreateOrderRequest(BaseModel):
    """Payload to create a new order."""

    customer_id: str = Field(..., min_length=3, max_length=64)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    items: list[OrderLineItemRequest] = Field(..., min_length=1)


class OrderLineItem(BaseModel):
    """Persisted order line item with captured unit price."""

    sku: str
    quantity: int
    unit_price_cents: int


class Order(BaseModel):
    """Persisted order aggregate."""

    order_id: str
    customer_id: str
    idempotency_key: str | None = None
    status: OrderStatus = OrderStatus.PENDING
    currency: str = "USD"
    items: list[OrderLineItem]
    total_cents: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    audit_trail: list[str] = Field(default_factory=list)


class InventoryItem(BaseModel):
    """Warehouse SKU inventory record."""

    sku: str
    name: str
    category: str
    warehouse_zone: str
    unit_price_cents: int
    on_hand: int = Field(..., ge=0)
    reserved: int = Field(..., ge=0)
    reorder_threshold: int = Field(..., ge=0)

    @property
    def available(self) -> int:
        """Return unreserved stock available for new orders."""
        return max(0, self.on_hand - self.reserved)

    @property
    def is_low_stock(self) -> bool:
        """Return True when available stock meets or falls below reorder threshold."""
        return self.available <= self.reorder_threshold


class WebhookDeliveryRecord(BaseModel):
    """Audit record of an outbound webhook dispatch attempt."""

    delivery_id: str
    event_type: str
    order_id: str | None = None
    target_url: str
    status_code: int
    attempt_count: int
    delivered: bool
    last_error: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
