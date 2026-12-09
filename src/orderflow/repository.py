"""In-memory repository initialized from seed JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from orderflow.models import InventoryItem, Order, WebhookDeliveryRecord


class OrderFlowRepository:
    """Thread-unsafe in-memory repository for orders, inventory, and webhook logs."""

    def __init__(self) -> None:
        self._inventory: dict[str, InventoryItem] = {}
        self._orders: dict[str, Order] = {}
        self._idempotency_index: dict[str, str] = {}
        self._webhook_deliveries: list[WebhookDeliveryRecord] = []

    @classmethod
    def from_seed_dir(cls, data_dir: Path) -> OrderFlowRepository:
        """Load initial inventory, sample orders, and webhook records from JSON files."""
        repo = cls()
        catalog_path = data_dir / "seed_catalog.json"
        if catalog_path.exists():
            for raw in json.loads(catalog_path.read_text(encoding="utf-8")):
                item = InventoryItem(**raw)
                repo._inventory[item.sku] = item

        orders_path = data_dir / "sample_orders.json"
        if orders_path.exists():
            for raw in json.loads(orders_path.read_text(encoding="utf-8")):
                order = Order(**raw)
                repo._orders[order.order_id] = order
                if order.idempotency_key:
                    repo._idempotency_index[order.idempotency_key] = order.order_id

        webhooks_path = data_dir / "sample_webhook_events.json"
        if webhooks_path.exists():
            for raw in json.loads(webhooks_path.read_text(encoding="utf-8")):
                repo._webhook_deliveries.append(WebhookDeliveryRecord(**raw))

        return repo

    # Inventory operations
    def list_inventory(self) -> list[InventoryItem]:
        """Return all SKU inventory entries sorted by SKU."""
        return [self._inventory[k] for k in sorted(self._inventory)]

    def get_inventory(self, sku: str) -> InventoryItem | None:
        """Fetch an inventory record by SKU."""
        return self._inventory.get(sku)

    def save_inventory(self, item: InventoryItem) -> None:
        """Persist updated inventory item state."""
        self._inventory[item.sku] = item

    # Order operations
    def list_orders(self) -> list[Order]:
        """Return all orders sorted newest first."""
        return sorted(self._orders.values(), key=lambda o: o.created_at, reverse=True)

    def get_order(self, order_id: str) -> Order | None:
        """Fetch an order by ID."""
        return self._orders.get(order_id)

    def get_order_by_idempotency_key(self, key: str) -> Order | None:
        """Return existing order linked to the given idempotency key."""
        order_id = self._idempotency_index.get(key)
        return self._orders.get(order_id) if order_id else None

    def save_order(self, order: Order) -> None:
        """Persist order and update idempotency lookup index."""
        self._orders[order.order_id] = order
        if order.idempotency_key:
            self._idempotency_index[order.idempotency_key] = order.order_id

    # Webhook delivery logs
    def list_webhook_deliveries(self) -> list[WebhookDeliveryRecord]:
        """Return recorded webhook deliveries."""
        return list(self._webhook_deliveries)

    def add_webhook_delivery(self, record: WebhookDeliveryRecord) -> None:
        """Append a webhook delivery audit record."""
        self._webhook_deliveries.append(record)
