"""Pydantic contracts and Pandera schemas for Silver tables."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import pandera.pandas as pa
from pydantic import BaseModel, Field


class MacroObservation(BaseModel):
    series_id: str
    source_id: str
    dataset_code: str
    indicator: str
    geo_code: str
    geo_iso2: str
    nuts_code: str | None = None
    period: str
    period_start: date
    period_end: date
    frequency: str
    unit_code: str
    currency: str | None = None
    seasonal_adj: str | None = None
    obs_value: float
    obs_value_derived: float | None = None
    derived_method: str | None = None
    previous_obs_value: float | None = None
    classification: str | None = None
    cn_digits: int | None = None
    country_code: str | None = None
    central_bank: str | None = None
    rate_type: str | None = None
    value_pct: float | None = None
    source_url: str | None = None
    valid_from: str | None = None
    retrieved_at: str | None = None
    source_id_meta: str = Field(alias="_source_id")
    dataset_code_meta: str = Field(alias="_dataset_code")
    ingested_at: datetime = Field(alias="_ingested_at")
    source_attribution: str = Field(alias="_source_attribution")
    license_id: str = Field(alias="_license_id")
    is_commercial_eligible: bool = Field(alias="_is_commercial_eligible")
    access_date: date = Field(alias="_access_date")
    doi: str | None = Field(default=None, alias="_doi")
    flow_down_required: bool = Field(default=False, alias="_flow_down_required")

    model_config = {"populate_by_name": True}


class EnergyObservation(BaseModel):
    series_id: str
    source_id: str
    dataset_code: str
    indicator: str
    article: str
    document_type: str
    geo_code: str
    geo_iso2: str
    in_domain: str | None = None
    out_domain: str | None = None
    interconnector: str | None = None
    period: str
    period_start: date
    period_end: date
    frequency: str
    unit_code: str
    obs_value: float
    data_item: int | None = None
    source_id_meta: str = Field(alias="_source_id")
    dataset_code_meta: str = Field(alias="_dataset_code")
    ingested_at: datetime = Field(alias="_ingested_at")
    source_attribution: str = Field(alias="_source_attribution")
    license_id: str = Field(alias="_license_id")
    is_commercial_eligible: bool = Field(alias="_is_commercial_eligible")
    access_date: date = Field(alias="_access_date")

    model_config = {"populate_by_name": True}


MACRO_SCHEMA = pa.DataFrameSchema(
    {
        "series_id": pa.Column(str, nullable=False),
        "source_id": pa.Column(str, nullable=False),
        "dataset_code": pa.Column(str, nullable=False),
        "indicator": pa.Column(str, nullable=False),
        "geo_code": pa.Column(str, nullable=False),
        "geo_iso2": pa.Column(str, nullable=False),
        "period": pa.Column(str, nullable=False),
        "frequency": pa.Column(str, pa.Check.isin(["D", "M", "Q", "S", "A"]), nullable=False),
        "obs_value": pa.Column(float, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
        "_flow_down_required": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

ENERGY_SCHEMA = pa.DataFrameSchema(
    {
        "series_id": pa.Column(str, nullable=False),
        "source_id": pa.Column(str, nullable=False),
        "dataset_code": pa.Column(str, nullable=False),
        "indicator": pa.Column(str, nullable=False),
        "article": pa.Column(str, nullable=False),
        "geo_code": pa.Column(str, nullable=False),
        "period": pa.Column(str, nullable=False),
        "obs_value": pa.Column(float, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

MEP_SCHEMA = pa.DataFrameSchema(
    {
        "mep_id": pa.Column(str, nullable=False),
        "full_name": pa.Column(str, nullable=False),
        "country_code": pa.Column(str, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

VOTE_SCHEMA = pa.DataFrameSchema(
    {
        "vote_id": pa.Column(str, nullable=False),
        "sitting_id": pa.Column(str, nullable=False),
        "vote_date": pa.Column(str, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

TED_SCHEMA = pa.DataFrameSchema(
    {
        "notice_id": pa.Column(str, nullable=False),
        "publication_date": pa.Column(str, nullable=False),
        "buyer_country": pa.Column(str, nullable=False),
        "title": pa.Column(str, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

LOBBY_SCHEMA = pa.DataFrameSchema(
    {
        "organisation_id": pa.Column(str, nullable=False),
        "name": pa.Column(str, nullable=False),
        "country_code": pa.Column(str, nullable=False),
        "category": pa.Column(str, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

SANCTIONS_SCHEMA = pa.DataFrameSchema(
    {
        "entity_id": pa.Column(str, nullable=False),
        "name": pa.Column(str, nullable=False),
        "entity_type": pa.Column(str, nullable=False),
        "programme": pa.Column(str, nullable=False),
        "_source_attribution": pa.Column(str, nullable=False),
        "_license_id": pa.Column(str, nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)

MEMBER_VOTE_SCHEMA = pa.DataFrameSchema(
    {
        "vote_id": pa.Column(str, nullable=False),
        "mep_id": pa.Column(str, nullable=False),
        "position": pa.Column(str, pa.Check.isin(["FOR", "AGAINST", "ABSTAIN"]), nullable=False),
        "_is_commercial_eligible": pa.Column(bool, nullable=False),
    },
    coerce=True,
    strict=False,
)


def validate_frame(frame: pd.DataFrame, schema: pa.DataFrameSchema) -> pd.DataFrame:
    return schema.validate(frame, lazy=True)
