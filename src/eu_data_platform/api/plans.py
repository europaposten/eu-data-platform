"""Commercial plan tiers, scopes and sliding-window rate limits."""

from __future__ import annotations

from typing import Any

TIERS = ("editorial", "pro", "enterprise")

TIER_ALIASES = {
    "media": "editorial",
    "editorial": "editorial",
    "pro": "pro",
    "enterprise": "enterprise",
}

TIER_SCOPES: dict[str, tuple[str, ...]] = {
    "editorial": (
        "catalog:read",
        "signals:read",
        "marts:read",
        "charts:read",
        "datasets:read",
    ),
    "pro": (
        "catalog:read",
        "signals:read",
        "marts:read",
        "marts:export",
        "charts:read",
        "datasets:read",
    ),
    "enterprise": (
        "catalog:read",
        "signals:read",
        "marts:read",
        "marts:export",
        "charts:read",
        "datasets:read",
        "sharing:read",
    ),
}

TIER_RATE_LIMITS: dict[str, int] = {
    "editorial": 30,
    "pro": 120,
    "enterprise": 600,
}

TIER_FORMATS: dict[str, tuple[str, ...]] = {
    "editorial": ("json", "csv"),
    "pro": ("json", "csv", "parquet"),
    "enterprise": ("json", "csv", "parquet"),
}


def normalize_tier(tier: str) -> str:
    key = (tier or "").strip().lower()
    if key not in TIER_ALIASES:
        raise ValueError(f"Unknown plan tier: {tier}")
    return TIER_ALIASES[key]


def scopes_for(tier: str) -> list[str]:
    return list(TIER_SCOPES[normalize_tier(tier)])


def rate_limit_for(tier: str, override: int | None = None) -> int:
    if override is not None:
        return override
    return TIER_RATE_LIMITS[normalize_tier(tier)]


def formats_for(tier: str) -> tuple[str, ...]:
    return TIER_FORMATS[normalize_tier(tier)]


def plan_catalog() -> dict[str, Any]:
    return {
        tier: {
            "scopes": list(TIER_SCOPES[tier]),
            "rate_limit_per_minute": TIER_RATE_LIMITS[tier],
            "formats": list(TIER_FORMATS[tier]),
        }
        for tier in TIERS
    }
