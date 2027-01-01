from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from eu_data_platform.api.auth import bootstrap, reset_rate_limits
from eu_data_platform.api.keys import (
    create_key,
    find_by_raw_key,
    hash_key,
    list_keys,
    registry_contains_raw_key,
    revoke_key,
)
from eu_data_platform.api.main import app
from eu_data_platform.cli import main as cli_main
from eu_data_platform.sharing.profile import generate_share_profile


def test_api_key_create_hash_and_revoke(platform: Path) -> None:
    record, raw = create_key("nordic-media", "pro")
    assert raw.startswith("eudp_")
    assert record.key_hash == hash_key(raw, record.salt)
    assert record.salt
    assert registry_contains_raw_key(raw) is False
    listed = list_keys()
    match = next(item for item in listed if item["key_id"] == record.key_id)
    assert match["customer"] == "nordic-media"
    assert match["tier"] == "pro"
    assert "api_key" not in match
    found = find_by_raw_key(raw)
    assert found is not None
    assert found.key_id == record.key_id
    revoked = revoke_key(record.key_id)
    assert revoked.active is False
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    denied = client.get("/v1/catalog", headers={"X-API-Key": raw})
    assert denied.status_code == 403


def test_auth_rejects_missing_invalid_and_accepts_bearer(platform: Path) -> None:
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    open_catalog = client.get("/v1/catalog")
    assert open_catalog.status_code == 200
    assert open_catalog.headers["X-Data-License"]
    assert client.get("/v1/catalog", headers={"X-API-Key": "wrong"}).status_code == 401
    bearer = client.get("/v1/catalog", headers={"Authorization": "Bearer test-key"})
    assert bearer.status_code == 200
    header = client.get("/v1/catalog", headers={"X-API-Key": "test-key"})
    assert header.status_code == 200
    assert header.headers["X-RateLimit-Limit"]
    assert header.headers["X-RateLimit-Remaining"]
    assert header.headers["X-Data-License"]
    assert header.headers["X-Flow-Down-Required"] in {"true", "false"}


def test_rate_limit_returns_429_with_headers(platform: Path, monkeypatch) -> None:
    reset_rate_limits()
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    bootstrap()
    client = TestClient(app)
    headers = {"X-API-Key": "test-key"}
    assert client.get("/v1/catalog", headers=headers).status_code == 200
    assert client.get("/v1/catalog", headers=headers).status_code == 200
    limited = client.get("/v1/catalog", headers=headers)
    assert limited.status_code == 429
    assert limited.headers["X-RateLimit-Limit"] == "2"
    assert limited.headers["X-RateLimit-Remaining"] == "0"


def test_catalog_lists_gold_marts(platform: Path) -> None:
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    response = client.get("/v1/catalog")
    assert response.status_code == 200
    payload = response.json()
    names = {item["mart"] for item in payload["marts"]}
    assert names == {
        "eu_macro_panel",
        "eu_parliament_votes",
        "eu_energy_flows",
        "ted_dk_eu_tenders",
        "ted_procurement_summary",
        "eu_lobby_register_summary",
        "eu_sanctions_summary",
        "eu_tobacco_measures",
        "eu_indonesia_agreements",
        "eu_indonesia_tariff_lines",
        "news_signals",
        "dim_country",
        "dim_organization",
        "bridge_org_signals",
    }
    macro = next(item for item in payload["marts"] if item["mart"] == "eu_macro_panel")
    assert macro["description"]
    assert "oecd" in macro["source"]
    assert macro["license"]
    assert macro["flow_down_required"] is True
    assert macro["row_count"] > 0
    assert macro["freshness"]
    assert "geo" in macro["filters"]
    source_ids = {item["source_id"] for item in payload["sources"]}
    assert {
        "eurostat",
        "ecb",
        "dst",
        "ep_opendata",
        "eea",
        "oecd",
        "entsoe",
        "ted",
        "transparency_register",
        "eu_sanctions",
    } <= source_ids


def test_mart_json_csv_and_license_headers(platform: Path) -> None:
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    json_response = client.get(
        "/v1/marts/eu_macro_panel",
        params={"country": "DK", "limit": 5, "format": "json"},
    )
    assert json_response.status_code == 200
    body = json_response.json()
    assert body["mart"] == "eu_macro_panel"
    assert body["rows"]
    assert body["meta"]["open_access"] is True
    assert all(row["geo_code"] == "DK" or row.get("geo_iso2") == "DK" for row in body["rows"])
    assert json_response.headers["X-Data-License"]
    assert json_response.headers["X-Flow-Down-Required"] in {"true", "false"}

    csv_response = client.get(
        "/v1/marts/eu_macro_panel",
        params={"geo": "DK", "limit": 5, "format": "csv"},
    )
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    assert "geo_code" in csv_response.text
    assert csv_response.headers["X-Data-License"]
    assert csv_response.headers["X-Flow-Down-Required"] in {"true", "false"}

    oecd = client.get(
        "/v1/marts/eu_macro_panel",
        params={"limit": 1000, "format": "json"},
    )
    sources = {row["source_id"] for row in oecd.json()["rows"]}
    if "oecd" in sources:
        assert oecd.headers["X-Flow-Down-Required"] == "true"


def test_signals_latest_and_openapi(platform: Path) -> None:
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    latest = client.get("/v1/signals/latest")
    assert latest.status_code == 200
    payload = latest.json()
    assert payload["signals"]
    assert payload["summary"]["da"]
    assert payload["summary"]["en"]
    assert payload["signals"][0]["headline_da"]
    assert payload["signals"][0]["headline_en"]
    docs = client.get("/docs")
    assert docs.status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    assert "/health" in paths
    assert "/v1/catalog" in paths
    assert "/v1/marts/{mart_name}" in paths
    assert "/v1/signals/latest" in paths


def test_delta_sharing_profile_generation(tmp_path: Path, platform: Path) -> None:
    profile = generate_share_profile(
        customer="enterprise-demo",
        endpoint="https://sharing.example.dk/delta-sharing",
        bearer_token="share-token-demo",
    )
    assert profile["shareCredentialsVersion"] == 1
    assert profile["endpoint"].startswith("https://")
    assert profile["bearerToken"] == "share-token-demo"
    assert "eu_data_gold.gold.eu_macro_panel" in profile["tables"]
    out = tmp_path / "enterprise-demo.share"
    cli_main(
        [
            "sharing",
            "generate-profile",
            "--customer",
            "enterprise-demo",
            "--endpoint",
            "https://sharing.example.dk/delta-sharing",
            "--out",
            str(out),
        ]
    )
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["shareCredentialsVersion"] == 1
    assert written["bearerToken"]
    assert written["customer"] == "enterprise-demo"


def test_cli_keys_create_list_revoke(platform: Path, capsys) -> None:
    cli_main(["keys", "create", "--customer", "think-tank", "--tier", "enterprise"])
    created = json.loads(capsys.readouterr().out)
    assert created["customer"] == "think-tank"
    assert created["tier"] == "enterprise"
    assert created["api_key"]
    cli_main(["keys", "list"])
    listed = json.loads(capsys.readouterr().out)
    assert any(item["key_id"] == created["key_id"] for item in listed["keys"])
    dumped = json.dumps(listed)
    assert created["api_key"] not in dumped
    cli_main(["keys", "revoke", created["key_id"]])
    revoked = json.loads(capsys.readouterr().out)
    assert revoked["active"] is False
