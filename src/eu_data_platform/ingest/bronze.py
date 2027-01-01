"""Bronze ingestion: raw payloads plus ingestion metadata."""

from __future__ import annotations

import hashlib
import json
import os
import warnings
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
import pyarrow as pa

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.http import HttpError, request_json, request_text
from eu_data_platform.ingest.central_banks import fetch_central_bank_rates
from eu_data_platform.ingest.eea import (
    fetch_air_quality_monthly,
    fetch_ghg_inventory,
    fetch_res_share,
)
from eu_data_platform.ingest.entsoe import (
    is_entsoe_no_matching_data,
    parse_entsoe_acknowledgement,
    parse_entsoe_xml,
)
from eu_data_platform.ingest.sanctions import fetch_eu_sanctions
from eu_data_platform.ingest.ted import fetch_ted_notices
from eu_data_platform.ingest.transparency import fetch_transparency_register
from eu_data_platform.licenses.rules import load_registry
from eu_data_platform.storage.backend import LakeStorage, get_storage

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
ECB_BASE = "https://data-api.ecb.europa.eu/service/data"
DST_DATA = "https://api.statbank.dk/v1/data"
EP_BASE = "https://data.europarl.europa.eu/api/v2"
EP_FORMAT = "application/ld+json"
EP_HEADERS = {"Accept": "application/ld+json"}
OECD_BASE = "https://sdmx.oecd.org/public/rest/data"
ENTSOE_BASE = "https://web-api.tp.entsoe.eu/api"
# api.statbank.dk has had slow connection setup from hosted runners; allow more
# time per attempt and more attempts before the source is treated as down.
DST_TIMEOUT_SECONDS = 90.0
DST_RETRIES = 7


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _sha256(payload: Any) -> str:
    raw = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _fixture(settings: Settings, *parts: str) -> Any:
    path = settings.fixture_dir.joinpath(*parts)
    return json.loads(path.read_text(encoding="utf-8"))


def _record(
    *,
    source_id: str,
    dataset_code: str,
    source_url: str,
    payload: Any,
    http_status: int,
    etag: str | None,
    ingested_at: datetime,
) -> dict[str, Any]:
    return {
        "ingested_at": ingested_at.isoformat(),
        "source_id": source_id,
        "dataset_code": dataset_code,
        "source_url": source_url,
        "etag": etag,
        "payload_sha256": _sha256(payload),
        "http_status": http_status,
        "payload_json": json.dumps(payload, ensure_ascii=False),
    }


def _persist(storage: LakeStorage, record: dict[str, Any]) -> None:
    ingested_date = record["ingested_at"][:10]
    relative = (
        f"bronze/{record['source_id']}/{record['dataset_code']}/"
        f"ingest_date={ingested_date}/{record['payload_sha256']}.json"
    )
    storage.write_json(
        relative,
        {
            "ingested_at": record["ingested_at"],
            "source_id": record["source_id"],
            "dataset_code": record["dataset_code"],
            "source_url": record["source_url"],
            "etag": record["etag"],
            "payload_sha256": record["payload_sha256"],
            "http_status": record["http_status"],
            "payload": json.loads(record["payload_json"]),
        },
    )


def fetch_eurostat(settings: Settings, dataset: dict[str, Any]) -> tuple[Any, str, int, str | None]:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "eurostat", f"{code}.json")
        return payload, f"fixture://eurostat/{code}", 200, None
    live_code = dataset.get("live_dataset_code") or code
    params = {"format": "JSON", "lang": "EN"}
    params.update(dataset.get("query") or {})
    url = f"{EUROSTAT_BASE}/{live_code}?{urlencode(params)}"
    payload, headers, status = request_json("GET", url)
    return payload, url, status, headers.get("etag")


def fetch_ecb(settings: Settings, dataset: dict[str, Any]) -> tuple[Any, str, int, str | None]:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "ecb", f"{code}.json")
        return payload, f"fixture://ecb/{code}", 200, None
    url = (
        f"{ECB_BASE}/{dataset['flow']}/{dataset['key']}"
        "?format=jsondata&lastNObservations=40"
    )
    payload, headers, status = request_json("GET", url, headers={"Accept": "application/json"})
    return payload, url, status, headers.get("etag")


def fetch_dst(settings: Settings, dataset: dict[str, Any]) -> tuple[Any, str, int, str | None]:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "dst", f"{code}.json")
        return payload, f"fixture://dst/{code}", 200, None
    body = {
        "table": dataset["query"]["table"],
        "format": "JSONSTAT",
        "lang": "en",
        "variables": dataset["query"].get("variables") or [],
    }
    payload, headers, status = request_json(
        "POST",
        DST_DATA,
        json_body=body,
        headers={"Content-Type": "application/json"},
        timeout=DST_TIMEOUT_SECONDS,
        retries=DST_RETRIES,
    )
    return payload, DST_DATA, status, headers.get("etag")


def fetch_ep(settings: Settings) -> list[tuple[str, Any, str, int, str | None]]:
    if not settings.is_live:
        return [
            ("meps", _fixture(settings, "ep", "meps.json"), "fixture://ep/meps", 200, None),
            (
                "plenary_decisions",
                _fixture(settings, "ep", "plenary_decisions.json"),
                "fixture://ep/plenary_decisions",
                200,
                None,
            ),
        ]
    meps_url = f"{EP_BASE}/meps/show-current?{urlencode({'format': EP_FORMAT})}"
    meps, meps_headers, meps_status = request_json(
        "GET",
        meps_url,
        headers=EP_HEADERS,
        accept=EP_FORMAT,
        timeout=90.0,
    )
    year = datetime.now(UTC).year
    sitting_ids: set[str] = set()
    meetings_url = f"{EP_BASE}/meetings"
    for meeting_year in (year - 1, year):
        meetings_url = (
            f"{EP_BASE}/meetings?{urlencode({'year': meeting_year, 'format': EP_FORMAT})}"
        )
        meetings, _, _ = request_json(
            "GET",
            meetings_url,
            headers=EP_HEADERS,
            accept=EP_FORMAT,
            timeout=90.0,
        )
        sitting_ids.update(
            str(item.get("activity_id"))
            for item in (meetings or {}).get("data", [])
            if str(item.get("activity_id", "")).startswith("MTG-PL-")
        )
    latest = sorted(sitting_ids)[-3:]
    decisions: list[dict[str, Any]] = []
    decision_url = meetings_url
    for sitting_id in latest:
        url = (
            f"{EP_BASE}/meetings/{sitting_id}/decisions?"
            f"{urlencode({'format': EP_FORMAT})}"
        )
        payload, _, status = request_json(
            "GET",
            url,
            headers=EP_HEADERS,
            accept=EP_FORMAT,
            timeout=90.0,
        )
        if status == 204 or not payload:
            continue
        for item in payload.get("data", []):
            item["_sitting_id"] = sitting_id
            decisions.append(item)
        decision_url = url
    if not meps or not (meps.get("data") if isinstance(meps, dict) else None):
        raise HttpError("European Parliament MEP directory returned no data")
    return [
        ("meps", meps, meps_url, meps_status, meps_headers.get("etag")),
        (
            "plenary_decisions",
            {"data": decisions},
            decision_url,
            200,
            None,
        ),
    ]


def fetch_eea(settings: Settings, dataset: dict[str, Any]) -> tuple[Any, str, int, str | None]:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "eea", f"{code}.json")
        return payload, f"fixture://eea/{code}", 200, None
    if code == "ghg_inventory_total":
        payload, url, status = fetch_ghg_inventory()
        return payload, url, status, None
    if code == "air_quality_pm10":
        payload, url, status = fetch_air_quality_monthly()
        return payload, url, status, None
    if code == "res_share_total":
        payload, url, status = fetch_res_share()
        return payload, url, status, None
    raise HttpError(f"Unknown EEA dataset {code}")


def fetch_ted(settings: Settings) -> tuple[Any, str, int, str | None]:
    if not settings.is_live:
        payload = _fixture(settings, "ted", "notices.json")
        return payload, "fixture://ted/notices", 200, None
    payload, url, status = fetch_ted_notices()
    return payload, url, status, None


def fetch_transparency(settings: Settings) -> tuple[Any, str, int, str | None]:
    if not settings.is_live:
        payload = _fixture(settings, "transparency", "organisations.json")
        return payload, "fixture://transparency/organisations", 200, None
    payload, url, status = fetch_transparency_register()
    return payload, url, status, None


def fetch_sanctions(settings: Settings) -> tuple[Any, str, int, str | None]:
    if not settings.is_live:
        payload = _fixture(settings, "sanctions", "entities.json")
        return payload, "fixture://sanctions/entities", 200, None
    payload, url, status = fetch_eu_sanctions()
    return payload, url, status, None


def fetch_oecd(settings: Settings, dataset: dict[str, Any]) -> tuple[Any, str, int, str | None]:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "oecd", f"{code}.json")
        return payload, f"fixture://oecd/{code}", 200, None
    url = (
        f"{OECD_BASE}/{dataset['agency']},{dataset['dataflow']}/{dataset['key']}"
        f"?startPeriod={dataset.get('start_period', '2024')}&format=jsondata"
    )
    payload, headers, status = request_json("GET", url)
    return payload, url, status, headers.get("etag")


def _entsoe_period() -> tuple[str, str]:
    end = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=2)
    return start.strftime("%Y%m%d%H%M"), end.strftime("%Y%m%d%H%M")


def _warn_skip_entsoe_series(label: str, detail: str) -> None:
    message = f"ENTSO-E series skipped ({label}): {detail[:300]}"
    warnings.warn(message, stacklevel=2)
    print(f"WARNING: {message}")


def _entsoe_query_series(url: str, label: str) -> tuple[list[dict[str, Any]] | None, int]:
    """Fetch one ENTSO-E series. Return None when that series should be skipped."""
    try:
        xml_text, _, status = request_text(
            "GET",
            url,
            accept="application/xml, text/xml, */*",
            retries=3,
        )
        acknowledgement = parse_entsoe_acknowledgement(xml_text)
        if acknowledgement is not None:
            detail = acknowledgement.get("text") or xml_text
            if is_entsoe_no_matching_data(acknowledgement):
                _warn_skip_entsoe_series(label, detail)
                return None, status
            raise ValueError(f"ENTSO-E acknowledgement: {detail[:300]}")
        parsed = parse_entsoe_xml(xml_text)
        return parsed.get("series") or [], status
    except HttpError as exc:
        detail = str(exc)
        if is_entsoe_no_matching_data(detail=detail):
            _warn_skip_entsoe_series(label, detail)
            return None, 400
        _warn_skip_entsoe_series(label, detail)
        status = 599 if " -> 599:" in detail else 0
        return None, status
    except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
        _warn_skip_entsoe_series(label, f"{type(exc).__name__}: {exc}")
        return None, 0


def require_some_entsoe_series_success(
    settings: Settings, queries_attempted: int, queries_succeeded: int
) -> None:
    """Abort live ENTSO-E ingest only when every configured series failed."""
    if settings.is_live and queries_attempted and queries_succeeded == 0:
        raise ValueError("All configured ENTSO-E series failed: no rows collected.")


def fetch_entsoe(
    settings: Settings, dataset: dict[str, Any]
) -> tuple[Any, str, int, str | None] | None:
    code = dataset["dataset_code"]
    if not settings.is_live:
        payload = _fixture(settings, "entsoe", f"{code}.json")
        return payload, f"fixture://entsoe/{code}", 200, None
    token = os.environ.get("ENTSOE_API_TOKEN", "").strip()
    if not token:
        return None
    if dataset.get("live_fetch") is False:
        return None
    start, end = _entsoe_period()
    series: list[dict[str, Any]] = []
    last_url = ENTSOE_BASE
    last_status = 200
    queries_attempted = 0
    queries_succeeded = 0

    def collect(url: str, label: str, public_url: str) -> None:
        nonlocal last_url, last_status, queries_attempted, queries_succeeded
        queries_attempted += 1
        fetched, status = _entsoe_query_series(url, label)
        last_url = public_url
        last_status = status
        if fetched is None:
            return
        queries_succeeded += 1
        series.extend(fetched)

    if dataset["document_type"] == "A11":
        for query in dataset.get("queries") or []:
            params = {
                "securityToken": token,
                "documentType": "A11",
                "in_Domain": query["in_domain"],
                "out_Domain": query["out_domain"],
                "periodStart": start,
                "periodEnd": end,
            }
            url = f"{ENTSOE_BASE}?{urlencode(params)}"
            label = f"A11 {query['out_domain']}->{query['in_domain']}"
            collect(url, label, f"{ENTSOE_BASE}?documentType=A11")
    elif dataset["document_type"] == "A65":
        process_type = dataset.get("process_type") or "A01"
        for zone in dataset.get("bidding_zones") or []:
            params = {
                "securityToken": token,
                "documentType": "A65",
                "processType": process_type,
                "outBiddingZone_Domain": zone,
                "periodStart": start,
                "periodEnd": end,
            }
            url = f"{ENTSOE_BASE}?{urlencode(params)}"
            collect(url, f"A65/{process_type} {zone}", f"{ENTSOE_BASE}?documentType=A65")
    elif dataset["document_type"] == "A85":
        for area in dataset.get("control_areas") or []:
            params = {
                "securityToken": token,
                "documentType": "A85",
                "controlArea_Domain": area,
                "periodStart": start,
                "periodEnd": end,
            }
            url = f"{ENTSOE_BASE}?{urlencode(params)}"
            collect(url, f"A85 {area}", f"{ENTSOE_BASE}?documentType=A85")
    payload = {
        "document_type": dataset["document_type"],
        "article": dataset.get("article"),
        "indicator": dataset.get("indicator"),
        "unit_code": dataset.get("unit_code"),
        "series": series,
        "queries_attempted": queries_attempted,
        "queries_succeeded": queries_succeeded,
    }
    return payload, last_url, last_status, None


INGEST_STATUS_LAKE_PATH = "status/ingest_status.json"

SOURCE_IDS = (
    "central_banks",
    "eurostat",
    "ecb",
    "dst",
    "ep_opendata",
    "eea",
    "oecd",
    "ted",
    "transparency_register",
    "eu_sanctions",
    "entsoe",
)


def _record_from_bronze_file(stored: dict[str, Any]) -> dict[str, Any]:
    payload = stored["payload"]
    return {
        "ingested_at": stored["ingested_at"],
        "source_id": stored["source_id"],
        "dataset_code": stored["dataset_code"],
        "source_url": stored.get("source_url", ""),
        "etag": stored.get("etag"),
        "payload_sha256": stored.get("payload_sha256") or _sha256(payload),
        "http_status": stored.get("http_status", 200),
        "payload_json": json.dumps(payload, ensure_ascii=False),
    }


def _latest_stored_bronze(
    storage: LakeStorage, source_id: str, dataset_code: str
) -> dict[str, Any] | None:
    """Return the newest Bronze payload kept for one dataset, if any."""
    prefix = f"bronze/{source_id}/{dataset_code}"
    try:
        files = [name for name in storage.list_files(prefix) if name.endswith(".json")]
    except Exception as exc:  # listing failures must not stop the pipeline
        print(f"WARNING: could not list previous Bronze files for {prefix}: {exc}")
        return None
    best: dict[str, Any] | None = None
    # Paths contain ingest_date=YYYY-MM-DD, so the reverse order starts with the newest day.
    for name in sorted(files, reverse=True):
        try:
            stored = storage.read_json(name)
        except Exception:
            continue
        if not isinstance(stored, dict) or "payload" not in stored:
            continue
        if best is None or str(stored.get("ingested_at", "")) > str(best.get("ingested_at", "")):
            best = stored
        day = name.split("ingest_date=", 1)[-1][:10]
        if best is not None and day < str(best.get("ingested_at", ""))[:10]:
            break
    return best


def _expected_datasets(
    registry: dict[str, Any], source_id: str, *, live: bool = False
) -> list[str]:
    if source_id == "ep_opendata":
        return ["meps", "plenary_decisions"]
    source = (registry.get("sources") or {}).get(source_id) or {}
    return [
        str(item["dataset_code"])
        for item in source.get("datasets") or []
        # Datasets with live_fetch: false are only loaded from fixtures.
        if not (live and item.get("live_fetch") is False)
    ]


def carry_forward_missing(
    records: list[dict[str, Any]],
    report: list[dict[str, Any]],
    registry: dict[str, Any],
    storage: LakeStorage,
) -> list[dict[str, Any]]:
    """Reuse the last stored Bronze payload for datasets missing from this run.

    A source that is down, times out or only returns part of its datasets keeps its
    last good data instead of disappearing from Silver. The reused records keep
    their original ingested_at, so freshness still shows the real age.
    """
    present = {(record["source_id"], record["dataset_code"]) for record in records}
    by_source = {item["source_id"]: item for item in report}
    carried: list[dict[str, Any]] = []
    for source_id in SOURCE_IDS:
        entry = by_source.get(source_id)
        if entry is None:
            entry = _status_entry(source_id, "failed", detail="no ingest result")
            report.append(entry)
            by_source[source_id] = entry
        expected = _expected_datasets(registry, source_id, live=storage.settings.is_live)
        seen = {code for (src, code) in present if src == source_id}
        missing = [code for code in expected if code not in seen]
        # Datasets that are not listed in the registry but were stored earlier.
        if not expected:
            missing = []
        restored: list[str] = []
        kept_since: list[str] = []
        for dataset_code in missing:
            stored = _latest_stored_bronze(storage, source_id, dataset_code)
            if stored is None:
                continue
            record = _record_from_bronze_file(stored)
            carried.append(record)
            restored.append(dataset_code)
            kept_since.append(str(record["ingested_at"]))
        entry["carried_forward"] = restored
        entry["last_good_ingested_at"] = min(kept_since) if kept_since else None
        if restored and entry["status"] in {"failed", "skipped"}:
            entry["status"] = "degraded"
        elif restored and entry["status"] == "ok":
            entry["status"] = "degraded"
        elif entry["status"] == "failed" and not restored and not seen:
            entry["status"] = "failed"
    return carried

def _status_entry(
    source_id: str,
    status: str,
    *,
    datasets: int = 0,
    detail: str = "",
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "status": status,
        "datasets": datasets,
        "detail": detail,
    }


def ingest_all(
    settings: Settings | None = None,
    storage: LakeStorage | None = None,
) -> list[dict[str, Any]]:
    settings = settings or load_settings()
    storage = storage or get_storage(settings)
    registry = load_registry(str(settings.registry_path))
    ingested_at = _now()
    records: list[dict[str, Any]] = []
    report: list[dict[str, Any]] = []

    def add_records(source_id: str, fetched: list[tuple[str, Any, str, int, str | None]]) -> None:
        for dataset_code, payload, url, status, etag in fetched:
            records.append(
                _record(
                    source_id=source_id,
                    dataset_code=dataset_code,
                    source_url=url,
                    payload=payload,
                    http_status=status,
                    etag=etag,
                    ingested_at=ingested_at,
                )
            )

    def fetch_source_datasets(
        source_id: str,
        datasets: list[dict[str, Any]],
        fetcher: Any,
    ) -> list[tuple[str, Any, str, int, str | None]]:
        fetched: list[tuple[str, Any, str, int, str | None]] = []
        errors: list[str] = []
        for dataset in datasets:
            dataset_code = dataset["dataset_code"]
            try:
                fetched.append((dataset_code, *fetcher(settings, dataset)))
            except Exception as exc:
                detail = f"{dataset_code}: {type(exc).__name__}: {exc}"
                errors.append(detail)
                print(f"ERROR: live ingest failed for {source_id}/{dataset_code}: {detail}")
                if not settings.is_live:
                    raise
        if not fetched and errors:
            raise RuntimeError("; ".join(errors[:5]))
        if errors:
            print(
                f"WARNING: {source_id} continued after dataset errors: " + "; ".join(errors[:5])
            )
        return fetched

    source_jobs: list[tuple[str, Any]] = [
        (
            "central_banks",
            lambda: [
                (
                    "national_policy_rates",
                    fetch_central_bank_rates(settings.repo_root),
                    "contracts/central_bank_rates.json",
                    200,
                    None,
                )
            ],
        ),
        (
            "eurostat",
            lambda: fetch_source_datasets(
                "eurostat", registry["sources"]["eurostat"]["datasets"], fetch_eurostat
            ),
        ),
        (
            "ecb",
            lambda: fetch_source_datasets(
                "ecb", registry["sources"]["ecb"]["datasets"], fetch_ecb
            ),
        ),
        (
            "dst",
            lambda: fetch_source_datasets(
                "dst", registry["sources"]["dst"]["datasets"], fetch_dst
            ),
        ),
        ("ep_opendata", lambda: fetch_ep(settings)),
        (
            "eea",
            lambda: fetch_source_datasets(
                "eea", registry["sources"]["eea"]["datasets"], fetch_eea
            ),
        ),
        (
            "oecd",
            lambda: fetch_source_datasets(
                "oecd", registry["sources"]["oecd"]["datasets"], fetch_oecd
            ),
        ),
        ("ted", lambda: [("notices", *fetch_ted(settings))]),
        ("transparency_register", lambda: [("organisations", *fetch_transparency(settings))]),
        ("eu_sanctions", lambda: [("consolidated", *fetch_sanctions(settings))]),
    ]

    for source_id, job in source_jobs:
        try:
            fetched = job()
            add_records(source_id, fetched)
            report.append(_status_entry(source_id, "ok", datasets=len(fetched)))
        except Exception as exc:
            detail = f"{type(exc).__name__}: {exc}"
            print(f"ERROR: live ingest failed for {source_id}: {detail}")
            report.append(_status_entry(source_id, "failed", detail=detail[:800]))
            if not settings.is_live:
                raise

    token = os.environ.get("ENTSOE_API_TOKEN", "").strip()
    if settings.is_live and not token:
        message = (
            "ENTSO-E skipped: ENTSOE_API_TOKEN is not set. "
            "Live ingest continues without Transparency Platform data."
        )
        warnings.warn(message, stacklevel=2)
        print(f"WARNING: {message}")
        report.append(_status_entry("entsoe", "skipped", detail=message))
    else:
        try:
            fetched = []
            queries_attempted = 0
            queries_succeeded = 0
            for dataset in registry["sources"]["entsoe"]["datasets"]:
                result = fetch_entsoe(settings, dataset)
                if result is None:
                    continue
                payload = result[0]
                if settings.is_live and isinstance(payload, dict):
                    queries_attempted += int(payload.get("queries_attempted") or 0)
                    queries_succeeded += int(payload.get("queries_succeeded") or 0)
                fetched.append((dataset["dataset_code"], *result))
            require_some_entsoe_series_success(
                settings, queries_attempted, queries_succeeded
            )
            add_records("entsoe", fetched)
            report.append(_status_entry("entsoe", "ok", datasets=len(fetched)))
        except Exception as exc:
            detail = f"{type(exc).__name__}: {exc}"
            print(f"ERROR: live ingest failed for entsoe: {detail}")
            report.append(_status_entry("entsoe", "failed", detail=detail[:800]))
            if not settings.is_live:
                raise

    for record in records:
        _persist(storage, record)

    carried = carry_forward_missing(records, report, registry, storage)
    if carried:
        print(
            "WARNING: reusing last stored Bronze payloads for "
            + ", ".join(sorted({f"{r['source_id']}/{r['dataset_code']}" for r in carried}))
        )
    records.extend(carried)

    table = pa.Table.from_pylist(records)
    storage.write_delta("bronze/raw_payloads", table, mode="overwrite")
    manifest = settings.repo_root / "data" / "warehouse" / "bronze_manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        json.dumps(
            [{k: v for k, v in record.items() if k != "payload_json"} for record in records],
            indent=2,
        ),
        encoding="utf-8",
    )
    status_path = settings.repo_root / "data" / "warehouse" / "ingest_status.json"
    status_payload = {
        "mode": settings.mode,
        "generated_at": ingested_at.isoformat(),
        "sources": report,
    }
    status_path.write_text(json.dumps(status_payload, indent=2), encoding="utf-8")
    try:
        storage.write_json(INGEST_STATUS_LAKE_PATH, status_payload)
    except Exception as exc:
        print(f"WARNING: could not store ingest status in the lake: {exc}")
    if settings.is_live:
        print("Live ingest status:")
        print(json.dumps(status_payload, indent=2))
        failed = [item["source_id"] for item in report if item["status"] == "failed"]
        if not records:
            raise RuntimeError("Live ingest produced no Bronze records")
        if failed:
            print(
                "WARNING: live sources failed and the pipeline continues: " + ", ".join(failed)
            )
    ingest_all.last_status = status_payload  # type: ignore[attr-defined]
    return records


def load_bronze_records(storage: LakeStorage | None = None) -> list[dict[str, Any]]:
    storage = storage or get_storage()
    table = storage.read_delta("bronze/raw_payloads")
    return table.to_pylist()
