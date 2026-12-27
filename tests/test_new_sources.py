from __future__ import annotations

from pathlib import Path

from eu_data_platform.ingest.sanctions import (
    parse_fsf_csv,
    parse_opensanctions_csv,
    parse_sanctions_map_regime,
)
from eu_data_platform.ingest.ted import parse_ted_notice, parse_ted_payload
from eu_data_platform.ingest.transparency import parse_transparency_xml
from eu_data_platform.licenses.rules import attribution_for, commercial_eligible
from eu_data_platform.warehouse import gold_frame

RAW_TED_NOTICE = {
    "publication-number": "831828-2026",
    "publication-date": "2026-12-01+01:00",
    "buyer-country": ["DNK"],
    "buyer-name": {"dan": ["Region Nordjylland"]},
    "classification-cpv": ["33140000", "33141600"],
    "notice-title": {"dan": "Danmark – Medicinske forbrugsmaterialer – Stomiprodukter"},
    "estimated-value-lot": ["229120", "14710"],
    "estimated-value-cur-lot": ["DKK"],
    "notice-type": "cn-standard",
}


def test_parse_ted_notice_extracts_commercial_fields() -> None:
    row = parse_ted_notice(RAW_TED_NOTICE)
    assert row is not None
    assert row["notice_id"] == "831828-2026"
    assert row["publication_date"] == "2026-12-01"
    assert row["geo_iso2"] == "DK"
    assert row["buyer_name"] == "Region Nordjylland"
    assert row["cpv_code"] == "33140000"
    assert row["estimated_value"] == 243830.0
    assert row["currency"] == "DKK"
    assert row["is_danish"] is True


def test_parse_ted_payload_deduplicates() -> None:
    payload = {"notices": [RAW_TED_NOTICE, RAW_TED_NOTICE]}
    rows = parse_ted_payload(payload)
    assert len(rows) == 1


def test_parse_transparency_xml_reads_spend_fte_and_country() -> None:
    xml_text = (
        Path(__file__).resolve().parent / "fixtures" / "transparency" / "sample.xml"
    ).read_text(encoding="utf-8")
    payload = parse_transparency_xml(xml_text)
    assert payload["declared_count"] == 2
    by_id = {row["organisation_id"]: row for row in payload["results"]}
    di = by_id["333333333333-33"]
    assert di["name"] == "Dansk Industri"
    assert di["country_code"] == "DK"
    assert di["lobby_spend_eur"] == 1850000.0
    assert di["members_fte"] == 9.5
    assert di["ep_accredited_persons"] == 6
    anemone = by_id["448866528149-53"]
    assert anemone["lobby_spend_eur"] == 299999.5


def test_parse_sanctions_map_regime_members() -> None:
    payload = {
        "data": {
            "id": 36,
            "specification": "Ukraine",
            "programme": ["UKR"],
            "measures": {
                "data": [
                    {
                        "lists": {
                            "data": [
                                {
                                    "members": {
                                        "data": [
                                            {
                                                "data": {
                                                    "type": "P",
                                                    "FSD_ID": 1001,
                                                    "name": "Example Person UKR",
                                                    "creation_date": 1763251200,
                                                    "programme": "UKR",
                                                }
                                            },
                                            {
                                                "data": {
                                                    "type": "E",
                                                    "FSD_ID": 1002,
                                                    "name": "Example Entity UKR",
                                                    "creation_date": 1760227200,
                                                    "programme": "UKR",
                                                }
                                            },
                                        ]
                                    }
                                }
                            ]
                        }
                    }
                ]
            },
        }
    }
    rows = parse_sanctions_map_regime(payload)
    assert {row["entity_type"] for row in rows} == {"person", "entity"}
    assert rows[0]["programme"] == "UKR"


def test_parse_fsf_and_opensanctions_csv() -> None:
    fsf = (
        "Entity_LogicalId;NameAlias_WholeName;Entity_SubjectType;"
        "Entity_Regulation_Programme;Entity_Regulation_PublicationDate\n"
        "55;Jane Doe;person;UKR;2026-11-16\n"
    )
    rows = parse_fsf_csv(fsf)
    assert rows[0]["entity_id"] == "55"
    assert rows[0]["programme"] == "UKR"
    opensanctions = (
        "id,schema,name,aliases,birth_date,countries,addresses,identifiers,"
        "sanctions,phones,emails,program_ids,dataset,first_seen,last_seen,last_change\n"
        "NK-1,Person,Jane Doe,,,,,,UKR listing,,,EU-UKR,EU FSF,"
        "2026-11-16,2026-12-17,2026-12-15\n"
    )
    parsed = parse_opensanctions_csv(opensanctions)
    assert parsed[0]["entity_type"] == "person"
    assert parsed[0]["programme"] == "UKR"


def test_new_source_license_and_attribution() -> None:
    assert commercial_eligible("ted", "notices", "DK") is True
    assert "TED" in attribution_for("ted", "notices", "2026-12-21")
    assert "Transparency Register" in attribution_for(
        "transparency_register", "organisations", "2026-12-21"
    )
    assert "Sanctions" in attribution_for("eu_sanctions", "consolidated", "2026-12-21")


def test_new_gold_marts_from_fixture_pipeline(platform: Path) -> None:
    tenders = gold_frame("ted_dk_eu_tenders")
    assert not tenders.empty
    assert tenders["is_danish"].any()
    assert bool(tenders["_is_commercial_eligible"].all())
    summary = gold_frame("ted_procurement_summary")
    assert not summary.empty
    lobby = gold_frame("eu_lobby_register_summary")
    assert (lobby["country_code"] == "DK").any()
    assert lobby["lobby_spend_eur"].max() > 0
    sanctions = gold_frame("eu_sanctions_summary")
    assert not sanctions.empty
    assert set(sanctions["programme"]) >= {"UKR", "BLR"}
    signals = gold_frame("news_signals")
    types = set(signals["signal_type"])
    assert "ted_dk_tender" in types
    assert "lobby_top_spender" in types
    assert "sanctions_regime" in types
