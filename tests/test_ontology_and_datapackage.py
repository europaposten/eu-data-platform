from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from eu_data_platform.api.main import app
from eu_data_platform.config import load_settings
from eu_data_platform.export.catalog import local_manifest_path
from eu_data_platform.export.datapackage import local_datapackage_path
from eu_data_platform.export.ontology import local_ontology_path
from eu_data_platform.ontology.names import normalize_org_name, org_id_for
from eu_data_platform.pipeline import publish_gold_exports
from eu_data_platform.warehouse import GOLD_TABLES, gold_frame


def test_normalize_org_name_strips_legal_suffixes_without_fuzzy_merge() -> None:
    assert normalize_org_name("Nordic Fixture Holdings ApS") == "nordic fixture holdings"
    assert normalize_org_name("Nordic Fixture Holdings Ltd") == "nordic fixture holdings"
    assert normalize_org_name("Dansk Industri") == "dansk industri"
    assert normalize_org_name("Google") != normalize_org_name("Alphabet")
    assert org_id_for("Nordic Fixture Holdings", "DK") == org_id_for(
        "Nordic Fixture Holdings ApS", "dk"
    )


def test_dim_country_maps_code_systems(platform: Path) -> None:
    countries = gold_frame("dim_country")
    denmark = countries[countries["iso2"] == "DK"].iloc[0]
    greece = countries[countries["iso2"] == "GR"].iloc[0]
    assert denmark["iso3"] == "DNK"
    assert denmark["eurostat_geo"] == "DK"
    assert denmark["nuts0"] == "DK"
    assert "10YDK-1--------W" in str(denmark["entsoe_eic_codes"])
    assert greece["eurostat_geo"] == "EL"
    assert greece["nuts0"] == "EL"
    assert bool(countries["_license_id"].notna().all())
    assert bool(countries["_source_attribution"].notna().all())


def test_dim_organization_matches_fixture_overlap_without_overmerge(platform: Path) -> None:
    orgs = gold_frame("dim_organization")
    matched = orgs[orgs["normalized_name"] == "nordic fixture holdings"]
    assert len(matched) == 1
    row = matched.iloc[0]
    assert int(row["source_count"]) == 3
    assert float(row["match_confidence"]) >= 0.80
    assert "transparency_register" in str(row["source_ids"])
    assert "ted" in str(row["source_ids"])
    assert "eu_sanctions" in str(row["source_ids"])
    google = orgs[orgs["normalized_name"] == "google"]
    alphabetish = orgs[orgs["normalized_name"].str.contains("example entity", na=False)]
    assert len(google) == 1
    assert alphabetish.empty or "google" not in set(alphabetish["normalized_name"])
    bridge = gold_frame("bridge_org_signals")
    linked = bridge[bridge["org_id"] == row["org_id"]]
    assert set(linked["signal_type"]) == {"lobby_spend", "ted_tender", "sanctions_listing"}


def test_every_gold_mart_has_license_and_attribution(platform: Path) -> None:
    for name in GOLD_TABLES:
        frame = gold_frame(name)
        assert not frame.empty, name
        assert "_license_id" in frame.columns, name
        assert "_source_attribution" in frame.columns, name
        assert bool(frame["_license_id"].fillna("").astype(str).str.len().gt(0).all()), name
        assert bool(frame["_source_attribution"].fillna("").astype(str).str.len().gt(0).all()), name


def test_ontology_and_datapackage_artifacts(platform: Path) -> None:
    settings = load_settings()
    manifest = json.loads(local_manifest_path(settings).read_text(encoding="utf-8"))
    ontology = json.loads(local_ontology_path(settings).read_text(encoding="utf-8"))
    package = json.loads(local_datapackage_path(settings).read_text(encoding="utf-8"))
    lake = Path(settings.lake_uri)
    assert (lake / "catalog" / "ontology.json").exists()
    assert (lake / "catalog" / "datapackage.json").exists()
    assert manifest["ontology"]["endpoint"] == "/v1/ontology"
    assert manifest["datapackage"]["endpoint"] == "/v1/datapackage.json"
    assert ontology["entities"][0]["name"] == "dim_country"
    assert ontology["match_policy"]["fuzzy_matching"] is False
    resource_names = {resource["name"] for resource in package["resources"]}
    assert set(GOLD_TABLES) == resource_names
    energy = next(
        resource for resource in package["resources"] if resource["name"] == "eu_energy_flows"
    )
    assert energy["_license_id"]
    assert energy["_source_attribution"]
    assert any(item["document_type"] == "A44" for item in energy["non_commercial_exclusions"])
    client = TestClient(app)
    ontology_response = client.get("/v1/ontology")
    package_response = client.get("/v1/datapackage.json")
    country_response = client.get("/v1/marts/dim_country", params={"geo": "DK", "limit": 5})
    assert ontology_response.status_code == 200
    assert package_response.status_code == 200
    assert country_response.status_code == 200
    assert country_response.json()["rows"][0]["iso2"] == "DK"


def test_publish_gold_exports_rewrites_ontology_and_datapackage(platform: Path) -> None:
    settings = load_settings()
    lake = Path(settings.lake_uri)
    artifacts = [
        local_ontology_path(settings),
        local_datapackage_path(settings),
        lake / "catalog" / "ontology.json",
        lake / "catalog" / "datapackage.json",
    ]
    for path in artifacts:
        path.unlink(missing_ok=True)
        assert not path.exists()
    published = publish_gold_exports(settings)
    assert published["ontology"]["lake"]
    assert published["datapackage"]["lake"]
    for path in artifacts:
        assert path.exists(), path
    ontology = json.loads((lake / "catalog" / "ontology.json").read_text(encoding="utf-8"))
    package = json.loads((lake / "catalog" / "datapackage.json").read_text(encoding="utf-8"))
    assert ontology["entities"][0]["name"] == "dim_country"
    assert {resource["name"] for resource in package["resources"]} == set(GOLD_TABLES)


def test_dagster_static_exports_publishes_ontology_and_datapackage() -> None:
    source = Path(__file__).resolve().parents[1] / "dagster_app" / "assets" / "gold.py"
    text = source.read_text(encoding="utf-8")
    assert "publish_gold_exports" in text
