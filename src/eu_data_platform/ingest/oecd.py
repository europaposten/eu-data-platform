"""Parse OECD SDMX-JSON data messages from the Data Explorer API."""

from __future__ import annotations

from typing import Any


def _payload_data(payload: dict[str, Any]) -> dict[str, Any]:
    if "dataSets" in payload:
        return payload
    data = payload.get("data")
    if isinstance(data, dict):
        return data
    raise ValueError("OECD SDMX payload is missing dataSets")


def unfold_oecd_sdmx(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = _payload_data(payload)
    structure = data.get("structure") or {}
    if not structure and data.get("structures"):
        structure = data["structures"][0]
    series_dims = structure.get("dimensions", {}).get("series") or []
    obs_dims = structure.get("dimensions", {}).get("observation") or []
    rows: list[dict[str, Any]] = []
    for dataset in data.get("dataSets", []):
        series_map = dataset.get("series") or {}
        if series_map:
            for series_key, series in series_map.items():
                indexes = [int(part) for part in series_key.split(":")]
                series_values = {
                    dim["id"]: dim["values"][indexes[i]]["id"]
                    for i, dim in enumerate(series_dims)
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
            continue
        observations = dataset.get("observations") or {}
        all_dims = (
            (structure.get("dimensions", {}).get("dataset") or [])
            + series_dims
            + obs_dims
        )
        for obs_key, obs_value in observations.items():
            raw = obs_value[0] if isinstance(obs_value, list) else obs_value
            if raw is None:
                continue
            indexes = [int(part) for part in obs_key.split(":")]
            row = {
                dim["id"]: dim["values"][indexes[i]]["id"] for i, dim in enumerate(all_dims)
            }
            row["period"] = row.get("TIME_PERIOD") or row.get("period")
            row["obs_value"] = float(raw)
            rows.append(row)
    return rows
