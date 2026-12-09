"""Unit tests for InventoryService."""

from __future__ import annotations

import pytest

from orderflow.exceptions import InsufficientStockError, SkuNotFoundError
from orderflow.services.inventory_service import InventoryService


def test_list_items_loads_seed_catalog(inventory_service: InventoryService) -> None:
    items = inventory_service.list_items()
    assert len(items) == 8
    assert items[0].sku == "SKU-CAB-5001"


def test_reserve_and_release_stock_updates_availability(
    inventory_service: InventoryService,
) -> None:
    before = next(
        item for item in inventory_service.list_items() if item.sku == "SKU-NET-1001"
    )
    reserved = inventory_service.reserve_stock("SKU-NET-1001", 5)
    assert reserved.reserved == before.reserved + 5
    assert reserved.available == before.available - 5

    released = inventory_service.release_stock("SKU-NET-1001", 5)
    assert released.reserved == before.reserved
    assert released.available == before.available


def test_reserve_stock_raises_on_insufficient_inventory(
    inventory_service: InventoryService,
) -> None:
    with pytest.raises(InsufficientStockError):
        inventory_service.reserve_stock("SKU-PWR-4001", 999)


def test_reserve_stock_raises_on_unknown_sku(
    inventory_service: InventoryService,
) -> None:
    with pytest.raises(SkuNotFoundError):
        inventory_service.reserve_stock("SKU-DOES-NOT-EXIST", 1)


def test_list_low_stock_detects_items_at_or_below_threshold(
    inventory_service: InventoryService,
) -> None:
    low_skus = {item.sku for item in inventory_service.list_low_stock()}
    assert "SKU-NET-1002" in low_skus
    assert "SKU-PWR-4001" in low_skus
