# Architecture Specification — OrderFlow Platform

## 1. Domain Boundaries

OrderFlow separates synchronous transactional state changes from asynchronous downstream notifications:

1. **API Layer (`src/orderflow/api/routes.py`)**
   - Validates incoming request payloads via Pydantic v2 models.
   - Extracts correlation headers (`X-Request-ID`) and idempotency keys (`Idempotency-Key`).
   - Maps domain exceptions (`InsufficientStockError`, `InvalidOrderTransitionError`, `OrderNotFoundError`) into structured RFC 7807-style JSON errors.

2. **Service Layer (`src/orderflow/services/`)**
   - `OrderService`: Enforces the order state machine (`PENDING` -> `CONFIRMED` -> `SHIPPED` -> `DELIVERED`, or `PENDING`/`CONFIRMED` -> `CANCELLED`).
   - `InventoryService`: Tracks `on_hand` vs `reserved` quantities per SKU so `available = on_hand - reserved`.
   - `WebhookDispatcher`: Signs outbound event payloads using HMAC-SHA256 and retries transient 5xx/429 failures with exponential backoff.

3. **Persistence Layer (`src/orderflow/repository.py`)**
   - Abstract repository contract enabling in-memory/seed testing locally and drop-in migration to PostgreSQL / SQLAlchemy 2.0 in production.

## 2. Order State Machine

```text
              +-------------+
              |   PENDING   |
              +------+------+
                     |
        +------------+------------+
        |                         |
        v                         v
+-------+-------+         +-------+-------+
|   CONFIRMED   | ------> |   CANCELLED   |
+-------+-------+         +---------------+
        |                         ^
        v                         |
+-------+-------+                 | (disallowed once shipped)
|    SHIPPED    |                 |
+-------+-------+
        |
        v
+-------+-------+
|   DELIVERED   |
+---------------+
```

## 3. Idempotency & Concurrency Considerations

- **Current implementation:** Stores a key-to-order mapping in the repository layer.
- **Known roadmap gaps:** See open GitHub Issues for payload-hash validation on reused keys, pessimistic row-level locking (`SELECT ... FOR UPDATE`), and Dead-Letter Queue (DLQ) webhook persistence.

## 4. Configuration & Secrets

All runtime configuration is injected via environment variables (see `.env.example`). Signing secrets and database credentials must never be committed to source control.
