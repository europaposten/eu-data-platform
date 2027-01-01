import { GOLD_MARTS, MART_META, type GoldMart } from "./licenses";
import { loadMartJson } from "./lake";

export interface CatalogColumn {
  name: string;
  type: string;
  nullable: boolean;
  join_key: boolean | string;
  comment: string;
}

export interface CatalogTable {
  name: string;
  schema: "bronze" | "silver" | "gold";
  full_name: string;
  table_type: "MANAGED" | "EXTERNAL";
  format: "PARQUET" | "JSON";
  description: string;
  sources: string[];
  upstream: string[];
  downstream: string[];
  row_count: number;
  column_count: number;
  columns: CatalogColumn[];
  storage_path: string;
  api_endpoint: string | null;
  updated_at: string;
  sample_rows: Record<string, unknown>[];
}

export interface CatalogSchema {
  name: "bronze" | "silver" | "gold";
  description: string;
  tables: CatalogTable[];
}

export interface CatalogManifest {
  catalog_name: string;
  generated_at: string;
  schemas: CatalogSchema[];
}

const JOIN_KEYS = new Set([
  "geo_iso2",
  "geo_code",
  "country_code",
  "period",
  "vote_id",
  "vote_date",
  "organisation_id",
  "programme",
  "notice_id",
  "series_id",
  "mep_id",
  "_source_id",
  "_license_id",
  "source_id",
  "dataset_code",
]);

const GOLD_COLUMNS: Record<GoldMart, Array<[string, string]>> = {
  eu_macro_panel: [
    ["series_id", "VARCHAR"],
    ["source_id", "VARCHAR"],
    ["dataset_code", "VARCHAR"],
    ["indicator", "VARCHAR"],
    ["geo_code", "VARCHAR"],
    ["geo_iso2", "VARCHAR"],
    ["nuts_code", "VARCHAR"],
    ["period", "VARCHAR"],
    ["period_start", "DATE"],
    ["period_end", "DATE"],
    ["frequency", "VARCHAR"],
    ["unit_code", "VARCHAR"],
    ["currency", "VARCHAR"],
    ["seasonal_adj", "VARCHAR"],
    ["obs_value", "DOUBLE"],
    ["obs_value_derived", "DOUBLE"],
    ["derived_method", "VARCHAR"],
    ["previous_obs_value", "DOUBLE"],
    ["country_code", "VARCHAR"],
    ["central_bank", "VARCHAR"],
    ["rate_type", "VARCHAR"],
    ["value_pct", "DOUBLE"],
    ["source_url", "VARCHAR"],
    ["valid_from", "VARCHAR"],
    ["retrieved_at", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
    ["_doi", "VARCHAR"],
    ["_flow_down_required", "BOOLEAN"],
  ],
  eu_parliament_votes: [
    ["vote_id", "VARCHAR"],
    ["sitting_id", "VARCHAR"],
    ["vote_date", "VARCHAR"],
    ["title", "VARCHAR"],
    ["decision_method", "VARCHAR"],
    ["decision_outcome", "VARCHAR"],
    ["votes_for", "BIGINT"],
    ["votes_against", "BIGINT"],
    ["votes_abstain", "BIGINT"],
    ["is_roll_call", "BOOLEAN"],
    ["dk_votes_for", "BIGINT"],
    ["dk_votes_against", "BIGINT"],
    ["dk_votes_abstain", "BIGINT"],
    ["dk_votes_cast", "BIGINT"],
    ["dk_party_discipline", "DOUBLE"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_energy_flows: [
    ["series_id", "VARCHAR"],
    ["source_id", "VARCHAR"],
    ["dataset_code", "VARCHAR"],
    ["indicator", "VARCHAR"],
    ["article", "VARCHAR"],
    ["document_type", "VARCHAR"],
    ["geo_code", "VARCHAR"],
    ["geo_iso2", "VARCHAR"],
    ["in_domain", "VARCHAR"],
    ["out_domain", "VARCHAR"],
    ["interconnector", "VARCHAR"],
    ["period", "VARCHAR"],
    ["period_start", "DATE"],
    ["period_end", "DATE"],
    ["frequency", "VARCHAR"],
    ["unit_code", "VARCHAR"],
    ["obs_value", "DOUBLE"],
    ["data_item", "BIGINT"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  ted_dk_eu_tenders: [
    ["notice_id", "VARCHAR"],
    ["publication_date", "VARCHAR"],
    ["buyer_country", "VARCHAR"],
    ["geo_iso2", "VARCHAR"],
    ["buyer_name", "VARCHAR"],
    ["cpv_code", "VARCHAR"],
    ["cpv_division", "VARCHAR"],
    ["title", "VARCHAR"],
    ["estimated_value", "DOUBLE"],
    ["currency", "VARCHAR"],
    ["notice_type", "VARCHAR"],
    ["is_danish", "BOOLEAN"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  ted_procurement_summary: [
    ["geo_iso2", "VARCHAR"],
    ["buyer_country", "VARCHAR"],
    ["cpv_division", "VARCHAR"],
    ["notice_count", "BIGINT"],
    ["danish_notice_count", "BIGINT"],
    ["estimated_value_sum", "DOUBLE"],
    ["estimated_value_max", "DOUBLE"],
    ["latest_publication_date", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_lobby_register_summary: [
    ["organisation_id", "VARCHAR"],
    ["name", "VARCHAR"],
    ["acronym", "VARCHAR"],
    ["country", "VARCHAR"],
    ["country_code", "VARCHAR"],
    ["city", "VARCHAR"],
    ["category", "VARCHAR"],
    ["interest_represented", "VARCHAR"],
    ["lobby_spend_eur", "DOUBLE"],
    ["currency", "VARCHAR"],
    ["members_fte", "DOUBLE"],
    ["ep_accredited_persons", "BIGINT"],
    ["registration_date", "VARCHAR"],
    ["last_update_date", "VARCHAR"],
    ["website", "VARCHAR"],
    ["spend_rank", "BIGINT"],
    ["country_spend_rank", "BIGINT"],
    ["is_danish", "BOOLEAN"],
    ["is_top_eu_spender", "BOOLEAN"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_sanctions_summary: [
    ["programme", "VARCHAR"],
    ["regime_title", "VARCHAR"],
    ["entity_type", "VARCHAR"],
    ["listing_count", "BIGINT"],
    ["recent_additions_90d", "BIGINT"],
    ["latest_listed_on", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_ingested_at", "TIMESTAMP"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_tobacco_measures: [
    ["country_code", "VARCHAR"],
    ["country_name", "VARCHAR"],
    ["region", "VARCHAR"],
    ["is_eu27", "BOOLEAN"],
    ["age_limit", "VARCHAR"],
    ["plain_packaging", "VARCHAR"],
    ["vape_flavour_ban", "VARCHAR"],
    ["display_ban", "VARCHAR"],
    ["generational_ban", "VARCHAR"],
    ["generational_cutoff", "DATE"],
    ["in_force_from", "DATE"],
    ["note", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_indonesia_agreements: [
    ["agreement_code", "VARCHAR"],
    ["agreement_name", "VARCHAR"],
    ["signed_on", "DATE"],
    ["provisional_application_from", "DATE"],
    ["entry_into_force", "DATE"],
    ["ep_consent_date", "DATE"],
    ["ep_votes_for", "INTEGER"],
    ["ep_votes_against", "INTEGER"],
    ["ep_votes_abstentions", "INTEGER"],
    ["negotiations_start", "VARCHAR"],
    ["negotiations_concluded", "DATE"],
    ["indonesia_leaves_gsp_on", "DATE"],
    ["status", "VARCHAR"],
    ["eu_exports_2025_eur_billion", "DOUBLE"],
    ["eu_imports_2025_eur_billion", "DOUBLE"],
    ["eu_investment_stock_eur_billion", "DOUBLE"],
    ["note", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  eu_indonesia_tariff_lines: [
    ["direction_code", "VARCHAR"],
    ["removing_party", "VARCHAR"],
    ["goods_origin", "VARCHAR"],
    ["duty_free_day_one_pct_lines", "DOUBLE"],
    ["duty_free_final_pct_lines", "DOUBLE"],
    ["eu_exporter_duty_saving_eur_million_per_year", "DOUBLE"],
    ["phase_in", "VARCHAR"],
    ["note", "VARCHAR"],
    ["_source_id", "VARCHAR"],
    ["_dataset_code", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["_access_date", "DATE"],
  ],
  news_signals: [
    ["signal_id", "VARCHAR"],
    ["signal_type", "VARCHAR"],
    ["geo_code", "VARCHAR"],
    ["indicator", "VARCHAR"],
    ["period", "VARCHAR"],
    ["metric_value", "DOUBLE"],
    ["comparison_value", "DOUBLE"],
    ["headline_da", "VARCHAR"],
    ["severity", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
    ["detected_at", "TIMESTAMP"],
  ],
  dim_country: [
    ["country_key", "VARCHAR"],
    ["iso2", "VARCHAR"],
    ["iso3", "VARCHAR"],
    ["eurostat_geo", "VARCHAR"],
    ["nuts0", "VARCHAR"],
    ["name_en", "VARCHAR"],
    ["region_group", "VARCHAR"],
    ["is_eu27", "BOOLEAN"],
    ["is_efta", "BOOLEAN"],
    ["is_candidate", "BOOLEAN"],
    ["is_aggregate", "BOOLEAN"],
    ["entsoe_eic_codes", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
  ],
  dim_organization: [
    ["org_id", "VARCHAR"],
    ["canonical_name", "VARCHAR"],
    ["normalized_name", "VARCHAR"],
    ["country_code", "VARCHAR"],
    ["source_ids", "VARCHAR"],
    ["match_confidence", "DOUBLE"],
    ["match_method", "VARCHAR"],
    ["source_provenance", "VARCHAR"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
  ],
  bridge_org_signals: [
    ["org_id", "VARCHAR"],
    ["source_id", "VARCHAR"],
    ["source_record_id", "VARCHAR"],
    ["signal_type", "VARCHAR"],
    ["match_confidence", "DOUBLE"],
    ["_source_attribution", "VARCHAR"],
    ["_license_id", "VARCHAR"],
    ["_is_commercial_eligible", "BOOLEAN"],
  ],
};

const GOLD_UPSTREAM: Record<GoldMart, string[]> = {
  eu_macro_panel: ["eu_data_platform.silver.stg_macro_observations"],
  eu_parliament_votes: [
    "eu_data_platform.silver.stg_parliament_votes",
    "eu_data_platform.silver.stg_parliament_member_votes",
    "eu_data_platform.silver.stg_parliament_meps",
  ],
  eu_energy_flows: ["eu_data_platform.silver.stg_energy_observations"],
  ted_dk_eu_tenders: ["eu_data_platform.silver.stg_ted_notices"],
  ted_procurement_summary: ["eu_data_platform.gold.ted_dk_eu_tenders"],
  eu_lobby_register_summary: ["eu_data_platform.silver.stg_lobby_organisations"],
  eu_sanctions_summary: ["eu_data_platform.silver.stg_sanctions_entities"],
  eu_tobacco_measures: ["eu_data_platform.gold.eu_tobacco_measures_raw"],
  eu_indonesia_agreements: ["eu_data_platform.gold.eu_indonesia_agreements_raw"],
  eu_indonesia_tariff_lines: ["eu_data_platform.gold.eu_indonesia_tariff_lines_raw"],
  news_signals: [
    "eu_data_platform.gold.eu_macro_panel",
    "eu_data_platform.silver.int_eu27_members",
    "eu_data_platform.gold.ted_dk_eu_tenders",
    "eu_data_platform.gold.eu_lobby_register_summary",
    "eu_data_platform.gold.eu_sanctions_summary",
  ],
  dim_country: ["eu_data_platform.gold.country_codes"],
  dim_organization: ["eu_data_platform.silver.int_org_source_records"],
  bridge_org_signals: [
    "eu_data_platform.gold.dim_organization",
    "eu_data_platform.silver.int_org_source_records",
  ],
};

const BRONZE_DATASETS: Array<{ source: string; dataset: string }> = [
  { source: "central_banks", dataset: "national_policy_rates" },
  { source: "eurostat", dataset: "prc_hicp_minr" },
  { source: "eurostat", dataset: "une_rt_m" },
  { source: "eurostat", dataset: "nama_10_gdp" },
  { source: "eurostat", dataset: "namq_10_gdp" },
  { source: "eurostat", dataset: "nrg_pc_204" },
  { source: "eurostat", dataset: "migr_asyappctza" },
  { source: "eurostat", dataset: "demo_pjan" },
  { source: "eurostat", dataset: "ext_st_sitc" },
  { source: "ecb", dataset: "FM.D.U2.EUR.4F.KR.DFR.LEV" },
  { source: "ecb", dataset: "MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N" },
  { source: "ecb", dataset: "HICP.M.U2.N.000000.4D0.ANR" },
  { source: "ecb", dataset: "EXR.D.DKK.EUR.SP00.A" },
  { source: "ecb", dataset: "EXR.D.USD.EUR.SP00.A" },
  { source: "dst", dataset: "PRIS9" },
  { source: "dst", dataset: "AULAAR" },
  { source: "dst", dataset: "NAN1" },
  { source: "dst", dataset: "FOLK1A" },
  { source: "ep_opendata", dataset: "meps" },
  { source: "ep_opendata", dataset: "plenary_decisions" },
  { source: "eea", dataset: "ghg_inventory_total" },
  { source: "eea", dataset: "air_quality_pm10" },
  { source: "eea", dataset: "res_share_total" },
  { source: "oecd", dataset: "DF_KEI_CPI_GY" },
  { source: "oecd", dataset: "DF_IALFS_UNE_M" },
  { source: "oecd", dataset: "DF_QNA_GDP_GY" },
  { source: "entsoe", dataset: "physical_flows" },
  { source: "entsoe", dataset: "load_forecast_da" },
  { source: "entsoe", dataset: "imbalance_prices" },
  { source: "ted", dataset: "notices" },
  { source: "transparency_register", dataset: "organisations" },
  { source: "eu_sanctions", dataset: "consolidated" },
];

const SILVER_TABLES: Array<{
  name: string;
  sources: string[];
  description: string;
  columns: Array<[string, string]>;
  upstream: string[];
}> = [
  {
    name: "macro_observations",
    sources: ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
    description: "Typed macro observations from Eurostat, ECB, DST, EEA and OECD, including license flags.",
    columns: GOLD_COLUMNS.eu_macro_panel,
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "energy_observations",
    sources: ["entsoe"],
    description: "Typed ENTSO-E energy observations with commercial-eligibility flags.",
    columns: GOLD_COLUMNS.eu_energy_flows,
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "parliament_meps",
    sources: ["ep_opendata"],
    description: "European Parliament members with country and political group.",
    columns: [
      ["mep_id", "VARCHAR"],
      ["full_name", "VARCHAR"],
      ["family_name", "VARCHAR"],
      ["given_name", "VARCHAR"],
      ["country_code", "VARCHAR"],
      ["political_group", "VARCHAR"],
      ["_source_id", "VARCHAR"],
      ["_license_id", "VARCHAR"],
    ],
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "parliament_votes",
    sources: ["ep_opendata"],
    description: "European Parliament plenary votes.",
    columns: GOLD_COLUMNS.eu_parliament_votes.filter(([name]) => !name.startsWith("dk_")),
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "parliament_member_votes",
    sources: ["ep_opendata"],
    description: "MEP-level vote positions for plenary roll-calls.",
    columns: [
      ["vote_id", "VARCHAR"],
      ["mep_id", "VARCHAR"],
      ["position", "VARCHAR"],
      ["_source_id", "VARCHAR"],
      ["_license_id", "VARCHAR"],
    ],
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "ted_notices",
    sources: ["ted"],
    description: "TED procurement notices with buyer country, CPV and estimated value.",
    columns: GOLD_COLUMNS.ted_dk_eu_tenders,
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "lobby_organisations",
    sources: ["transparency_register"],
    description: "EU Transparency Register organisations with spend and accreditation fields.",
    columns: GOLD_COLUMNS.eu_lobby_register_summary,
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
  {
    name: "sanctions_entities",
    sources: ["eu_sanctions"],
    description: "EU sanctions entities with programme, type and listing date.",
    columns: [
      ["entity_id", "VARCHAR"],
      ["name", "VARCHAR"],
      ["entity_type", "VARCHAR"],
      ["programme", "VARCHAR"],
      ["regime_title", "VARCHAR"],
      ["listed_on", "VARCHAR"],
      ["_source_id", "VARCHAR"],
      ["_license_id", "VARCHAR"],
    ],
    upstream: ["eu_data_platform.bronze.raw_payloads"],
  },
];

function sanitize(value: string): string {
  return value.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
}

function columnsFrom(pairs: Array<[string, string]>): CatalogColumn[] {
  return pairs.map(([name, type]) => ({
    name,
    type,
    nullable: true,
    join_key: JOIN_KEYS.has(name) ? name : false,
    comment: name.replace(/_/g, " "),
  }));
}

function extractRows(payload: unknown): Record<string, unknown>[] {
  if (Array.isArray(payload)) {
    return payload.filter((row): row is Record<string, unknown> => Boolean(row) && typeof row === "object");
  }
  if (payload && typeof payload === "object") {
    const record = payload as Record<string, unknown>;
    if (Array.isArray(record.rows)) {
      return record.rows.filter((row): row is Record<string, unknown> => Boolean(row) && typeof row === "object");
    }
  }
  return [];
}

function table(partial: Omit<CatalogTable, "full_name" | "column_count" | "downstream"> & { downstream?: string[] }): CatalogTable {
  return {
    ...partial,
    full_name: `eu_data_platform.${partial.schema}.${partial.name}`,
    column_count: partial.columns.length,
    downstream: partial.downstream ?? [],
  };
}

function applyDownstream(tables: CatalogTable[]): void {
  const byName = new Map(tables.map((item) => [item.full_name, item]));
  for (const item of tables) {
    item.downstream = [];
  }
  for (const item of tables) {
    for (const upstream of item.upstream) {
      const parent = byName.get(upstream);
      if (parent && !parent.downstream.includes(item.full_name)) {
        parent.downstream.push(item.full_name);
      }
    }
  }
}

export function isCatalogManifest(value: unknown): value is CatalogManifest {
  if (!value || typeof value !== "object") {
    return false;
  }
  const record = value as Record<string, unknown>;
  return record.catalog_name === "eu_data_platform" && Array.isArray(record.schemas);
}

export async function buildFallbackCatalog(bucket: R2Bucket): Promise<CatalogManifest> {
  const generatedAt = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const bronzeColumns = columnsFrom([
    ["ingested_at", "VARCHAR"],
    ["source_id", "VARCHAR"],
    ["dataset_code", "VARCHAR"],
    ["source_url", "VARCHAR"],
    ["etag", "VARCHAR"],
    ["payload_sha256", "VARCHAR"],
    ["http_status", "INTEGER"],
    ["payload_json", "VARCHAR"],
  ]);

  const bronzeTables: CatalogTable[] = [
    table({
      name: "raw_payloads",
      schema: "bronze",
      table_type: "EXTERNAL",
      format: "JSON",
      description: "Combined Bronze Delta table of raw official payloads and ingestion metadata.",
      sources: [...new Set(BRONZE_DATASETS.map((item) => item.source))],
      upstream: [],
      row_count: 0,
      columns: bronzeColumns,
      storage_path: "r2://eu-data-lake/bronze/raw_payloads",
      api_endpoint: null,
      updated_at: generatedAt,
      sample_rows: [],
    }),
  ];

  for (const item of BRONZE_DATASETS) {
    const name = sanitize(`${item.source}_${item.dataset}`);
    bronzeTables.push(
      table({
        name,
        schema: "bronze",
        table_type: "EXTERNAL",
        format: "JSON",
        description: `Bronze payloads for ${item.source} dataset ${item.dataset}.`,
        sources: [item.source],
        upstream: ["eu_data_platform.bronze.raw_payloads"],
        row_count: 0,
        columns: bronzeColumns,
        storage_path: `r2://eu-data-lake/bronze/${name}`,
        api_endpoint: null,
        updated_at: generatedAt,
        sample_rows: [],
      }),
    );
  }

  const silverTables: CatalogTable[] = [];
  for (const item of SILVER_TABLES) {
    silverTables.push(
      table({
        name: item.name,
        schema: "silver",
        table_type: "MANAGED",
        format: "PARQUET",
        description: item.description,
        sources: item.sources,
        upstream: item.upstream,
        row_count: 0,
        columns: columnsFrom(item.columns),
        storage_path: `r2://eu-data-lake/silver/${item.name}`,
        api_endpoint: null,
        updated_at: generatedAt,
        sample_rows: [],
      }),
    );
    silverTables.push(
      table({
        name: `stg_${item.name}`,
        schema: "silver",
        table_type: "MANAGED",
        format: "PARQUET",
        description: `dbt staging view over silver.${item.name}.`,
        sources: item.sources,
        upstream: [`eu_data_platform.silver.${item.name}`],
        row_count: 0,
        columns: columnsFrom(item.columns),
        storage_path: `r2://eu-data-lake/warehouse/silver/stg_${item.name}`,
        api_endpoint: null,
        updated_at: generatedAt,
        sample_rows: [],
      }),
    );
  }
  silverTables.push(
    table({
      name: "int_eu27_members",
      schema: "silver",
      table_type: "MANAGED",
      format: "PARQUET",
      description: "EU-27 ISO2 member list used by news_signals ranking.",
      sources: [],
      upstream: [],
      row_count: 27,
      columns: columnsFrom([["geo_iso2", "VARCHAR"]]),
      storage_path: "r2://eu-data-lake/warehouse/silver/int_eu27_members",
      api_endpoint: null,
      updated_at: generatedAt,
      sample_rows: [],
    }),
  );

  const goldTables: CatalogTable[] = [];
  for (const name of GOLD_MARTS) {
    const loaded = await loadMartJson(bucket, name);
    const rows = loaded ? extractRows(loaded.payload).slice(0, 20) : [];
    const meta = MART_META[name];
    goldTables.push(
      table({
        name,
        schema: "gold",
        table_type: "MANAGED",
        format: "PARQUET",
        description: meta.description,
        sources: meta.sources,
        upstream: GOLD_UPSTREAM[name],
        row_count: loaded ? extractRows(loaded.payload).length : 0,
        columns: columnsFrom(GOLD_COLUMNS[name]),
        storage_path: `r2://eu-data-lake/gold/${name}.parquet`,
        api_endpoint: `/v1/marts/${name}`,
        updated_at: generatedAt,
        sample_rows: rows,
      }),
    );
  }

  const all = [...bronzeTables, ...silverTables, ...goldTables];
  applyDownstream(all);

  return {
    catalog_name: "eu_data_platform",
    generated_at: generatedAt,
    schemas: [
      {
        name: "bronze",
        description:
          "Raw official payloads landed from Eurostat, ECB, DST, EP, EEA, OECD, ENTSO-E, TED, the Transparency Register and EU sanctions.",
        tables: bronzeTables,
      },
      {
        name: "silver",
        description: "Typed, license-stamped observations plus dbt staging views used by the Gold marts.",
        tables: silverTables,
      },
      {
        name: "gold",
        description: "Commercially cleared marts published to the REST API, Delta Sharing and Europaposten.",
        tables: goldTables,
      },
    ],
  };
}
