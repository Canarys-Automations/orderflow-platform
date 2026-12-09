"""Inventory reservation, release, and reorder alerting service."""

from __future__ import annotations

from orderflow.exceptions import InsufficientStockError, SkuNotFoundError
from orderflow.models import InventoryItem
from orderflow.repository import OrderFlowRepository


class InventoryService:
    """Manages warehouse stock availability and reservations."""

    def __init__(self, repository: OrderFlowRepository) -> None:
        self._repo = repository

    def list_items(self) -> list[InventoryItem]:
        """Return all inventory records."""
        return self._repo.list_inventory()

    def list_low_stock(self) -> list[InventoryItem]:
        """Return SKUs whose available stock is at or below reorder threshold."""
        return [item for item in self._repo.list_inventory() if item.is_low_stock]

    def reserve_stock(self, sku: str, quantity: int) -> InventoryItem:
        """Reserve stock for an order line item after validating availability."""
        if quantity <= 0:
            raise ValueError("Reservation quantity must be positive")

        item = self._repo.get_inventory(sku)
        if item is None:
            raise SkuNotFoundError(f"SKU '{sku}' not found in catalog")

        if item.available < quantity:
            raise InsufficientStockError(
                f"Insufficient stock for SKU '{sku}': requested {quantity}, "
                f"available {item.available}"
            )

        updated = item.model_copy(update={"reserved": item.reserved + quantity})
        self._repo.save_inventory(updated)
        return updated

    def release_stock(self, sku: str, quantity: int) -> InventoryItem:
        """Release previously reserved stock back to available pool."""
        if quantity <= 0:
            raise ValueError("Release quantity must be positive")

        item = self._repo.get_inventory(sku)
        if item is None:
            raise SkuNotFoundError(f"SKU '{sku}' not found in catalog")

        new_reserved = max(0, item.reserved - quantity)
        updated = item.model_copy(update={"reserved": new_reserved})
        self._repo.save_inventory(updated)
        return updated
