"""FastAPI application factory for OrderFlow Platform."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request, Response

from orderflow import __version__
from orderflow.api.routes import router
from orderflow.config import Settings, get_settings
from orderflow.repository import OrderFlowRepository
from orderflow.services.inventory_service import InventoryService
from orderflow.services.order_service import OrderService
from orderflow.services.webhook_dispatcher import WebhookDispatcher


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and wire the OrderFlow FastAPI application."""
    cfg = settings or get_settings()
    repository = OrderFlowRepository.from_seed_dir(cfg.data_dir)
    inventory_service = InventoryService(repository)
    order_service = OrderService(repository, inventory_service)
    webhook_dispatcher = WebhookDispatcher(
        repository=repository,
        signing_secret=cfg.webhook_signing_secret,
        max_retries=cfg.webhook_max_retries,
        timeout_seconds=cfg.webhook_timeout_seconds,
    )

    application = FastAPI(
        title="OrderFlow Platform API",
        version=__version__,
        description="Order fulfillment, inventory reservation, and signed webhook service.",
    )
    application.state.settings = cfg
    application.state.repository = repository
    application.state.inventory_service = inventory_service
    application.state.order_service = order_service
    application.state.webhook_dispatcher = webhook_dispatcher

    @application.middleware("http")
    async def attach_request_id(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    application.include_router(router)
    return application


app = create_app()
