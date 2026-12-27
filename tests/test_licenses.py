from eu_data_platform.licenses.rules import attribution_for, commercial_eligible, load_registry


def test_eurostat_blocks_third_countries() -> None:
    assert commercial_eligible("eurostat", "prc_hicp_minr", "DK") is True
    assert commercial_eligible("eurostat", "prc_hicp_minr", "EU27_2020") is True
    assert commercial_eligible("eurostat", "prc_hicp_minr", "NO") is True
    assert commercial_eligible("eurostat", "prc_hicp_minr", "US") is False
    assert commercial_eligible("eurostat", "prc_hicp_minr", "CN") is False
    assert commercial_eligible("eurostat", "prc_hicp_minr", "JP") is False


def test_eurostat_trade_exclusions() -> None:
    assert commercial_eligible("eurostat", "ext_st_sitc", "CH", classification="SITC") is False
    assert commercial_eligible("eurostat", "ext_st_sitc", "LI", classification="SITC") is False
    assert (
        commercial_eligible(
            "eurostat", "ext_st_sitc", "AT", classification="SITC", cn_digits=8
        )
        is False
    )
    assert (
        commercial_eligible(
            "eurostat", "ext_st_sitc", "AT", classification="SITC", cn_digits=2
        )
        is True
    )
    assert commercial_eligible("eurostat", "prc_hicp_minr", "CH") is True


def test_attribution_contracts() -> None:
    eurostat = attribution_for("eurostat", "prc_hicp_minr", "2026-12-20")
    assert "DOI: 10.2908/prc_hicp_minr" in eurostat
    assert "accessed 2026-12-20" in eurostat
    assert attribution_for("ecb", "EXR.D.DKK.EUR.SP00.A", "2026-12-20") == "Source: ECB statistics."
    assert attribution_for("dst", "PRIS9", "2026-12-20") == "StatBank.dk/PRIS9"


def test_howtheyvote_is_not_a_commercial_source() -> None:
    registry = load_registry()
    assert "howtheyvote" not in registry["sources"]
    assert "ep_opendata" in registry["sources"]
    forbidden = registry["sources"]["ep_opendata"]["forbidden_sources"]
    assert "howtheyvote.eu" in forbidden
    assert "eea" in registry["sources"]
    assert "oecd" in registry["sources"]
    assert "entsoe" in registry["sources"]
    assert "ted" in registry["sources"]
    assert "transparency_register" in registry["sources"]
    assert "eu_sanctions" in registry["sources"]
    assert commercial_eligible("ted", "notices", "DK") is True
    assert commercial_eligible("transparency_register", "organisations", "DK") is True
    assert commercial_eligible("eu_sanctions", "consolidated", "EU") is True
