"""Unfold JSON-stat 1.x and 2.0 cubes into row dictionaries."""

from __future__ import annotations

from typing import Any


def _dataset(payload: dict[str, Any]) -> dict[str, Any]:
    if "dataset" in payload and isinstance(payload["dataset"], dict):
        return payload["dataset"]
    return payload


def unfold_jsonstat(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = _dataset(payload)
    dimension = data.get("dimension", {})
    dim_ids: list[str] = list(dimension["id"] if "id" in dimension else data["id"])
    if "id" in data and data["id"]:
        dim_ids = list(data["id"])
    sizes: list[int] = list(data["size"] if "size" in data else data["dimension"]["size"])
    dimensions = data["dimension"]
    categories: list[list[str]] = []
    labels: list[dict[str, str]] = []
    for dim_id in dim_ids:
        category = dimensions[dim_id]["category"]
        index = category["index"]
        if isinstance(index, dict):
            ordered = [code for code, _ in sorted(index.items(), key=lambda item: item[1])]
        else:
            ordered = list(index)
        categories.append(ordered)
        labels.append(category.get("label") or {})

    values = data.get("value") or {}
    statuses = data.get("status") or {}
    rows: list[dict[str, Any]] = []

    def code_at(flat_index: int) -> list[str]:
        coords = [""] * len(sizes)
        remainder = flat_index
        for position in range(len(sizes) - 1, -1, -1):
            size = sizes[position]
            coords[position] = categories[position][remainder % size]
            remainder //= size
        return coords

    if isinstance(values, list):
        iterator = enumerate(values)
    else:
        iterator = ((int(key), value) for key, value in values.items())

    for flat_index, value in iterator:
        if value is None:
            continue
        coords = code_at(flat_index)
        row: dict[str, Any] = {"obs_value": float(value)}
        for dim_id, code, label_map in zip(dim_ids, coords, labels, strict=True):
            row[dim_id] = code
            row[f"{dim_id}_label"] = label_map.get(code, code)
        status = None
        if isinstance(statuses, list) and flat_index < len(statuses):
            status = statuses[flat_index]
        elif isinstance(statuses, dict):
            status = statuses.get(str(flat_index))
        row["obs_status"] = status
        rows.append(row)
    return rows
