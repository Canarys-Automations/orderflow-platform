"""HTTP API router for OrderFlow Platform."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query, Request, Response, status

from orderflow.exceptions import (
    InsufficientStockError,
    InvalidOrderTransitionError,
    OrderNotFoundError,
    SkuNotFoundError,
)
from orderflow.models import (
    CreateOrderRequest,
    InventoryItem,
    Order,
    OrderStatus,
    WebhookDeliveryRecord,
)
from orderflow.services.inventory_service import InventoryService
from orderflow.services.order_service import OrderService

router = APIRouter()


def _order_service(request: Request) -> OrderService:
    return request.app.state.order_service


def _inventory_service(request: Request) -> InventoryService:
    return request.app.state.inventory_service


@router.get("/healthz")
def healthz() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}


@router.get("/readyz")
def readyz(request: Request) -> dict[str, object]:
    """Readiness probe reporting loaded catalog size."""
    items = _inventory_service(request).list_items()
    return {"status": "ready", "catalog_skus": len(items)}


@router.get("/api/v1/inventory", response_model=list[InventoryItem])
def list_inventory(request: Request) -> list[InventoryItem]:
    """List all SKU inventory entries."""
    return _inventory_service(request).list_items()


@router.get("/api/v1/inventory/low-stock", response_model=list[InventoryItem])
def list_low_stock(request: Request) -> list[InventoryItem]:
    """List SKUs at or below reorder threshold."""
    return _inventory_service(request).list_low_stock()


@router.get("/api/v1/orders", response_model=list[Order])
def list_orders(
    request: Request,
    order_status: Annotated[OrderStatus | None, Query(alias="status")] = None,
) -> list[Order]:
    """List orders with optional status filter."""
    return _order_service(request).list_orders(status=order_status)


@router.post("/api/v1/orders", response_model=Order)
def create_order(
    payload: CreateOrderRequest,
    request: Request,
    response: Response,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Order:
    """Create a new order and reserve stock idempotently."""
    try:
        order, created = _order_service(request).create_order(
            payload, idempotency_key=idempotency_key
        )
    except SkuNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except InsufficientStockError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return order


@router.get("/api/v1/orders/{order_id}", response_model=Order)
def get_order(order_id: str, request: Request) -> Order:
    """Fetch a single order by ID."""
    try:
        return _order_service(request).get_order(order_id)
    except OrderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.post("/api/v1/orders/{order_id}/cancel", response_model=Order)
def cancel_order(order_id: str, request: Request) -> Order:
    """Cancel an order and release reserved inventory."""
    try:
        return _order_service(request).cancel_order(order_id)
    except OrderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except InvalidOrderTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get("/api/v1/webhooks/deliveries", response_model=list[WebhookDeliveryRecord])
def list_webhook_deliveries(request: Request) -> list[WebhookDeliveryRecord]:
    """List outbound webhook delivery audit logs."""
    return request.app.state.repository.list_webhook_deliveries()
