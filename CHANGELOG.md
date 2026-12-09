# Changelog

All notable changes to **OrderFlow Platform** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Added
- OpenAPI 3.1 contract in `docs/openapi.yaml`.
- Sample B2B/B2C datasets under `data/`.

## [1.1.0] - 2026-10-15
### Added
- Outbound `WebhookDispatcher` with `HMAC-SHA256` signatures and exponential-backoff retries.
- Low-stock inventory threshold detection endpoint (`/api/v1/inventory/low-stock`).
- Correlation ID propagation middleware (`X-Request-ID`).

### Fixed
- Prevented cancelling orders already in `SHIPPED` or `DELIVERED` state.

## [1.0.0] - 2026-08-01
### Added
- Initial release of OrderFlow API (`/api/v1/orders`, `/api/v1/inventory`).
- Idempotency-key deduplication for order creation.
- Docker and Docker Compose local runtime configuration.
