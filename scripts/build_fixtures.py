"""Write deterministic offline fixtures that mirror the live API shapes."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"

EU_MEMBERS = ["DK", "DE", "FR", "IT", "ES", "PL", "SE"]
BLOCKED = ["US", "CN", "JP"]
MONTHS = [
    "2025-10",
    "2025-11",
    "2025-12",
    "2026-01",
    "2026-02",
    "2026-03",
    "2026-04",
    "2026-05",
    "2026-06",
    "2026-07",
    "2026-08",
    "2026-09",
    "2026-10",
    "2026-11",
]


def jsonstat(dim_ids: list[str], categories: dict[str, list[str]], values: dict[tuple[str, ...], float], extra: dict | None = None) -> dict:
    sizes = [len(categories[dim]) for dim in dim_ids]
    index = {dim: {code: i for i, code in enumerate(categories[dim])} for dim in dim_ids}
    flat: dict[str, float] = {}
    for coords, value in values.items():
        position = 0
        for dim, code, size in zip(dim_ids, coords, sizes, strict=True):
            position = position * size + index[dim][code]
        flat[str(position)] = value
    payload = {
        "version": "2.0",
        "class": "dataset",
        "id": dim_ids,
        "size": sizes,
        "dimension": {
            dim: {
                "label": dim,
                "category": {
                    "index": index[dim],
                    "label": {code: code for code in categories[dim]},
                },
            }
            for dim in dim_ids
        },
        "value": flat,
        "extension": extra or {},
    }
    return payload


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def hicp() -> dict:
    geos = EU_MEMBERS + ["EU27_2020"] + BLOCKED + ["NO", "CH"]
    values = {}
    for geo in geos:
        for i, month in enumerate(MONTHS):
            base = {
                "DK": 2.0,
                "DE": 2.2,
                "FR": 1.8,
                "IT": 1.9,
                "ES": 2.4,
                "PL": 3.1,
                "SE": 1.6,
                "EU27_2020": 2.3,
                "US": 3.0,
                "CN": 0.7,
                "JP": 2.8,
                "NO": 2.5,
                "CH": 0.6,
            }[geo]
            # Stable history, then a Danish spike that is both an EU high and a 2-sigma break.
            value = base + (0.05 * (i % 3))
            if geo == "DK" and month == "2026-11":
                value = 6.8
            values[(geo, month)] = round(value, 2)
    return jsonstat(
        ["geo", "time"],
        {"geo": geos, "time": MONTHS},
        values,
        {"id": "PRC_HICP_MINR"},
    )


def unemployment() -> dict:
    geos = EU_MEMBERS + ["EU27_2020"] + BLOCKED
    values = {}
    for geo in geos:
        for i, month in enumerate(MONTHS):
            base = {"DK": 2.4, "DE": 3.5, "FR": 7.4, "IT": 6.2, "ES": 11.0, "PL": 3.0, "SE": 8.1, "EU27_2020": 5.9, "US": 4.1, "CN": 5.0, "JP": 2.6}[geo]
            values[(geo, month)] = round(base + 0.02 * (i % 2), 2)
    # Denmark is the EU low in the latest month.
    values[("DK", "2026-11")] = 2.1
    return jsonstat(["geo", "time"], {"geo": geos, "time": MONTHS}, values)


def annual(indicator_geos: list[str], years: list[str], fn, revisions: dict | None = None) -> dict:
    values = {(geo, year): fn(geo, year) for geo in indicator_geos for year in years}
    extra = {"revisions": revisions} if revisions else {}
    return jsonstat(["geo", "time"], {"geo": indicator_geos, "time": years}, values, extra)


def quarterly() -> dict:
    geos = EU_MEMBERS + ["EU27_2020", "US"]
    periods = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4"]
    values = {}
    for geo in geos:
        for period in periods:
            values[(geo, period)] = 0.4
    values[("DK", "2025-Q4")] = 2.6
    return jsonstat(["geo", "time"], {"geo": geos, "time": periods}, values)


def electricity() -> dict:
    geos = ["DK", "DE", "EU27_2020", "US"]
    periods = ["2024-S2", "2025-S1", "2025-S2"]
    values = {(geo, period): 0.25 for geo in geos for period in periods}
    values[("DK", "2025-S2")] = 0.31
    return jsonstat(["geo", "time"], {"geo": geos, "time": periods}, values)


def trade() -> dict:
    # geo, n_cn, time
    rows = {
        ("DK", "CN2", "2024"): 100.0,
        ("DE", "CN2", "2024"): 200.0,
        ("CH", "CN2", "2024"): 50.0,
        ("LI", "CN2", "2024"): 10.0,
        ("AT", "CN2", "2024"): 80.0,
        ("AT", "CN8", "2024"): 12.0,
        ("US", "CN2", "2024"): 300.0,
    }
    geos = ["DK", "DE", "CH", "LI", "AT", "US"]
    return jsonstat(
        ["geo", "n_cn", "time"],
        {"geo": geos, "n_cn": ["CN2", "CN8"], "time": ["2024"]},
        rows,
    )


def oecd_sdmx(
    series_key_dims: list[tuple[str, str]],
    observations: list[tuple[str, float]],
    extra_series: list[tuple[list[tuple[str, str]], list[tuple[str, float]]]] | None = None,
) -> dict:
    series_dims = []
    dim_values: dict[str, list[str]] = {}
    for dim, _code in series_key_dims:
        dim_values.setdefault(dim, [])
    all_series = [(series_key_dims, observations)] + (extra_series or [])
    for dims, _obs in all_series:
        for dim, code in dims:
            if code not in dim_values[dim]:
                dim_values[dim].append(code)
    for dim, _code in series_key_dims:
        series_dims.append(
            {"id": dim, "values": [{"id": code, "name": code} for code in dim_values[dim]]}
        )
    index = {dim["id"]: {item["id"]: i for i, item in enumerate(dim["values"])} for dim in series_dims}
    periods = []
    for _dims, obs in all_series:
        for period, _value in obs:
            if period not in periods:
                periods.append(period)
    series_payload = {}
    for dims, obs in all_series:
        key = ":".join(str(index[dim][code]) for dim, code in dims)
        series_payload[key] = {
            "observations": {
                str(periods.index(period)): [value] for period, value in obs
            }
        }
    return {
        "meta": {"id": "fixture", "sender": {"id": "OECD"}},
        "data": {
            "dataSets": [{"series": series_payload}],
            "structure": {
                "dimensions": {
                    "series": series_dims,
                    "observation": [
                        {"id": "TIME_PERIOD", "values": [{"id": period} for period in periods]}
                    ],
                }
            },
        },
    }


def sdmx(series_key_dims: list[tuple[str, str]], observations: list[tuple[str, float]]) -> dict:
    return {
        "header": {"id": "fixture", "sender": {"id": "ECB"}},
        "dataSets": [
            {
                "series": {
                    ":".join("0" for _ in series_key_dims): {
                        "observations": {str(i): [value] for i, (_, value) in enumerate(observations)}
                    }
                }
            }
        ],
        "structure": {
            "dimensions": {
                "series": [
                    {"id": dim, "values": [{"id": code, "name": code}]} for dim, code in series_key_dims
                ],
                "observation": [
                    {
                        "id": "TIME_PERIOD",
                        "values": [{"id": period} for period, _ in observations],
                    }
                ],
            }
        },
    }


def dst(periods: list[str], values: list[float]) -> dict:
    return {
        "dataset": {
            "dimension": {
                "id": ["Tid"],
                "size": [len(periods)],
                "Tid": {
                    "label": "time",
                    "category": {
                        "index": {period: i for i, period in enumerate(periods)},
                        "label": {period: period for period in periods},
                    },
                },
            },
            "value": values,
            "source": "Statistics Denmark",
        }
    }


def main() -> None:
    write(FIXTURES / "eurostat" / "prc_hicp_minr.json", hicp())
    write(FIXTURES / "eurostat" / "une_rt_m.json", unemployment())
    geos = EU_MEMBERS + ["EU27_2020", "US", "CN", "JP", "NO"]
    write(
        FIXTURES / "eurostat" / "nama_10_gdp.json",
        annual(
            geos,
            ["2023", "2024", "2025"],
            lambda geo, year: 1.2 if geo != "DK" else (1.4 if year != "2025" else 1.9),
            revisions={"DK|2025": 1.2},
        ),
    )
    write(FIXTURES / "eurostat" / "namq_10_gdp.json", quarterly())
    write(FIXTURES / "eurostat" / "nrg_pc_204.json", electricity())
    write(
        FIXTURES / "eurostat" / "migr_asyappctza.json",
        annual(["DK", "DE", "EU27_2020", "US"], ["2023", "2024", "2025"], lambda geo, year: 1200.0 if geo == "DK" else 8000.0),
    )
    write(
        FIXTURES / "eurostat" / "demo_pjan.json",
        annual(["DK", "DE", "EU27_2020", "US"], ["2024", "2025", "2026"], lambda geo, year: 5900000.0 if geo == "DK" else 10000000.0),
    )
    write(FIXTURES / "eurostat" / "ext_st_sitc.json", trade())

    write(
        FIXTURES / "ecb" / "FM.D.U2.EUR.4F.KR.DFR.LEV.json",
        sdmx([("FREQ", "D"), ("REF_AREA", "U2")], [("2026-12-16", 2.5), ("2026-12-17", 2.5), ("2026-12-18", 2.5)]),
    )
    write(
        FIXTURES / "ecb" / "MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N.json",
        sdmx([("FREQ", "M"), ("REF_AREA", "U2")], [("2026-09", 3.70), ("2026-10", 3.71)]),
    )
    write(
        FIXTURES / "ecb" / "HICP.M.U2.N.000000.4D0.ANR.json",
        sdmx([("FREQ", "M"), ("REF_AREA", "U2")], [("2026-10", 2.1), ("2026-11", 2.2)]),
    )
    write(
        FIXTURES / "ecb" / "EXR.D.DKK.EUR.SP00.A.json",
        sdmx([("FREQ", "D"), ("CURRENCY", "DKK")], [("2026-12-17", 7.4751), ("2026-12-18", 7.4756)]),
    )
    write(
        FIXTURES / "ecb" / "EXR.D.USD.EUR.SP00.A.json",
        sdmx([("FREQ", "D"), ("CURRENCY", "USD")], [("2026-12-17", 1.0812), ("2026-12-18", 1.0820)]),
    )

    write(FIXTURES / "dst" / "PRIS9.json", dst(["2023", "2024", "2025"], [3.3, 1.4, 1.9]))
    write(FIXTURES / "dst" / "AULAAR.json", dst(["2023", "2024", "2025"], [2.8, 2.9, 2.6]))
    write(FIXTURES / "dst" / "NAN1.json", dst(["2023", "2024", "2025"], [0.6, 3.5, 2.1]))
    write(FIXTURES / "dst" / "FOLK1A.json", dst(["2025K4", "2026K1", "2026K2"], [5970000, 5980000, 5992734]))

    write(
        FIXTURES / "ep" / "meps.json",
        {
            "data": [
                {"identifier": "1001", "label": "Anne Danmark", "familyName": "Danmark", "givenName": "Anne", "api:country-of-representation": "DK", "api:political-group": "S&D"},
                {"identifier": "1002", "label": "Bo Danmark", "familyName": "Danmark", "givenName": "Bo", "api:country-of-representation": "DK", "api:political-group": "S&D"},
                {"identifier": "1003", "label": "Cia Danmark", "familyName": "Danmark", "givenName": "Cia", "api:country-of-representation": "DK", "api:political-group": "Renew"},
                {"identifier": "2001", "label": "Dana Germany", "familyName": "Germany", "givenName": "Dana", "api:country-of-representation": "DE", "api:political-group": "S&D"},
            ]
        },
    )
    write(
        FIXTURES / "ep" / "plenary_decisions.json",
        {
            "data": [
                {
                    "activity_id": "MTG-PL-2026-12-16-DEC-1",
                    "_sitting_id": "MTG-PL-2026-12-16",
                    "activity_date": "2026-12-16",
                    "activity_label": {"en": "Resolution on the energy union"},
                    "decision_method": "def/ep-decision-methods/VOTE_ELECTRONIC_ROLLCALL",
                    "decision_outcome": "def/ep-statuses/ADOPTED",
                    "had_voter_favor": ["person/1001", "person/1002", "person/2001"],
                    "had_voter_against": ["person/1003"],
                    "had_voter_abstention": [],
                    "number_of_votes_favor": 3,
                    "number_of_votes_against": 1,
                    "number_of_votes_abstention": 0,
                },
                {
                    "activity_id": "MTG-PL-2026-12-16-DEC-2",
                    "_sitting_id": "MTG-PL-2026-12-16",
                    "activity_date": "2026-12-16",
                    "activity_label": {"en": "Amendment on reporting rules"},
                    "decision_method": "def/ep-decision-methods/VOTE_ELECTRONIC_ROLLCALL",
                    "decision_outcome": "def/ep-statuses/REJECTED",
                    "had_voter_favor": ["person/1003"],
                    "had_voter_against": ["person/1001", "person/1002", "person/2001"],
                    "had_voter_abstention": [],
                    "number_of_votes_favor": 1,
                    "number_of_votes_against": 3,
                    "number_of_votes_abstention": 0,
                },
            ]
        },
    )


    write(
        FIXTURES / "eea" / "ghg_inventory_total.json",
        {
            "results": [
                {
                    "country_code": geo,
                    "year": year,
                    "sector_code": "TOTAL",
                    "pollutant_name": "All greenhouse gases",
                    "emissions": value,
                    "unit": "GG_CO2E",
                }
                for geo, year, value in [
                    ("DK", "2022", 41200.0),
                    ("DK", "2023", 39850.0),
                    ("DK", "2024", 38110.0),
                    ("DE", "2022", 746000.0),
                    ("DE", "2023", 674000.0),
                    ("DE", "2024", 649000.0),
                    ("EU27_2020", "2024", 2900000.0),
                ]
            ]
        },
    )
    write(
        FIXTURES / "eea" / "air_quality_pm10.json",
        {
            "results": [
                {"country_code": "DK", "period": "2026-09", "pollutant": "PM10", "obs_value": 13.4, "unit": "UG_M3"},
                {"country_code": "DK", "period": "2026-10", "pollutant": "PM10", "obs_value": 14.1, "unit": "UG_M3"},
                {"country_code": "DK", "period": "2026-11", "pollutant": "PM10", "obs_value": 15.8, "unit": "UG_M3"},
                {"country_code": "DE", "period": "2026-11", "pollutant": "PM10", "obs_value": 18.2, "unit": "UG_M3"},
            ]
        },
    )
    write(
        FIXTURES / "eea" / "res_share_total.json",
        {
            "results": [
                {"country_code": "DK", "year": "2023", "obs_value": 41.2, "unit": "PC"},
                {"country_code": "DK", "year": "2024", "obs_value": 44.1, "unit": "PC"},
                {"country_code": "DE", "year": "2024", "obs_value": 22.4, "unit": "PC"},
                {"country_code": "EU27_2020", "year": "2024", "obs_value": 24.6, "unit": "PC"},
            ]
        },
    )

    months = [("2026-08", 1.9), ("2026-09", 2.0), ("2026-10", 2.1), ("2026-11", 2.2)]
    write(
        FIXTURES / "oecd" / "DF_KEI_CPI_GY.json",
        oecd_sdmx(
            [("REF_AREA", "DNK"), ("FREQ", "M")],
            months,
            extra_series=[
                ([("REF_AREA", "DEU"), ("FREQ", "M")], [("2026-10", 2.4), ("2026-11", 2.5)]),
                ([("REF_AREA", "USA"), ("FREQ", "M")], [("2026-10", 2.7), ("2026-11", 2.8)]),
            ],
        ),
    )
    write(
        FIXTURES / "oecd" / "DF_IALFS_UNE_M.json",
        oecd_sdmx(
            [("REF_AREA", "DNK"), ("FREQ", "M")],
            [("2026-08", 6.7), ("2026-09", 6.6), ("2026-10", 6.5)],
            extra_series=[
                ([("REF_AREA", "DEU"), ("FREQ", "M")], [("2026-09", 3.4), ("2026-10", 3.5)]),
            ],
        ),
    )
    write(
        FIXTURES / "oecd" / "DF_QNA_GDP_GY.json",
        oecd_sdmx(
            [("REF_AREA", "DNK"), ("FREQ", "Q")],
            [("2025-Q3", 2.1), ("2025-Q4", 2.4), ("2026-Q1", 1.8)],
            extra_series=[
                ([("REF_AREA", "DEU"), ("FREQ", "Q")], [("2025-Q4", 0.4), ("2026-Q1", 0.6)]),
            ],
        ),
    )

    def energy_series(geo, points, in_domain=None, out_domain=None, interconnector=None, unit="MAW"):
        return {
            "geo_code": geo,
            "in_domain": in_domain,
            "out_domain": out_domain,
            "interconnector": interconnector,
            "unit_code": unit,
            "points": [{"period": period, "value": value} for period, value in points],
        }

    hours = [
        ("2026-12-18T00:00:00Z", 820.0),
        ("2026-12-18T01:00:00Z", 790.0),
        ("2026-12-18T02:00:00Z", 760.0),
    ]
    write(
        FIXTURES / "entsoe" / "physical_flows.json",
        {
            "document_type": "A11",
            "article": "12.1.g",
            "indicator": "physical_flow",
            "unit_code": "MAW",
            "series": [
                energy_series("DK-DE", hours, in_domain="DE", out_domain="DK"),
                energy_series("MD-RO", [("2026-12-18T00:00:00Z", 40.0)], in_domain="RO", out_domain="MD"),
                energy_series("TR-BG", [("2026-12-18T00:00:00Z", 55.0)], in_domain="BG", out_domain="TR"),
                energy_series(
                    "NL-GB",
                    [("2026-12-18T00:00:00Z", 700.0)],
                    in_domain="GB",
                    out_domain="NL",
                    interconnector="BritNed",
                ),
                energy_series(
                    "FR-GB",
                    [("2026-12-18T00:00:00Z", 1500.0)],
                    in_domain="GB",
                    out_domain="FR",
                    interconnector="IFA",
                ),
                energy_series(
                    "BE-GB",
                    [("2026-12-18T00:00:00Z", 900.0)],
                    in_domain="GB",
                    out_domain="BE",
                    interconnector="Nemo Link",
                ),
            ],
        },
    )
    write(
        FIXTURES / "entsoe" / "load_forecast_da.json",
        {
            "document_type": "A65",
            "article": "6.1.b",
            "indicator": "load_forecast_da",
            "unit_code": "MAW",
            "series": [
                energy_series("DK", hours, in_domain="DK"),
                energy_series("MD", [("2026-12-18T00:00:00Z", 610.0)], in_domain="MD"),
            ],
        },
    )
    write(
        FIXTURES / "entsoe" / "imbalance_prices.json",
        {
            "document_type": "A85",
            "article": "17.1.g",
            "indicator": "imbalance_price",
            "unit_code": "EUR_MWH",
            "series": [
                energy_series(
                    "DK",
                    [("2026-12-18T00:00:00Z", 72.4), ("2026-12-18T01:00:00Z", 68.1)],
                    in_domain="DK",
                    unit="EUR_MWH",
                )
            ],
        },
    )
    write(
        FIXTURES / "entsoe" / "day_ahead_prices.json",
        {
            "document_type": "A44",
            "article": "12.1.d",
            "indicator": "day_ahead_price",
            "unit_code": "EUR_MWH",
            "series": [
                energy_series(
                    "DK",
                    [("2026-12-18T00:00:00Z", 81.5), ("2026-12-18T01:00:00Z", 79.2)],
                    in_domain="DK",
                    unit="EUR_MWH",
                )
            ],
        },
    )
    write(
        FIXTURES / "entsoe" / "ua_balancing_capacity.json",
        {
            "document_type": "A81",
            "article": "17.1.b",
            "indicator": "balancing_capacity",
            "unit_code": "MAW",
            "series": [
                energy_series("UA", [("2026-12-18T00:00:00Z", 120.0)], in_domain="UA"),
            ],
        },
    )


if __name__ == "__main__":
    main()

