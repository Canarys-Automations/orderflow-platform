"""Runtime settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Application runtime configuration."""

    app_name: str = os.getenv("APP_NAME", "orderflow-platform")
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    webhook_signing_secret: str = os.getenv(
        "WEBHOOK_SIGNING_SECRET", "local-dev-signing-secret"
    )
    webhook_max_retries: int = int(os.getenv("WEBHOOK_MAX_RETRIES", "3"))
    webhook_timeout_seconds: float = float(os.getenv("WEBHOOK_TIMEOUT_SECONDS", "5.0"))
    data_dir: Path = Path(
        os.getenv(
            "ORDERFLOW_DATA_DIR",
            str(Path(__file__).resolve().parents[2] / "data"),
        )
    )


def get_settings() -> Settings:
    """Return current immutable settings snapshot."""
    return Settings()
