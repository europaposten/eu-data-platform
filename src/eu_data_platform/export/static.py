"""Static JSON, Parquet and embeddable chart exports with a mandatory source line."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import GOLD_TABLES, gold_frame

CHARTS = {
    "dk_hicp_vs_eu": {
        "title": "Inflation: Danmark og EU",
        "indicator": "hicp_annual_rate",
        "geos": ["DK", "EU27_2020"],
        "unit": "pct. år/år",
    },
    "dk_unemployment_vs_eu": {
        "title": "Ledighed: Danmark og EU",
        "indicator": "unemployment_rate",
        "geos": ["DK", "EU27_2020"],
        "unit": "pct. af arbejdsstyrken",
    },
}


def _records(frame) -> list[dict[str, Any]]:
    rows = json.loads(frame.to_json(orient="records", date_format="iso"))
    return rows


def _source_line(rows: list[dict[str, Any]]) -> str:
    lines = sorted(
        {
            row.get("_source_attribution") or row.get("source_attribution") or ""
            for row in rows
        }
    )
    lines = [line for line in lines if line]
    if not lines:
        raise RuntimeError("Export refused: missing source attribution")
    return " | ".join(lines)


def _updated_at() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _fmt_number(value: Any) -> str:
    if value is None:
        return "ukendt"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{number:.4f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def build_chart(chart_id: str, settings: Settings | None = None) -> dict[str, Any]:
    if chart_id not in CHARTS:
        raise KeyError(chart_id)
    spec = CHARTS[chart_id]
    frame = gold_frame("eu_macro_panel", settings)
    subset = frame[
        (frame["indicator"] == spec["indicator"]) & (frame["geo_code"].isin(spec["geos"]))
    ].sort_values(["geo_code", "period"])
    rows = _records(subset)
    source_line = _source_line(rows)
    series: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        series.setdefault(row["geo_code"], []).append(
            {"period": row["period"], "value": row["obs_value"]}
        )
    updated_at = _updated_at()
    licenses = sorted({row.get("_license_id") for row in rows if row.get("_license_id")})
    return {
        "chart_id": chart_id,
        "title": spec["title"],
        "unit": spec["unit"],
        "tenant_id": "europaposten",
        "source_line": source_line,
        "updated_at": updated_at,
        "series": series,
        "meta": {
            "attribution": source_line,
            "license": licenses,
            "source_line": source_line,
            "updated_at": updated_at,
            "tenant_id": "europaposten",
            "customer": "europaposten.dk",
        },
    }


def build_news_signals_markdown(settings: Settings | None = None) -> str:
    frame = gold_frame("news_signals", settings)
    rows = _records(frame)
    generated = _updated_at()
    lines = [
        "# Nyhedstips til Europaposten",
        "",
        f"Opdateret: {generated}",
        "Format: daglig redaktionel tråd. Hvert tip har kilde, tal og afvigelse.",
        "",
    ]
    if not rows:
        lines.append("Ingen nye signaler i dag.")
        return "\n".join(lines) + "\n"
    rows = sorted(rows, key=lambda row: (row.get("severity") != "high", row.get("signal_id") or ""))
    for index, row in enumerate(rows, start=1):
        metric = row.get("metric_value")
        comparison = row.get("comparison_value")
        signal_type = row.get("signal_type")
        metric_text = _fmt_number(metric)
        if signal_type == "rank_extreme":
            if comparison:
                comparison_text = f"rangeret blandt {int(comparison)} EU-lande"
            else:
                comparison_text = "EU-rang"
            deviation_text = "Danmark ligger yderst i EU-rangeringen"
        else:
            comparison_text = _fmt_number(comparison)
            deviation = None
            if metric is not None and comparison is not None:
                try:
                    deviation = float(metric) - float(comparison)
                except (TypeError, ValueError):
                    deviation = None
            deviation_text = _fmt_number(deviation) if deviation is not None else "ikke beregnet"
        lines.extend(
            [
                f"## {index}. {row.get('headline_da')}",
                f"- Indikator: {row.get('indicator')} ({row.get('geo_code')}, {row.get('period')})",
                f"- Tal: {metric_text}",
                f"- Sammenligning: {comparison_text}",
                f"- Afvigelse: {deviation_text}",
                f"- Type: {signal_type} / {row.get('severity')}",
                f"- Kilde: {row.get('_source_attribution')}",
                "",
            ]
        )
    source_line = _source_line(rows)
    lines.extend(["---", f"Kildelinje: {source_line}", ""])
    return "\n".join(lines)


def export_static(settings: Settings | None = None) -> dict[str, str]:
    settings = settings or load_settings()
    out = Path(settings.export_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: dict[str, str] = {}
    for name in GOLD_TABLES:
        frame = gold_frame(name, settings)
        rows = _records(frame)
        source_line = _source_line(rows) if rows else ""
        if rows and not source_line:
            raise RuntimeError(f"{name} export missing source line")
        payload = {
            "dataset": name,
            "source_line": source_line,
            "updated_at": _updated_at(),
            "row_count": len(rows),
            "rows": rows,
            "meta": {
                "attribution": source_line,
                "updated_at": _updated_at(),
                "open_access": True,
            },
        }
        json_path = out / f"{name}.json"
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        parquet_path = out / f"{name}.parquet"
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), parquet_path)
        written[name] = str(json_path)

    charts_dir = out / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    europaposten_dir = out / "europaposten"
    europaposten_charts = europaposten_dir / "charts"
    europaposten_charts.mkdir(parents=True, exist_ok=True)
    for chart_id in CHARTS:
        chart = build_chart(chart_id, settings)
        if not chart["source_line"] or not chart["updated_at"]:
            raise RuntimeError(f"Chart {chart_id} missing source line or updated_at")
        path = charts_dir / f"{chart_id}.json"
        path.write_text(json.dumps(chart, ensure_ascii=False, indent=2), encoding="utf-8")
        customer_path = europaposten_charts / f"{chart_id}.json"
        customer_path.write_text(json.dumps(chart, ensure_ascii=False, indent=2), encoding="utf-8")
        written[chart_id] = str(customer_path)

    markdown = build_news_signals_markdown(settings)
    md_path = europaposten_dir / "news_signals.md"
    md_path.write_text(markdown, encoding="utf-8")
    written["news_signals_md"] = str(md_path)
    if settings.storage == "s3":
        storage = get_storage(settings)
        for name in GOLD_TABLES:
            json_path = out / f"{name}.json"
            parquet_path = out / f"{name}.parquet"
            csv_path = out / f"{name}.csv"
            gold_frame(name, settings).to_csv(csv_path, index=False)
            for local_path, remote_key in (
                (json_path, f"exports/{name}.json"),
                (parquet_path, f"exports/{name}.parquet"),
                (csv_path, f"exports/{name}.csv"),
                (json_path, f"gold/{name}.json"),
                (parquet_path, f"gold/{name}.parquet"),
            ):
                remote = storage.write_bytes(remote_key, local_path.read_bytes())
                written[f"r2:{remote_key}"] = remote
        for path in sorted(europaposten_dir.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(europaposten_dir).as_posix()
            remote = storage.write_bytes(
                f"exports/europaposten/{relative}",
                path.read_bytes(),
            )
            written[f"r2:{relative}"] = remote
    return written
