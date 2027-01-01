"""Open FastAPI layer over license-attributed Gold marts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response

from eu_data_platform.api.auth import (
    Principal,
    bootstrap,
    log_usage,
    optional_principal,
    require_principal,
    require_scope,
    require_tenant,
)
from eu_data_platform.api.query import (
    _mart_source_health,
    catalog_payload,
    filter_mart,
    json_records,
    latest_signals,
    license_headers,
    load_mart,
    serialize_mart,
    source_status_report,
)
from eu_data_platform.config import load_settings
from eu_data_platform.export.datapackage import build_datapackage, local_datapackage_path
from eu_data_platform.export.ontology import build_ontology, local_ontology_path
from eu_data_platform.export.static import CHARTS, build_chart
from eu_data_platform.warehouse import GOLD_TABLES, warehouse_ready

app = FastAPI(
    title="EU Data Platform Open API",
    version="0.3.0",
    description=(
        "Open API for European public-data Gold marts. Catalog, marts and "
        "signals are available without an API key. OECD rows require "
        "license flow-down. ENTSO-E day-ahead prices are never served."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


@app.on_event("startup")
def _startup() -> None:
    bootstrap()


def _meta(rows: list[dict[str, Any]]) -> dict[str, Any]:
    attributions = sorted(
        {row.get("_source_attribution") for row in rows if row.get("_source_attribution")}
    )
    licenses = sorted({row.get("_license_id") for row in rows if row.get("_license_id")})
    flow_down = any(bool(row.get("_flow_down_required")) for row in rows)
    return {
        "attribution": " | ".join(attributions),
        "license": licenses,
        "flow_down_required": flow_down,
        "source_url": "https://ec.europa.eu/eurostat",
        "updated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
    }


def _apply_common_headers(response: Response, request: Request) -> None:
    principal: Principal | None = getattr(request.state, "principal", None)
    if principal is not None:
        response.headers["X-RateLimit-Limit"] = str(principal.rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(principal.remaining)
        response.headers["X-Plan-Tier"] = principal.tier
    license_map = getattr(request.state, "license_headers", None)
    if license_map:
        for key, value in license_map.items():
            response.headers[key] = value


@app.middleware("http")
async def open_data_middleware(request: Request, call_next):
    response = await call_next(request)
    _apply_common_headers(response, request)
    tenant_id = getattr(request.state, "tenant_id", None)
    path = request.url.path
    if tenant_id and path not in {"/health", "/v1/health", "/docs", "/openapi.json", "/redoc"}:
        log_usage(tenant_id, path, response.status_code)
    return response


def _health_payload() -> dict[str, Any]:
    settings = load_settings()
    report = source_status_report(settings)
    source_overall = report.get("overall", "unknown")
    return {
        "status": "degraded" if source_overall in {"degraded", "failed"} else "ok",
        "warehouse_ready": warehouse_ready(settings),
        "mode": settings.mode,
        "storage": settings.storage,
        "lake_uri": settings.lake_uri,
        "source_status": {
            "overall": source_overall,
            "degraded_sources": report.get("degraded_sources", []),
            "stale_warnings": report.get("stale_warnings", []),
            "stale_failures": report.get("stale_failures", []),
        },
    }


@app.get("/health", tags=["public"])
def health() -> dict[str, Any]:
    return _health_payload()


@app.get("/v1/health", tags=["public"])
def health_v1() -> dict[str, Any]:
    return _health_payload()


def _read_json_artifact(path, builder):
    if path.exists():
        import json

        return json.loads(path.read_text(encoding="utf-8"))
    return builder()


@app.get("/v1/ontology", tags=["open"])
def ontology(request: Request) -> dict[str, Any]:
    settings = load_settings()
    try:
        payload = _read_json_artifact(
            local_ontology_path(settings), lambda: build_ontology(settings)
        )
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    request.state.license_headers = {
        "X-Data-License": "Apache-2.0",
        "X-Flow-Down-Required": "false",
    }
    return payload


@app.get("/v1/datapackage.json", tags=["open"])
def datapackage(request: Request) -> dict[str, Any]:
    settings = load_settings()
    try:
        payload = _read_json_artifact(
            local_datapackage_path(settings), lambda: build_datapackage(settings)
        )
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    request.state.license_headers = {
        "X-Data-License": "open-data",
        "X-Flow-Down-Required": "true",
    }
    return payload


@app.get("/v1/catalog", tags=["open"])
def catalog(
    request: Request, principal: Principal | None = Depends(optional_principal)
) -> dict[str, Any]:
    payload = catalog_payload()
    if principal is not None:
        payload["tenant_id"] = principal.tenant_id
    request.state.license_headers = {
        "X-Data-License": "open-data",
        "X-Flow-Down-Required": "true",
    }
    return payload


@app.get("/v1/marts/{mart_name}", tags=["open"])
def mart(
    mart_name: str,
    request: Request,
    principal: Principal | None = Depends(optional_principal),
    geo: str | None = Query(default=None),
    country: str | None = Query(default=None),
    dataset_code: str | None = Query(default=None),
    indicator: str | None = Query(default=None),
    source_id: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    limit: int = Query(default=1000, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    format: Literal["json", "csv", "parquet"] = Query(default="json"),
    preview: bool = Query(default=False),
):
    if mart_name not in GOLD_TABLES:
        raise HTTPException(status_code=404, detail="Unknown mart")
    effective_limit = min(limit, 20) if preview else limit
    try:
        frame = load_mart(mart_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    filtered = filter_mart(
        frame,
        mart_name,
        geo=geo or country,
        dataset_code=dataset_code,
        indicator=indicator,
        source_id=source_id,
        date_from=date_from,
        date_to=date_to,
        limit=effective_limit,
        offset=offset,
    )
    headers = license_headers(filtered if not filtered.empty else frame)
    request.state.license_headers = headers
    if format == "json":
        rows = json_records(filtered)
        payload = {
            "mart": mart_name,
            "preview": preview,
            "row_count": len(rows),
            "limit": effective_limit,
            "offset": offset,
            "rows": rows,
            "meta": {
                **_meta(rows if rows else json_records(frame.head(20))),
                "open_access": True,
                "source_health": _mart_source_health(mart_name, source_status_report()),
            },
        }
        if principal is not None:
            payload["tenant_id"] = principal.tenant_id
        return payload
    payload_bytes, media_type = serialize_mart(filtered, format)
    filename = f"{mart_name}.{format}"
    extra_headers = {
        **headers,
        "Content-Disposition": f'attachment; filename="{filename}"',
    }
    if principal is not None:
        extra_headers["X-RateLimit-Limit"] = str(principal.rate_limit)
        extra_headers["X-RateLimit-Remaining"] = str(principal.remaining)
    return Response(
        content=payload_bytes,
        media_type=media_type,
        headers=extra_headers,
    )


@app.get("/v1/signals/latest", tags=["open"])
def signals_latest(
    request: Request, principal: Principal | None = Depends(optional_principal)
) -> dict[str, Any]:
    try:
        payload = latest_signals()
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if principal is not None:
        payload["tenant_id"] = principal.tenant_id
    request.state.license_headers = {
        "X-Data-License": ",".join(payload["meta"]["license"]) or "EU-2011-833-EUROSTAT",
        "X-Flow-Down-Required": "false",
    }
    return payload


@app.get("/v1/datasets", tags=["legacy"])
def datasets(
    request: Request, tenant_id: str = Depends(require_tenant)
) -> dict[str, Any]:
    items = []
    frames = []
    for name in GOLD_TABLES:
        frame = load_mart(name)
        frames.append(frame)
        rows = json_records(frame)
        items.append(
            {
                "dataset": name,
                "row_count": len(rows),
                "open_access": True,
                "meta": _meta(rows),
            }
        )
    if frames:
        request.state.license_headers = license_headers(frames[0])
    return {"tenant_id": tenant_id, "datasets": items}


@app.get("/v1/charts/{chart_id}", tags=["legacy"])
def chart(
    chart_id: str,
    request: Request,
    principal: Principal = Depends(require_principal),
) -> dict[str, Any]:
    require_scope(principal, "charts:read")
    if chart_id not in CHARTS:
        raise HTTPException(status_code=404, detail="Unknown chart")
    payload = build_chart(chart_id)
    if not payload.get("source_line"):
        raise HTTPException(status_code=500, detail="Chart missing source line")
    payload["tenant_id"] = principal.tenant_id
    request.state.license_headers = {
        "X-Data-License": ",".join(payload.get("meta", {}).get("license") or ["open-data"]),
        "X-Flow-Down-Required": "false",
    }
    return payload


@app.get("/v1/signals", tags=["legacy"])
def signals(
    request: Request, principal: Principal = Depends(require_principal)
) -> dict[str, Any]:
    require_scope(principal, "signals:read")
    frame = load_mart("news_signals")
    rows = json_records(frame)
    request.state.license_headers = license_headers(frame)
    return {"tenant_id": principal.tenant_id, "signals": rows, "meta": _meta(rows)}


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    headers = dict(exc.headers or {})
    principal: Principal | None = getattr(request.state, "principal", None)
    if principal is not None:
        headers.setdefault("X-RateLimit-Limit", str(principal.rate_limit))
        headers.setdefault("X-RateLimit-Remaining", str(principal.remaining))
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=headers,
    )
