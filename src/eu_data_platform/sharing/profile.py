"""Generate Delta Sharing .share profiles for enterprise customers."""

from __future__ import annotations

import json
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.warehouse import GOLD_TABLES

SHARE_NAME = "eu_data_gold"
SCHEMA_NAME = "gold"


def generate_share_profile(
    *,
    customer: str,
    endpoint: str | None = None,
    bearer_token: str | None = None,
    expires_days: int = 365,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or load_settings()
    token = bearer_token or settings.sharing_token or secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(days=expires_days)
    profile = {
        "shareCredentialsVersion": 1,
        "endpoint": (endpoint or settings.sharing_endpoint).rstrip("/"),
        "bearerToken": token,
        "expirationTime": expires.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "customer": customer,
        "share": SHARE_NAME,
        "schema": SCHEMA_NAME,
        "tables": [f"{SHARE_NAME}.{SCHEMA_NAME}.{name}" for name in GOLD_TABLES],
    }
    _validate_profile(profile)
    return profile


def write_share_profile(profile: dict[str, Any], path: Path) -> Path:
    _validate_profile(profile)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    return path


def _validate_profile(profile: dict[str, Any]) -> None:
    required = ("shareCredentialsVersion", "endpoint", "bearerToken")
    missing = [field for field in required if not profile.get(field)]
    if missing:
        raise ValueError(f"Delta Sharing profile missing {', '.join(missing)}")
    if profile["shareCredentialsVersion"] != 1:
        raise ValueError("shareCredentialsVersion must be 1")
    if not str(profile["endpoint"]).startswith(("https://", "http://")):
        raise ValueError("endpoint must be an HTTP(S) URL")
