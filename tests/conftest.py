"""Shared pytest fixtures for OrderFlow tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orderflow.config import Settings
from orderflow.main import create_app
from orderflow.repository import OrderFlowRepository
from orderflow.services.inventory_service import InventoryService
from orderflow.services.order_service import OrderService

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture()
def seeded_repo() -> OrderFlowRepository:
    """Return a fresh repository seeded from sample JSON data."""
    return OrderFlowRepository.from_seed_dir(DATA_DIR)


@pytest.fixture()
def inventory_service(seeded_repo: OrderFlowRepository) -> InventoryService:
    """Return an InventoryService backed by seeded_repo."""
    return InventoryService(seeded_repo)


@pytest.fixture()
def order_service(
    seeded_repo: OrderFlowRepository,
    inventory_service: InventoryService,
) -> OrderService:
    """Return an OrderService backed by seeded_repo."""
    return OrderService(seeded_repo, inventory_service)


@pytest.fixture()
def client() -> TestClient:
    """Return a FastAPI TestClient using an isolated seeded app instance."""
    settings = Settings(data_dir=DATA_DIR, webhook_signing_secret="test-secret-123")
    app = create_app(settings=settings)
    return TestClient(app)
