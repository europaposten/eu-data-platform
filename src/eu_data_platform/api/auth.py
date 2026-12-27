"""Multi-tenant API keys, scopes, rate limits and usage logging."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Header, HTTPException, Request

from eu_data_platform.api.keys import (
    bootstrap_legacy_key,
    connect,
    find_by_raw_key,
    hash_key,
)
from eu_data_platform.api.plans import rate_limit_for
from eu_data_platform.config import Settings, load_settings

_WINDOWS: dict[str, deque[float]] = defaultdict(deque)


@dataclass
class Principal:
    key_id: str
    tenant_id: str
    customer: str
    tier: str
    scopes: list[str]
    rate_limit: int
    remaining: int


def bootstrap(settings: Settings | None = None) -> None:
    bootstrap_legacy_key(settings)


def log_usage(
    tenant_id: str,
    path: str,
    status_code: int,
    settings: Settings | None = None,
) -> None:
    con = connect(settings)
    con.execute(
        "INSERT INTO usage_logs (tenant_id, path, status_code, created_at) VALUES (?, ?, ?, ?)",
        (tenant_id, path, status_code, datetime.now(UTC).isoformat()),
    )
    con.commit()
    con.close()


def usage_count(settings: Settings | None = None) -> int:
    con = connect(settings)
    count = con.execute("SELECT COUNT(*) FROM usage_logs").fetchone()[0]
    con.close()
    return int(count)


def reset_rate_limits() -> None:
    _WINDOWS.clear()


def extract_api_key(
    x_api_key: str | None,
    authorization: str | None,
) -> str | None:
    if x_api_key:
        return x_api_key.strip()
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return None


def authenticate(
    request: Request,
    raw_key: str | None,
    settings: Settings | None = None,
) -> Principal:
    settings = settings or load_settings()
    if not raw_key:
        raise HTTPException(status_code=401, detail="Missing API key")
    record = find_by_raw_key(raw_key, settings)
    if record is None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not record.active:
        raise HTTPException(status_code=403, detail="API key revoked")
    limit = rate_limit_for(record.tier, settings.rate_limit_per_minute)
    now = time.time()
    window = _WINDOWS[record.key_id]
    while window and now - window[0] > 60:
        window.popleft()
    remaining = max(limit - len(window), 0)
    if len(window) >= limit:
        log_usage(record.tenant_id, request.url.path, 429, settings)
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
            },
        )
    window.append(now)
    remaining = max(limit - len(window), 0)
    principal = Principal(
        key_id=record.key_id,
        tenant_id=record.tenant_id,
        customer=record.customer,
        tier=record.tier,
        scopes=list(record.scopes),
        rate_limit=limit,
        remaining=remaining,
    )
    request.state.tenant_id = principal.tenant_id
    request.state.principal = principal
    request.state.rate_limit = limit
    request.state.rate_remaining = remaining
    return principal


def require_scope(principal: Principal, scope: str) -> None:
    if scope not in principal.scopes:
        raise HTTPException(status_code=403, detail=f"Missing scope {scope}")


def require_tenant(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
) -> str:
    principal = authenticate(request, extract_api_key(x_api_key, authorization))
    return principal.tenant_id


def require_principal(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
) -> Principal:
    return authenticate(request, extract_api_key(x_api_key, authorization))


def optional_principal(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
) -> Principal | None:
    raw_key = extract_api_key(x_api_key, authorization)
    if not raw_key:
        return None
    return authenticate(request, raw_key)


__all__ = [
    "Principal",
    "authenticate",
    "bootstrap",
    "extract_api_key",
    "hash_key",
    "log_usage",
    "optional_principal",
    "require_principal",
    "require_scope",
    "require_tenant",
    "reset_rate_limits",
    "usage_count",
]
