"""Silver transforms: normalize, validate, and stamp license metadata."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

import pandas as pd
import pyarrow as pa

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.geo.codes import geo_iso2, nuts_code_for
from eu_data_platform.ingest.bronze import load_bronze_records
from eu_data_platform.ingest.entsoe import interconnector_for
from eu_data_platform.ingest.jsonstat import unfold_jsonstat
from eu_data_platform.ingest.oecd import unfold_oecd_sdmx
from eu_data_platform.ingest.periods import period_bounds
from eu_data_platform.ingest.sanctions import parse_sanctions_payload
from eu_data_platform.ingest.sdmx import unfold_sdmx_json
from eu_data_platform.ingest.ted import parse_ted_payload
from eu_data_platform.licenses.rules import (
    attribution_for,
    commercial_eligible,
    dataset_config,
    flow_down_required,
    source_config,
)
from eu_data_platform.silver.schemas import (
    ENERGY_SCHEMA,
    LOBBY_SCHEMA,
    MACRO_SCHEMA,
    MEMBER_VOTE_SCHEMA,
    MEP_SCHEMA,
    SANCTIONS_SCHEMA,
    TED_SCHEMA,
    VOTE_SCHEMA,
    EnergyObservation,
    MacroObservation,
    validate_frame,
)
from eu_data_platform.storage.backend import LakeStorage, get_storage

GEO_KEYS = ("geo", "GEO", "REF_AREA", "LOCATION")
TIME_KEYS = ("time", "TIME_PERIOD", "Tid", "tid")


def _access_date(ingested_at: str) -> date:
    return datetime.fromisoformat(ingested_at).date()


def _pick(row: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return str(row[key])
    return None


def _macro_row(
    *,
    source_id: str,
    dataset_code: str,
    indicator: str,
    geo_code: str,
    period: str,
    frequency: str,
    unit_code: str,
    obs_value: float,
    ingested_at: str,
    currency: str | None = None,
    seasonal_adj: str | None = None,
    classification: str | None = None,
    cn_digits: int | None = None,
    previous_obs_value: float | None = None,
    derived: float | None = None,
    derived_method: str | None = None,
    central_bank: str | None = None,
    rate_type: str | None = None,
    value_pct: float | None = None,
    source_url: str | None = None,
    valid_from: str | None = None,
    attribution: str | None = None,
) -> dict[str, Any]:
    start, end, inferred = period_bounds(period, frequency)
    access = _access_date(ingested_at)
    dataset = dataset_config(source_id, dataset_code)
    doi = dataset.get("doi")
    eligible = commercial_eligible(
        source_id,
        dataset_code,
        geo_code,
        classification=classification,
        cn_digits=cn_digits,
    )
    attribution = attribution or attribution_for(
        source_id, dataset_code, access, derived=derived is not None
    )
    record = {
        "series_id": f"{source_id}:{dataset_code}:{indicator}:{geo_code}",
        "source_id": source_id,
        "dataset_code": dataset_code,
        "indicator": indicator,
        "geo_code": geo_code,
        "geo_iso2": geo_iso2(geo_code),
        "nuts_code": nuts_code_for(geo_code),
        "period": period,
        "period_start": start,
        "period_end": end,
        "frequency": frequency or inferred,
        "unit_code": unit_code,
        "currency": currency,
        "seasonal_adj": seasonal_adj,
        "obs_value": float(obs_value),
        "obs_value_derived": derived,
        "derived_method": derived_method,
        "previous_obs_value": previous_obs_value,
        "classification": classification,
        "cn_digits": cn_digits,
        "country_code": geo_iso2(geo_code),
        "central_bank": central_bank,
        "rate_type": rate_type,
        "value_pct": value_pct,
        "source_url": source_url,
        "valid_from": valid_from or start.isoformat(),
        "retrieved_at": ingested_at,
        "_source_id": source_id,
        "_dataset_code": dataset_code,
        "_ingested_at": datetime.fromisoformat(ingested_at),
        "_source_attribution": attribution,
        "_license_id": source_config(source_id)["license_id"],
        "_is_commercial_eligible": eligible,
        "_access_date": access,
        "_doi": doi,
        "_flow_down_required": flow_down_required(source_id),
    }
    MacroObservation.model_validate(record)
    return record


def _eurostat_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("eurostat", record["dataset_code"])
    revisions = (payload.get("extension") or {}).get("revisions") or {}
    rows = []
    for item in unfold_jsonstat(payload):
        geo = _pick(item, GEO_KEYS) or "EU27_2020"
        period = _pick(item, TIME_KEYS)
        if not period:
            continue
        cn_digits = None
        classification = dataset.get("classification")
        if item.get("cn_digits"):
            cn_digits = int(item["cn_digits"])
        if str(item.get("n_cn", "")).upper() in {"CN8", "8"}:
            cn_digits = 8
        obs_value = float(item["obs_value"])
        unit_code = str(item.get("unit") or dataset.get("unit_code") or "")
        if record["dataset_code"] == "nrg_pc_204":
            # Eurostat publishes EUR per kWh; the API series is eurocent/kWh,
            # matching the editorial dataset (DK 23.75 in 2026-S1).
            obs_value = round(obs_value * 100, 4)
            unit_code = "EUROCENT_PER_KWH"
        rows.append(
            _macro_row(
                source_id="eurostat",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code=geo,
                period=period,
                frequency=dataset.get("frequency") or "A",
                unit_code=unit_code,
                obs_value=obs_value,
                ingested_at=record["ingested_at"],
                currency=item.get("currency"),
                seasonal_adj=item.get("s_adj"),
                classification=classification,
                cn_digits=cn_digits,
                previous_obs_value=revisions.get(f"{geo}|{period}"),
            )
        )
    return rows


def _central_bank_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("central_banks", record["dataset_code"])
    rows = []
    for item in payload.get("observations", []):
        rows.append(
            _macro_row(
                source_id="central_banks",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code=item["country_code"],
                period=item["period"],
                frequency="D",
                unit_code="PC",
                obs_value=item["value_pct"],
                ingested_at=record["ingested_at"],
                central_bank=item["central_bank"],
                rate_type=item["rate_type"],
                value_pct=float(item["value_pct"]),
                source_url=item["source_url"],
                valid_from=item["valid_from"],
                attribution=(
                    f"{item['central_bank']}: {item['rate_type']}, "
                    f"accessed {record['ingested_at'][:10]}. Source: {item['source_url']}"
                ),
            )
        )
    return rows


def _ecb_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("ecb", record["dataset_code"])
    unfolded = unfold_sdmx_json(payload)
    unfolded.sort(key=lambda item: item["period"])
    rows = []
    previous = None
    for item in unfolded:
        raw = float(item["obs_value"])
        derived = None
        method = None
        if previous is not None:
            derived = raw - previous
            method = "period_change_own_calculation"
        geo = dataset.get("geo_code") or item.get("REF_AREA") or item.get("CURRENCY") or "EA"
        rows.append(
            _macro_row(
                source_id="ecb",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code=str(geo),
                period=item["period"],
                frequency=dataset.get("frequency") or "D",
                unit_code=dataset.get("unit_code") or "",
                obs_value=raw,
                ingested_at=record["ingested_at"],
                derived=derived,
                derived_method=method,
            )
        )
        previous = raw
    return rows


def _dst_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("dst", record["dataset_code"])
    rows = []
    previous = None
    unfolded = unfold_jsonstat(payload)
    unfolded.sort(key=lambda item: _pick(item, TIME_KEYS) or "")
    for item in unfolded:
        period = _pick(item, TIME_KEYS)
        if not period:
            continue
        raw = float(item["obs_value"])
        derived = None
        method = None
        if previous is not None and dataset["indicator"].endswith("rate"):
            derived = raw - previous
            method = "period_change_own_calculation"
        rows.append(
            _macro_row(
                source_id="dst",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code="DK",
                period=period,
                frequency=dataset.get("frequency") or "A",
                unit_code=dataset.get("unit_code") or "",
                obs_value=raw,
                ingested_at=record["ingested_at"],
                derived=derived,
                derived_method=method,
            )
        )
        previous = raw
    return rows


def _eea_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("eea", record["dataset_code"])
    rows = []
    for item in payload.get("results") or payload.get("rows") or []:
        geo = str(item.get("country_code") or item.get("geo_code") or item.get("Country") or "")
        if record["dataset_code"] == "ghg_inventory_total":
            period = str(item.get("year") or item.get("period"))
            value = item.get("emissions", item.get("obs_value"))
        elif record["dataset_code"] == "air_quality_pm10":
            period = str(item.get("period") or item.get("year"))
            value = item.get("obs_value", item.get("value"))
        else:
            period = str(item.get("year") or item.get("period"))
            value = item.get("obs_value", item.get("value"))
        if not geo or value is None or period in {"None", ""}:
            continue
        rows.append(
            _macro_row(
                source_id="eea",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code=geo,
                period=period,
                frequency=dataset.get("frequency") or "A",
                unit_code=str(item.get("unit") or dataset.get("unit_code") or ""),
                obs_value=float(value),
                ingested_at=record["ingested_at"],
            )
        )
    return rows


def _oecd_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("oecd", record["dataset_code"])
    rows = []
    for item in unfold_oecd_sdmx(payload):
        geo = str(item.get("REF_AREA") or item.get("LOCATION") or "")
        period = str(item.get("period") or item.get("TIME_PERIOD") or "")
        if not geo or not period:
            continue
        rows.append(
            _macro_row(
                source_id="oecd",
                dataset_code=record["dataset_code"],
                indicator=dataset["indicator"],
                geo_code=geo,
                period=period,
                frequency=dataset.get("frequency") or "M",
                unit_code=dataset.get("unit_code") or "",
                obs_value=float(item["obs_value"]),
                ingested_at=record["ingested_at"],
            )
        )
    return rows


def _entsoe_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    dataset = dataset_config("entsoe", record["dataset_code"])
    access = _access_date(record["ingested_at"])
    attribution = attribution_for("entsoe", record["dataset_code"], access)
    license_id = source_config("entsoe")["license_id"]
    ingested = datetime.fromisoformat(record["ingested_at"])
    article = str(payload.get("article") or dataset.get("article") or "")
    document_type = str(payload.get("document_type") or dataset.get("document_type") or "")
    indicator = str(payload.get("indicator") or dataset.get("indicator") or record["dataset_code"])
    unit_code = str(payload.get("unit_code") or dataset.get("unit_code") or "")
    data_item = dataset.get("data_item")
    rows = []
    for series in payload.get("series") or []:
        in_domain = series.get("in_domain")
        out_domain = series.get("out_domain")
        geo = str(series.get("geo_code") or in_domain or out_domain or "")
        connector = series.get("interconnector") or interconnector_for(in_domain, out_domain)
        for point in series.get("points") or []:
            period = str(point["period"])
            start, end, inferred = period_bounds(period, dataset.get("frequency") or "H")
            eligible = commercial_eligible(
                "entsoe",
                record["dataset_code"],
                geo,
                article=article,
                document_type=document_type,
                interconnector=connector,
                in_domain=in_domain,
                out_domain=out_domain,
                data_item=data_item,
            )
            # Day-ahead prices stay in Silver for audit, never in commercial Gold.
            if article == "12.1.d" or document_type == "A44":
                eligible = False
            row = {
                "series_id": (
                    f"entsoe:{record['dataset_code']}:{indicator}:{geo}:"
                    f"{in_domain or ''}:{out_domain or ''}"
                ),
                "source_id": "entsoe",
                "dataset_code": record["dataset_code"],
                "indicator": indicator,
                "article": article,
                "document_type": document_type,
                "geo_code": geo,
                "geo_iso2": geo_iso2(geo.split("-")[0] if "-" in geo else geo),
                "in_domain": in_domain,
                "out_domain": out_domain,
                "interconnector": connector,
                "period": period,
                "period_start": start,
                "period_end": end,
                "frequency": dataset.get("frequency") or inferred,
                "unit_code": series.get("unit_code") or unit_code,
                "obs_value": float(point["value"]),
                "data_item": data_item,
                "_source_id": "entsoe",
                "_dataset_code": record["dataset_code"],
                "_ingested_at": ingested,
                "_source_attribution": attribution,
                "_license_id": license_id,
                "_is_commercial_eligible": eligible,
                "_access_date": access,
            }
            EnergyObservation.model_validate(row)
            rows.append(row)
    return rows


def _empty_energy_frame() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "series_id",
            "source_id",
            "dataset_code",
            "indicator",
            "article",
            "document_type",
            "geo_code",
            "geo_iso2",
            "in_domain",
            "out_domain",
            "interconnector",
            "period",
            "period_start",
            "period_end",
            "frequency",
            "unit_code",
            "obs_value",
            "data_item",
            "_source_id",
            "_dataset_code",
            "_ingested_at",
            "_source_attribution",
            "_license_id",
            "_is_commercial_eligible",
            "_access_date",
        ]
    )


def _mep_id(value: str) -> str:
    return str(value).replace("person/", "")


def _ep_tables(
    records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    meps_record = next((item for item in records if item["dataset_code"] == "meps"), None)
    votes_record = next(
        (item for item in records if item["dataset_code"] == "plenary_decisions"), None
    )
    if meps_record is None or votes_record is None:
        return [], [], []
    access = _access_date(meps_record["ingested_at"])
    attribution = attribution_for("ep_opendata", "meps", access)
    license_id = source_config("ep_opendata")["license_id"]
    ingested = datetime.fromisoformat(meps_record["ingested_at"])

    meps = []
    payload = json.loads(meps_record["payload_json"])
    for item in payload.get("data", []):
        country = item.get("api:country-of-representation") or item.get("country") or ""
        meps.append(
            {
                "mep_id": _mep_id(item.get("identifier") or item.get("id")),
                "full_name": item.get("label") or "",
                "family_name": item.get("familyName"),
                "given_name": item.get("givenName"),
                "country_code": geo_iso2(country),
                "political_group": item.get("api:political-group") or item.get("politicalGroup"),
                "_source_id": "ep_opendata",
                "_dataset_code": "meps",
                "_ingested_at": ingested,
                "_source_attribution": attribution,
                "_license_id": license_id,
                "_is_commercial_eligible": True,
                "_access_date": access,
            }
        )

    vote_access = _access_date(votes_record["ingested_at"])
    vote_attr = attribution_for("ep_opendata", "plenary_decisions", vote_access)
    vote_ingested = datetime.fromisoformat(votes_record["ingested_at"])
    votes = []
    member_votes = []
    decisions = json.loads(votes_record["payload_json"]).get("data", [])
    for item in decisions:
        vote_id = item.get("activity_id") or item.get("id")
        sitting = item.get("_sitting_id") or "-".join(str(vote_id).split("-")[:4])
        label = item.get("activity_label") or {}
        title = label.get("en") if isinstance(label, dict) else str(label)
        votes.append(
            {
                "vote_id": vote_id,
                "sitting_id": sitting,
                "vote_date": item.get("activity_date"),
                "title": title,
                "decision_method": item.get("decision_method"),
                "decision_outcome": item.get("decision_outcome"),
                "votes_for": item.get("number_of_votes_favor"),
                "votes_against": item.get("number_of_votes_against"),
                "votes_abstain": item.get("number_of_votes_abstention"),
                "is_roll_call": bool(item.get("had_voter_favor") or item.get("had_voter_against")),
                "_source_id": "ep_opendata",
                "_dataset_code": "plenary_decisions",
                "_ingested_at": vote_ingested,
                "_source_attribution": vote_attr,
                "_license_id": license_id,
                "_is_commercial_eligible": True,
                "_access_date": vote_access,
            }
        )
        for position, key in (
            ("FOR", "had_voter_favor"),
            ("AGAINST", "had_voter_against"),
            ("ABSTAIN", "had_voter_abstention"),
        ):
            for voter in item.get(key) or []:
                member_votes.append(
                    {
                        "vote_id": vote_id,
                        "mep_id": _mep_id(voter),
                        "position": position,
                        "_source_id": "ep_opendata",
                        "_dataset_code": "plenary_decisions",
                        "_ingested_at": vote_ingested,
                        "_source_attribution": vote_attr,
                        "_license_id": license_id,
                        "_is_commercial_eligible": True,
                        "_access_date": vote_access,
                    }
                )
    return meps, votes, member_votes


def _license_stamp(source_id: str, dataset_code: str, ingested_at: str) -> dict[str, Any]:
    access = _access_date(ingested_at)
    return {
        "_source_id": source_id,
        "_dataset_code": dataset_code,
        "_ingested_at": datetime.fromisoformat(ingested_at),
        "_source_attribution": attribution_for(source_id, dataset_code, access),
        "_license_id": source_config(source_id)["license_id"],
        "_is_commercial_eligible": commercial_eligible(source_id, dataset_code, "EU"),
        "_access_date": access,
    }


def _empty_typed_frame(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(columns=columns)


TED_COLUMNS = [
    "notice_id",
    "publication_date",
    "buyer_country",
    "geo_iso2",
    "buyer_name",
    "cpv_code",
    "cpv_division",
    "title",
    "estimated_value",
    "currency",
    "notice_type",
    "is_danish",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]
LOBBY_COLUMNS = [
    "organisation_id",
    "name",
    "acronym",
    "country",
    "country_code",
    "city",
    "category",
    "interest_represented",
    "lobby_spend_eur",
    "currency",
    "members_fte",
    "ep_accredited_persons",
    "registration_date",
    "last_update_date",
    "website",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]
MEP_COLUMNS = [
    "mep_id",
    "full_name",
    "family_name",
    "given_name",
    "country_code",
    "political_group",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]
VOTE_COLUMNS = [
    "vote_id",
    "sitting_id",
    "vote_date",
    "title",
    "decision_method",
    "decision_outcome",
    "votes_for",
    "votes_against",
    "votes_abstain",
    "is_roll_call",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]
MEMBER_VOTE_COLUMNS = [
    "vote_id",
    "mep_id",
    "position",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]
SANCTIONS_COLUMNS = [
    "entity_id",
    "name",
    "full_name",
    "entity_type",
    "programme",
    "regime_id",
    "regime_title",
    "listed_on",
    "id_code",
    "_source_id",
    "_dataset_code",
    "_ingested_at",
    "_source_attribution",
    "_license_id",
    "_is_commercial_eligible",
    "_access_date",
]


def _ted_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    stamp = _license_stamp("ted", record["dataset_code"], record["ingested_at"])
    rows = []
    for item in parse_ted_payload(payload):
        if not item.get("publication_date") or not item.get("title"):
            continue
        geo = item.get("geo_iso2") or geo_iso2(str(item.get("buyer_country") or ""))
        row = {
            "notice_id": str(item["notice_id"]),
            "publication_date": str(item["publication_date"])[:10],
            "buyer_country": str(item.get("buyer_country") or geo or "EU"),
            "geo_iso2": geo,
            "buyer_name": item.get("buyer_name") or "",
            "cpv_code": item.get("cpv_code") or "",
            "cpv_division": item.get("cpv_division") or "",
            "title": item.get("title") or "",
            "estimated_value": item.get("estimated_value"),
            "currency": item.get("currency"),
            "notice_type": item.get("notice_type") or "",
            "is_danish": bool(item.get("is_danish") or geo == "DK"),
            **stamp,
        }
        row["_is_commercial_eligible"] = commercial_eligible(
            "ted", record["dataset_code"], geo or "EU"
        )
        rows.append(row)
    return rows


def _lobby_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    stamp = _license_stamp("transparency_register", record["dataset_code"], record["ingested_at"])
    rows = []
    for item in payload.get("results") or []:
        country_code = str(item.get("country_code") or "")
        if not item.get("organisation_id") or not item.get("name") or not country_code:
            continue
        row = {
            "organisation_id": str(item["organisation_id"]),
            "name": str(item["name"]),
            "acronym": item.get("acronym"),
            "country": item.get("country") or country_code,
            "country_code": country_code,
            "city": item.get("city"),
            "category": item.get("category") or "Unknown",
            "interest_represented": item.get("interest_represented"),
            "lobby_spend_eur": item.get("lobby_spend_eur"),
            "currency": item.get("currency") or "EUR",
            "members_fte": item.get("members_fte"),
            "ep_accredited_persons": item.get("ep_accredited_persons"),
            "registration_date": item.get("registration_date"),
            "last_update_date": item.get("last_update_date"),
            "website": item.get("website"),
            **stamp,
        }
        row["_is_commercial_eligible"] = commercial_eligible(
            "transparency_register", record["dataset_code"], country_code
        )
        rows.append(row)
    return rows


def _sanctions_rows(record: dict[str, Any]) -> list[dict[str, Any]]:
    payload = json.loads(record["payload_json"])
    stamp = _license_stamp("eu_sanctions", record["dataset_code"], record["ingested_at"])
    rows = []
    for item in parse_sanctions_payload(payload):
        if not item.get("entity_id") or not item.get("name"):
            continue
        row = {
            "entity_id": str(item["entity_id"]),
            "name": str(item["name"]),
            "full_name": item.get("full_name") or item["name"],
            "entity_type": item.get("entity_type") or "unknown",
            "programme": item.get("programme") or "UNKNOWN",
            "regime_id": item.get("regime_id"),
            "regime_title": item.get("regime_title") or item.get("programme"),
            "listed_on": item.get("listed_on"),
            "id_code": item.get("id_code"),
            **stamp,
        }
        rows.append(row)
    return rows


MACRO_SOURCE_IDS = ("central_banks", "eurostat", "ecb", "dst", "eea", "oecd")


def _retain_previous_macro_sources(
    storage: LakeStorage,
    records: list[dict[str, Any]],
    macro: list[dict[str, Any]],
) -> pd.DataFrame | None:
    """Keep previous Silver rows for macro sources that delivered nothing this run."""
    delivered = {record["source_id"] for record in records}
    missing = [source_id for source_id in MACRO_SOURCE_IDS if source_id not in delivered]
    if not missing or not storage.delta_exists("silver/macro_observations"):
        return None
    try:
        previous = storage.read_delta("silver/macro_observations").to_pandas()
    except Exception as exc:
        print(f"WARNING: could not read previous Silver macro_observations: {exc}")
        return None
    if previous.empty or "source_id" not in previous.columns:
        return None
    kept = previous[previous["source_id"].isin(missing)]
    if kept.empty:
        return None
    print(
        "WARNING: keeping previous Silver rows for macro sources without new data: "
        + ", ".join(sorted(set(kept["source_id"])))
    )
    return kept


def _keep_previous_if_empty(
    storage: LakeStorage, name: str, frame: pd.DataFrame
) -> pd.DataFrame:
    """Do not replace a non-empty Silver table with an empty one."""
    if not frame.empty or not storage.delta_exists(f"silver/{name}"):
        return frame
    try:
        previous = storage.read_delta(f"silver/{name}").to_pandas()
    except Exception as exc:
        print(f"WARNING: could not read previous Silver {name}: {exc}")
        return frame
    if previous.empty:
        return frame
    print(f"WARNING: keeping previous Silver {name} ({len(previous)} rows); no new data")
    return previous


def build_silver(
    settings: Settings | None = None,
    storage: LakeStorage | None = None,
    bronze_records: list[dict[str, Any]] | None = None,
) -> dict[str, int]:
    settings = settings or load_settings()
    storage = storage or get_storage(settings)
    records = bronze_records or load_bronze_records(storage)

    macro: list[dict[str, Any]] = []
    energy: list[dict[str, Any]] = []
    ted: list[dict[str, Any]] = []
    lobby: list[dict[str, Any]] = []
    sanctions: list[dict[str, Any]] = []
    for record in records:
        if record["source_id"] == "central_banks":
            macro.extend(_central_bank_rows(record))
        elif record["source_id"] == "eurostat":
            macro.extend(_eurostat_rows(record))
        elif record["source_id"] == "ecb":
            macro.extend(_ecb_rows(record))
        elif record["source_id"] == "dst":
            macro.extend(_dst_rows(record))
        elif record["source_id"] == "eea":
            macro.extend(_eea_rows(record))
        elif record["source_id"] == "oecd":
            macro.extend(_oecd_rows(record))
        elif record["source_id"] == "entsoe":
            energy.extend(_entsoe_rows(record))
        elif record["source_id"] == "ted":
            ted.extend(_ted_rows(record))
        elif record["source_id"] == "transparency_register":
            lobby.extend(_lobby_rows(record))
        elif record["source_id"] == "eu_sanctions":
            sanctions.extend(_sanctions_rows(record))

    source_urls = {
        (record["source_id"], record["dataset_code"]): record.get("source_url")
        for record in records
    }
    for row in macro:
        if not row.get("source_url"):
            row["source_url"] = source_urls.get((row["source_id"], row["dataset_code"]))
    retained = _retain_previous_macro_sources(storage, records, macro)
    macro_frame = pd.DataFrame(macro)
    if retained is not None:
        macro_frame = (
            pd.concat([macro_frame, retained], ignore_index=True)
            if not macro_frame.empty
            else retained.reset_index(drop=True)
        )

    if macro_frame.empty:
        raise RuntimeError("Silver macro_observations is empty")
    # ECB rule: raw obs_value is the published number. Derived changes live in obs_value_derived.
    validate_frame(macro_frame, MACRO_SCHEMA)
    storage.write_delta(
        "silver/macro_observations",
        pa.Table.from_pandas(macro_frame, preserve_index=False),
    )

    energy_frame = pd.DataFrame(energy) if energy else _empty_energy_frame()
    if not energy_frame.empty:
        validate_frame(energy_frame, ENERGY_SCHEMA)
    energy_frame = _keep_previous_if_empty(storage, "energy_observations", energy_frame)
    storage.write_delta(
        "silver/energy_observations",
        pa.Table.from_pandas(energy_frame, preserve_index=False),
    )

    meps, votes, member_votes = _ep_tables(records)
    mep_frame = pd.DataFrame(meps) if meps else _empty_typed_frame(MEP_COLUMNS)
    vote_frame = pd.DataFrame(votes) if votes else _empty_typed_frame(VOTE_COLUMNS)
    member_frame = (
        pd.DataFrame(member_votes) if member_votes else _empty_typed_frame(MEMBER_VOTE_COLUMNS)
    )
    if not mep_frame.empty:
        validate_frame(mep_frame, MEP_SCHEMA)
    if not vote_frame.empty:
        validate_frame(vote_frame, VOTE_SCHEMA)
    if not member_frame.empty:
        validate_frame(member_frame, MEMBER_VOTE_SCHEMA)
    mep_frame = _keep_previous_if_empty(storage, "parliament_meps", mep_frame)
    storage.write_delta(
        "silver/parliament_meps",
        pa.Table.from_pandas(mep_frame, preserve_index=False),
    )
    vote_frame = _keep_previous_if_empty(storage, "parliament_votes", vote_frame)
    storage.write_delta(
        "silver/parliament_votes",
        pa.Table.from_pandas(vote_frame, preserve_index=False),
    )
    member_frame = _keep_previous_if_empty(storage, "parliament_member_votes", member_frame)
    storage.write_delta(
        "silver/parliament_member_votes",
        pa.Table.from_pandas(member_frame, preserve_index=False),
    )

    ted_frame = pd.DataFrame(ted) if ted else _empty_typed_frame(TED_COLUMNS)
    lobby_frame = pd.DataFrame(lobby) if lobby else _empty_typed_frame(LOBBY_COLUMNS)
    sanctions_frame = (
        pd.DataFrame(sanctions) if sanctions else _empty_typed_frame(SANCTIONS_COLUMNS)
    )
    if not ted_frame.empty:
        validate_frame(ted_frame, TED_SCHEMA)
    if not lobby_frame.empty:
        validate_frame(lobby_frame, LOBBY_SCHEMA)
    if not sanctions_frame.empty:
        validate_frame(sanctions_frame, SANCTIONS_SCHEMA)
    ted_frame = _keep_previous_if_empty(storage, "ted_notices", ted_frame)
    storage.write_delta(
        "silver/ted_notices",
        pa.Table.from_pandas(ted_frame, preserve_index=False),
    )
    lobby_frame = _keep_previous_if_empty(storage, "lobby_organisations", lobby_frame)
    storage.write_delta(
        "silver/lobby_organisations",
        pa.Table.from_pandas(lobby_frame, preserve_index=False),
    )
    sanctions_frame = _keep_previous_if_empty(storage, "sanctions_entities", sanctions_frame)
    storage.write_delta(
        "silver/sanctions_entities",
        pa.Table.from_pandas(sanctions_frame, preserve_index=False),
    )
    return {
        "macro_observations": len(macro_frame),
        "parliament_meps": len(mep_frame),
        "parliament_votes": len(vote_frame),
        "parliament_member_votes": len(member_frame),
        "energy_observations": len(energy_frame),
        "ted_notices": len(ted_frame),
        "lobby_organisations": len(lobby_frame),
        "sanctions_entities": len(sanctions_frame),
    }
