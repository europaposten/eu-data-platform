"""End-to-end phase 1 pipeline with a dbt circuit breaker before publication."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.export.catalog import export_catalog
from eu_data_platform.export.datapackage import export_datapackage
from eu_data_platform.export.ontology import export_ontology
from eu_data_platform.export.static import export_static
from eu_data_platform.ingest.bronze import ingest_all
from eu_data_platform.silver.transform import build_silver
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import SILVER_TABLES, connect, load_silver, publish_gold

SOURCE_STATUS_LAKE_PATH = "status/source_status.json"


class CircuitBreakerError(RuntimeError):
    pass


def run_dbt(
    settings: Settings,
    command: str | list[str] = "build",
    *,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    project = settings.repo_root / "dbt_project"
    env = os.environ.copy()
    env["EU_DATA_WAREHOUSE"] = str(settings.warehouse_path)
    env["DBT_PROFILES_DIR"] = str(project)
    args = command.split() if isinstance(command, str) else command
    result = subprocess.run(
        ["dbt", *args, "--project-dir", str(project), "--profiles-dir", str(project)],
        cwd=settings.repo_root,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise CircuitBreakerError(
            "dbt circuit breaker tripped; Gold was not published.\n"
            + result.stdout[-4000:]
            + "\n"
            + result.stderr[-2000:]
        )
    return result


# Sources that stay stale longer than this stop the workflow. Shorter outages of
# one upstream source only mark that source as stale.
STALE_FAIL_AFTER = timedelta(days=7)

SOURCE_TABLES: dict[str, tuple[str, ...]] = {
    "central_banks": ("macro_observations",),
    "eurostat": ("macro_observations",),
    "ecb": ("macro_observations",),
    "dst": ("macro_observations",),
    "eea": ("macro_observations",),
    "oecd": ("macro_observations",),
    "ep_opendata": ("parliament_meps", "parliament_votes", "parliament_member_votes"),
    "entsoe": ("energy_observations",),
    "ted": ("ted_notices",),
    "transparency_register": ("lobby_organisations",),
    "eu_sanctions": ("sanctions_entities",),
}


def _parse_time(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def read_freshness_results(settings: Settings) -> dict[str, dict[str, Any]]:
    """Read per-table freshness written by `dbt source freshness`."""
    path = settings.repo_root / "dbt_project" / "target" / "sources.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    results: dict[str, dict[str, Any]] = {}
    for item in payload.get("results", []):
        table = str(item.get("unique_id", "")).rsplit(".", 1)[-1]
        results[table] = {
            "status": item.get("status"),
            "max_loaded_at": item.get("max_loaded_at"),
            "age_seconds": item.get("max_loaded_at_time_ago_in_s"),
        }
    return results


def _silver_loaded_at(settings: Settings) -> dict[str, dict[str, datetime | None]]:
    """Latest _ingested_at per Silver table, and per source inside macro_observations."""
    loaded: dict[str, dict[str, datetime | None]] = {}
    if not Path(settings.warehouse_path).exists():
        return loaded
    con = connect(settings)
    try:
        for table in SILVER_TABLES:
            try:
                if table == "macro_observations":
                    rows = con.execute(
                        "SELECT source_id, max(_ingested_at) FROM silver.macro_observations "
                        "GROUP BY source_id"
                    ).fetchall()
                    loaded[table] = {str(src): _parse_time(ts) for src, ts in rows}
                else:
                    row = con.execute(f"SELECT max(_ingested_at) FROM silver.{table}").fetchone()
                    loaded[table] = {"*": _parse_time(row[0]) if row else None}
            except Exception:
                loaded[table] = {}
    finally:
        con.close()
    return loaded


def evaluate_sources(
    settings: Settings,
    ingest_status: dict[str, Any] | None,
    freshness: dict[str, dict[str, Any]],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Combine ingest results and dbt freshness into one status per source."""
    now = now or datetime.now(UTC)
    ingest_by_source = {
        item["source_id"]: item for item in (ingest_status or {}).get("sources", [])
    }
    loaded = _silver_loaded_at(settings)
    sources: list[dict[str, Any]] = []
    for source_id, tables in SOURCE_TABLES.items():
        entry = ingest_by_source.get(source_id, {})
        ingest_state = entry.get("status", "unknown")
        stamps: list[datetime] = []
        for table in tables:
            per_table = loaded.get(table, {})
            if table == "macro_observations":
                stamp = per_table.get(source_id)
            else:
                stamp = per_table.get("*")
            if stamp is not None:
                stamps.append(stamp)
        last_loaded = max(stamps) if stamps else None
        age = (now - last_loaded) if last_loaded else None
        freshness_states = [freshness[t]["status"] for t in tables if t in freshness]
        has_data = last_loaded is not None
        stale_too_long = has_data and age is not None and age > STALE_FAIL_AFTER
        if not has_data:
            state = "missing"
        elif stale_too_long:
            state = "stale"
        elif ingest_state in {"failed", "degraded", "skipped"}:
            state = "degraded"
        elif any(state in {"warn", "error", "runtime error"} for state in freshness_states):
            state = "degraded"
        else:
            state = "ok"
        sources.append(
            {
                "source_id": source_id,
                "status": state,
                "ingest_status": ingest_state,
                "last_loaded_at": last_loaded.isoformat() if last_loaded else None,
                "age_hours": round(age.total_seconds() / 3600, 1) if age else None,
                "carried_forward": entry.get("carried_forward", []),
                "freshness": {t: freshness[t]["status"] for t in tables if t in freshness},
                "detail": str(entry.get("detail", ""))[:300],
            }
        )
    with_data = [item for item in sources if item["status"] != "missing"]
    too_stale = [item["source_id"] for item in sources if item["status"] == "stale"]
    problems: list[str] = []
    if not with_data:
        problems.append("no source has data in Silver")
    if too_stale:
        problems.append(
            "sources stale for more than "
            f"{STALE_FAIL_AFTER.days} days: " + ", ".join(too_stale)
        )
    fetched = [
        item["source_id"]
        for item in sources
        if item["ingest_status"] not in {"failed", "skipped", "unknown"}
    ]
    if ingest_by_source and not fetched:
        problems.append("all sources failed to deliver data in this run")
    degraded = [item["source_id"] for item in sources if item["status"] in {"degraded", "missing"}]
    return {
        "generated_at": now.replace(microsecond=0).isoformat(),
        "overall": "failed" if problems else ("degraded" if degraded else "ok"),
        "problems": problems,
        "degraded_sources": degraded,
        "sources": sources,
    }


def _write_source_status(settings: Settings, report: dict[str, Any]) -> None:
    out = settings.repo_root / "data" / "warehouse" / "source_status.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    try:
        get_storage(settings).write_json(SOURCE_STATUS_LAKE_PATH, report)
    except Exception as exc:
        print(f"WARNING: could not store source status in the lake: {exc}")


def read_source_status(settings: Settings) -> dict[str, Any]:
    path = settings.repo_root / "data" / "warehouse" / "source_status.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def raise_for_source_problems(settings: Settings) -> None:
    """Fail the run after publication when the source health report has problems."""
    problems = read_source_status(settings).get("problems") or []
    if problems:
        raise CircuitBreakerError(
            "Source health check failed after Gold was published: " + "; ".join(problems)
        )


def check_freshness(
    settings: Settings, ingest_status: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Run dbt source freshness without blocking publication of healthy sources."""
    result = run_dbt(settings, "source freshness", check=False)
    print(result.stdout[-6000:])
    freshness = read_freshness_results(settings)
    if result.returncode != 0 and not freshness:
        _write_source_status(
            settings,
            {
                "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                "overall": "failed",
                "problems": ["dbt source freshness could not run"],
                "degraded_sources": [],
                "sources": [],
            },
        )
        raise CircuitBreakerError(
            "dbt source freshness could not run.\n"
            + result.stdout[-4000:]
            + "\n"
            + result.stderr[-2000:]
        )
    if ingest_status is None:
        status_path = settings.repo_root / "data" / "warehouse" / "ingest_status.json"
        if status_path.exists():
            ingest_status = json.loads(status_path.read_text(encoding="utf-8"))
    report = evaluate_sources(settings, ingest_status, freshness)
    _write_source_status(settings, report)
    if report["degraded_sources"]:
        print(
            "WARNING: publishing Gold with degraded sources: "
            + ", ".join(report["degraded_sources"])
        )
    if report["problems"]:
        raise CircuitBreakerError(
            "Source health check failed after Gold was built: " + "; ".join(report["problems"])
        )
    return report


def publish_gold_exports(settings: Settings | None = None) -> dict[str, object]:
    """Write static Gold files plus catalog, ontology and datapackage artifacts."""
    settings = settings or load_settings()
    return {
        "exports": export_static(settings),
        "catalog": export_catalog(settings),
        "ontology": export_ontology(settings),
        "datapackage": export_datapackage(settings),
    }


def run_pipeline(settings: Settings | None = None, *, publish: bool = True) -> dict[str, object]:
    settings = settings or load_settings()
    bronze = ingest_all(settings)
    ingest_status = getattr(ingest_all, "last_status", {})
    silver = build_silver(settings, bronze_records=bronze)
    load_silver(settings)
    run_dbt(settings, "build")
    source_status: dict[str, Any] = {}
    freshness_error: CircuitBreakerError | None = None
    try:
        source_status = check_freshness(settings, ingest_status or None)
    except CircuitBreakerError as exc:
        freshness_error = exc
    if publish:
        publish_gold(settings)
        published = publish_gold_exports(settings)
        exports = published["exports"]
        catalog = published["catalog"]
        ontology = published["ontology"]
        datapackage = published["datapackage"]
    else:
        exports = {}
        catalog = export_catalog(settings)
        ontology = export_ontology(settings)
        datapackage = export_datapackage(settings)
    if freshness_error is not None:
        raise freshness_error
    return {
        "bronze_payloads": len(bronze),
        "silver": silver,
        "exports": exports,
        "catalog": catalog,
        "ontology": ontology,
        "datapackage": datapackage,
        "warehouse": str(settings.warehouse_path),
        "ingest_status": ingest_status,
        "source_status": source_status,
    }



def dbt_test(settings: Settings | None = None) -> None:
    run_dbt(settings or load_settings(), "test")


def project_root() -> Path:
    return load_settings().repo_root
