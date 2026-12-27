"""Parse ECB SDMX-JSON data messages."""

from __future__ import annotations

from typing import Any


def unfold_sdmx_json(payload: dict[str, Any]) -> list[dict[str, Any]]:
    structure = payload["structure"]
    series_dims = structure["dimensions"]["series"]
    obs_dims = structure["dimensions"]["observation"]
    rows: list[dict[str, Any]] = []
    for dataset in payload.get("dataSets", []):
        for series_key, series in (dataset.get("series") or {}).items():
            indexes = [int(part) for part in series_key.split(":")]
            series_values = {
                dim["id"]: dim["values"][indexes[i]]["id"] for i, dim in enumerate(series_dims)
            }
            for obs_key, obs_value in (series.get("observations") or {}).items():
                raw = obs_value[0] if isinstance(obs_value, list) else obs_value
                if raw is None:
                    continue
                obs_index = int(obs_key)
                period = obs_dims[0]["values"][obs_index]["id"]
                row = dict(series_values)
                row["period"] = period
                row["obs_value"] = float(raw)
                rows.append(row)
    return rows
