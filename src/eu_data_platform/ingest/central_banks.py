"""Central-bank policy rates for the ECB and the six non-euro EU countries.

The verified rate-change segments live in ``contracts/central_bank_rates.json``
(each with its primary source URL). Ingest expands them into a daily series
from 2026-01-01 through today, so articles can draw the full 2026 path from
the API instead of hand-typed numbers. When a central bank changes its rate,
add a segment to the JSON file.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

SERIES_START = date(2026, 1, 1)
# The 2026 backfill must always be complete, even if a run happens earlier.
MIN_SERIES_END = date(2026, 12, 30)


def load_segments(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    for series in payload["series"]:
        segments = series["segments"]
        starts = [segment["valid_from"] for segment in segments]
        if starts != sorted(starts) or len(set(starts)) != len(starts):
            raise ValueError(f"Segments for {series['country_code']} must be sorted and unique")
        for segment in segments:
            date.fromisoformat(segment["valid_from"])
            float(segment["value_pct"])
    return payload


def expand_daily(payload: dict[str, Any], *, end: date | None = None) -> list[dict[str, Any]]:
    """Expand rate-change segments into one observation per day and series."""
    series_end = max(end or datetime.now(UTC).date(), MIN_SERIES_END)
    rows: list[dict[str, Any]] = []
    for series in payload["series"]:
        segments = [
            (date.fromisoformat(segment["valid_from"]), float(segment["value_pct"]))
            for segment in series["segments"]
        ]
        current = SERIES_START
        index = 0
        while current <= series_end:
            while index + 1 < len(segments) and segments[index + 1][0] <= current:
                index += 1
            valid_from, value_pct = segments[index]
            rows.append(
                {
                    "country_code": series["country_code"],
                    "central_bank": series["central_bank"],
                    "rate_type": series["rate_type"],
                    "value_pct": value_pct,
                    "valid_from": valid_from.isoformat(),
                    "period": current.isoformat(),
                    "source_url": series["source_url"],
                }
            )
            current += timedelta(days=1)
    return rows


def fetch_central_bank_rates(repo_root: Path) -> dict[str, Any]:
    payload = load_segments(repo_root / "contracts" / "central_bank_rates.json")
    return {
        "dataset": payload["dataset"],
        "verified_at": payload["verified_at"],
        "notes": payload.get("notes", []),
        "observations": expand_daily(payload),
    }
