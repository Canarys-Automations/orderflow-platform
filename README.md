# OrderFlow Platform

Enterprise-grade **Order Fulfillment, Inventory Reservation & Signed Webhook Dispatch** microservice built with Python, FastAPI, Pydantic v2, and Docker.

> **Purpose:** Reference project repository containing realistic application code, domain logic, seed datasets, automated tests, OpenAPI specifications, CI/CD workflows, and engineering issue backlogs for repository analytics, DevOps migration, and GitHub enablement testing.

---

## Architecture Overview

```text
+-------------------+        +------------------------+        +-----------------------+
|   Client / API    | -----> |  FastAPI HTTP Router   | -----> |    OrderService       |
|  (Idempotency-Key)|        |  /api/v1/orders        |        |  - State machine      |
+-------------------+        |  /api/v1/inventory     |        |  - Idempotency check  |
                             |  /api/v1/webhooks      |        +-----------+-----------+
                             +-----------+------------+                    |
                                         |                                 v
                                         v                     +-----------------------+
                             +------------------------+        |   InventoryService    |
                             |  WebhookDispatcher     |        |  - Reserve / Release  |
                             |  - HMAC-SHA256 signing |        |  - Low-stock alerts   |
                             |  - Exponential backoff |        +-----------+-----------+
                             +------------------------+                    |
                                                                           v
                                                               +-----------------------+
                                                               |  InMemory / SQLite    |
                                                               |  Repository Layer     |
                                                               +-----------------------+
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed component design, consistency guarantees, and webhook security semantics.

---

## Key Capabilities

- **Idempotent Order Creation:** Prevents duplicate order charges when clients retry requests with the same `Idempotency-Key`.
- **Inventory Reservation Lifecycle:** Atomic stock reservation on order confirmation, release on cancellation, and low-stock threshold detection.
- **Signed Webhook Delivery:** Outbound event notifications signed using `HMAC-SHA256` (`X-OrderFlow-Signature`) with configurable exponential-backoff retries.
- **Health & Readiness Probes:** `/healthz` and `/readyz` endpoints aligned with Kubernetes liveness/readiness patterns.
- **Sample Seed Datasets:** Pre-populated SKU catalogs, multi-state sample orders, B2B/B2C customer tiers, and webhook delivery logs under `data/`.

---

## Quick Start

### Local Python Setup

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env

# Run API server
uvicorn orderflow.main:app --reload --app-dir src --port 8000
```

### Run Test Suite

```bash
PYTHONPATH=src pytest -v --cov=orderflow
```

### Docker Compose

```bash
docker compose up --build
```

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/healthz` | Liveness check |
| `GET` | `/readyz` | Readiness check including seed catalog status |
| `GET` | `/api/v1/inventory` | List SKU inventory and availability |
| `GET` | `/api/v1/inventory/low-stock` | List SKUs at or below reorder threshold |
| `POST` | `/api/v1/orders` | Create an order (supports `Idempotency-Key`) |
| `GET` | `/api/v1/orders` | List orders with optional status filter |
| `GET` | `/api/v1/orders/{order_id}` | Fetch order details and audit trail |
| `POST` | `/api/v1/orders/{order_id}/cancel` | Cancel order and release reserved stock |
| `GET` | `/api/v1/webhooks/deliveries` | Inspect outbound webhook delivery records |

Full API schema is available in [docs/openapi.yaml](./docs/openapi.yaml).

---

## Repository Layout

```text
orderflow-platform/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── pull_request_template.md
│   └── workflows/ci.yml
├── data/
│   ├── sample_customers.csv
│   ├── sample_orders.json
│   ├── sample_webhook_events.json
│   └── seed_catalog.json
├── docs/
│   └── openapi.yaml
├── src/orderflow/
│   ├── api/routes.py
│   ├── services/
│   │   ├── inventory_service.py
│   │   ├── order_service.py
│   │   └── webhook_dispatcher.py
│   ├── config.py
│   ├── main.py
│   ├── models.py
│   └── repository.py
├── tests/
├── ARCHITECTURE.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── Dockerfile
├── LICENSE
├── SECURITY.md
├── docker-compose.yml
└── pyproject.toml
```

---

## Contributing & Security

- Please read [CONTRIBUTING.md](./CONTRIBUTING.md) before opening a pull request.
- Review [SECURITY.md](./SECURITY.md) for responsible vulnerability disclosure guidelines.
- Licensed under the [MIT License](./LICENSE).
