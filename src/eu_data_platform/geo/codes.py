"""ISO-3166 and Eurostat geography helpers."""

from __future__ import annotations

EU27 = {
    "AT",
    "BE",
    "BG",
    "HR",
    "CY",
    "CZ",
    "DK",
    "EE",
    "FI",
    "FR",
    "DE",
    "EL",
    "GR",
    "HU",
    "IE",
    "IT",
    "LV",
    "LT",
    "LU",
    "MT",
    "NL",
    "PL",
    "PT",
    "RO",
    "SK",
    "SI",
    "ES",
    "SE",
}

EFTA = {"IS", "LI", "NO", "CH"}

CANDIDATES = {"AL", "BA", "GE", "MD", "ME", "MK", "RS", "TR", "UA", "XK"}

AGGREGATES = {
    "EU",
    "EU27_2020",
    "EU27_2007",
    "EU28",
    "EA",
    "EA19",
    "EA20",
    "EA21",
    "EU27",
}

# Source codes that may appear in commercial Eurostat tables.
COMMERCIAL_SOURCE_GEO = EU27 | EFTA | CANDIDATES | AGGREGATES

ISO_FROM_SOURCE = {
    "EL": "GR",
    "UK": "GB",
}

ISO3_TO_ISO2 = {
    "AUT": "AT",
    "BEL": "BE",
    "BGR": "BG",
    "HRV": "HR",
    "CYP": "CY",
    "CZE": "CZ",
    "DNK": "DK",
    "EST": "EE",
    "FIN": "FI",
    "FRA": "FR",
    "DEU": "DE",
    "GRC": "GR",
    "HUN": "HU",
    "IRL": "IE",
    "ITA": "IT",
    "LVA": "LV",
    "LTU": "LT",
    "LUX": "LU",
    "MLT": "MT",
    "NLD": "NL",
    "POL": "PL",
    "PRT": "PT",
    "ROU": "RO",
    "SVK": "SK",
    "SVN": "SI",
    "ESP": "ES",
    "SWE": "SE",
    "ISL": "IS",
    "LIE": "LI",
    "NOR": "NO",
    "CHE": "CH",
    "GBR": "GB",
    "USA": "US",
    "CHN": "CN",
    "JPN": "JP",
    "TUR": "TR",
    "UKR": "UA",
    "MDA": "MD",
}

OECD_AGGREGATES = {
    "OECD": "OECD",
    "EU27_2020": "EU27_2020",
    "EU27": "EU27_2020",
    "EA20": "EA20",
    "EA19": "EA19",
    "G20": "G20",
}

# ENTSO-E EIC area codes used by the CC BY 4.0 live queries.
ENTSOE_EIC_TO_GEO = {
    "10YDK-1--------W": "DK",
    "10YDK-2--------M": "DK",
    "10Y1001A1001A65H": "DK",
    "10YDE-VE-------2": "DE",
    "10Y1001A1001A83F": "DE",
    "10Y1001A1001A82H": "DE",
    "10YNL----------L": "NL",
    "10YBE----------2": "BE",
    "10YFR-RTE------C": "FR",
    "10YGB----------A": "GB",
    "10YNO-2--------T": "NO",
    "10YSE-1--------K": "SE",
    "10Y1001A1001A46L": "SE",
    "10Y1001A1001A47J": "SE",
    "10Y1001A1001A990": "MD",
    "10YTR-TEIAS----W": "TR",
    "10YUA-WEPS-----0": "UA",
    "10Y1001C--00003F": "UA",
}

NUTS_COUNTRY = {
    "DK": "DK",
    "DE": "DE",
    "FR": "FR",
    "GR": "EL",
}


def geo_iso2(source_geo: str) -> str:
    code = (source_geo or "").strip().upper()
    if code in AGGREGATES or code in {"EA", "U2"}:
        return code
    if code in OECD_AGGREGATES:
        return OECD_AGGREGATES[code]
    if code in ISO3_TO_ISO2:
        return ISO3_TO_ISO2[code]
    if code in ENTSOE_EIC_TO_GEO:
        return ENTSOE_EIC_TO_GEO[code]
    return ISO_FROM_SOURCE.get(code, code)


def is_commercial_geo(source_geo: str) -> bool:
    code = (source_geo or "").strip().upper()
    if code in {"U2"}:
        return True
    iso = geo_iso2(code)
    return code in COMMERCIAL_SOURCE_GEO or iso in COMMERCIAL_SOURCE_GEO


def nuts_code_for(source_geo: str) -> str | None:
    """Country-level NUTS code. Regional NUTS arrives with later sources."""
    iso = geo_iso2(source_geo)
    if iso in {"GR"}:
        return "EL"
    if len(iso) == 2 and iso not in AGGREGATES:
        return iso
    return None
