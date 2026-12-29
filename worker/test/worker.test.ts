import { describe, expect, it } from "vitest";
import worker from "../src/index";
import type { Env } from "../src/env";
import { MemoryR2Bucket, sha256Hex } from "./mock-r2";

const RAW_KEY = "eudp_test_editorial_key";
const SALT = "abc123salt";
const REVOKED_KEY = "eudp_revoked_key";

const MACRO_ROWS = Array.from({ length: 24 }, (_, index) => ({
  series_id: `hicp-${index}`,
  indicator: "hicp_annual_rate",
  geo_code: index < 8 ? "DK" : "EU27_2020",
  period: `2025-${String((index % 9) + 1).padStart(2, "0")}`,
  obs_value: 1.2 + index / 10,
  _source_attribution: "Eurostat, prc_hicp_minr, DOI: 10.2908/prc_hicp_minr, accessed 2026-12-20.",
  _license_id: "EU-2011-833-EUROSTAT",
  _flow_down_required: false,
  _is_commercial_eligible: true,
}));

const OECD_ROW = {
  series_id: "oecd-cpi",
  indicator: "oecd_cpi_annual_growth",
  geo_code: "DK",
  period: "2025-11",
  obs_value: 1.9,
  source_id: "oecd",
  _source_attribution: "OECD (2026), Key short-term economic indicators, OECD Data Explorer, accessed 2026-12-20.",
  _license_id: "OECD-TERMS-DATA",
  _flow_down_required: true,
  _is_commercial_eligible: true,
};

const LOBBY_ROWS = [
  {
    organisation_id: "org-dk-1",
    name: "Dansk Industri",
    country_code: "DK",
    lobby_spend_eur: 1250000,
    last_update_date: "2026-11-02",
    _source_attribution: "EU Transparency Register, organisations, accessed 2026-12-20.",
    _license_id: "EU-TR-REUSE",
    _is_commercial_eligible: true,
  },
];

const SANCTIONS_ROWS = [
  {
    programme: "UKR",
    regime_title: "Ukraine territorial integrity",
    entity_type: "person",
    listing_count: 42,
    recent_additions_90d: 3,
    latest_listed_on: "2026-12-01",
    _source_attribution: "EU Sanctions Map / Financial Sanctions Files, consolidated, accessed 2026-12-20.",
    _license_id: "EU-SANCTIONS-REUSE",
    _is_commercial_eligible: true,
  },
];

const TED_TENDER_ROWS = [
  {
    notice_id: "ted-1",
    publication_date: "2026-12-10",
    geo_iso2: "DK",
    buyer_country: "DK",
    title: "Danish rail signalling",
    _source_attribution: "Tenders Electronic Daily (TED), notices, accessed 2026-12-20.",
    _license_id: "EU-TED-REUSE",
    _is_commercial_eligible: true,
  },
];

const TED_SUMMARY_ROWS = [
  {
    geo_iso2: "DK",
    buyer_country: "DK",
    cpv_division: "45",
    notice_count: 4,
    latest_publication_date: "2026-12-10",
    _source_attribution: "Tenders Electronic Daily (TED), notices, accessed 2026-12-20.",
    _license_id: "EU-TED-REUSE",
    _is_commercial_eligible: true,
  },
];

const SIGNALS_MD = `# Nyhedstips til Europaposten

Opdateret: 2026-12-20T05:00:00+00:00
Format: daglig redaktionel tråd. Hvert tip har kilde, tal og afvigelse.

## 1. Danmark ligger yderst i EU for inflation
- Indikator: hicp_annual_rate (DK, 2025-11)
- Tal: 1,9
- Sammenligning: rangeret blandt 27 EU-lande
- Afvigelse: Danmark ligger yderst i EU-rangeringen
- Type: rank_extreme / high
- Kilde: Eurostat, prc_hicp_minr

---
Kildelinje: Eurostat, prc_hicp_minr
`;

async function makeEnv(overrides: Record<string, string> = {}): Promise<Env> {
  const salted = await sha256Hex(`${SALT}:${RAW_KEY}`);
  const revoked = await sha256Hex(`${SALT}:${REVOKED_KEY}`);
  const registry = {
    keys: [
      {
        key_id: "key_editorial",
        customer: "nordic-media",
        tenant_id: "nordic-media",
        tier: "editorial",
        salt: SALT,
        key_hash: salted,
        scopes: ["catalog:read", "signals:read", "marts:read", "charts:read", "datasets:read"],
        active: true,
        created_at: "2026-12-01T00:00:00Z",
      },
      {
        key_id: "key_revoked",
        customer: "former",
        tenant_id: "former",
        tier: "pro",
        salt: SALT,
        key_hash: revoked,
        scopes: ["marts:read"],
        active: false,
        created_at: "2026-11-01T00:00:00Z",
      },
    ],
  };

  const seed: Record<string, string> = {
    "exports/eu_macro_panel.json": JSON.stringify({
      dataset: "eu_macro_panel",
      row_count: MACRO_ROWS.length + 1,
      rows: [...MACRO_ROWS, OECD_ROW],
    }),
    "exports/eu_macro_panel.parquet": "parquet-bytes",
    "gold/eu_parliament_votes.json": JSON.stringify({
      dataset: "eu_parliament_votes",
      rows: [
        {
          vote_id: "v1",
          vote_date: "2026-11-12",
          _license_id: "EP-ODP-REUSE",
          _source_attribution: "European Parliament Open Data Portal",
        },
      ],
    }),
    "gold/eu_energy_flows/part-000.parquet": "delta-part",
    "exports/eu_lobby_register_summary.json": JSON.stringify({
      dataset: "eu_lobby_register_summary",
      row_count: LOBBY_ROWS.length,
      rows: LOBBY_ROWS,
    }),
    "exports/eu_sanctions_summary.json": JSON.stringify({
      dataset: "eu_sanctions_summary",
      row_count: SANCTIONS_ROWS.length,
      rows: SANCTIONS_ROWS,
    }),
    "exports/ted_dk_eu_tenders.json": JSON.stringify({
      dataset: "ted_dk_eu_tenders",
      row_count: TED_TENDER_ROWS.length,
      rows: TED_TENDER_ROWS,
    }),
    "exports/ted_procurement_summary.json": JSON.stringify({
      dataset: "ted_procurement_summary",
      row_count: TED_SUMMARY_ROWS.length,
      rows: TED_SUMMARY_ROWS,
    }),
    "exports/europaposten/news_signals.md": SIGNALS_MD,
    "keys/registry.json": JSON.stringify(registry),
    ...overrides,
  };

  return {
    DATA_LAKE: new MemoryR2Bucket(seed) as unknown as R2Bucket,
  };
}

async function fetchPath(path: string, env: Env, init?: RequestInit): Promise<Response> {
  return worker.fetch(new Request(`https://eu-data-api.example${path}`, init), env);
}

describe("landing page", () => {
  it("serves a Databricks-style Unity Catalog explorer", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/", env);
    const html = await response.text();
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/html");
    expect(html).toContain("eu_data_platform");
    expect(html).toContain("Europaposten");
    expect(html).toContain("Search data, tables, columns...");
    expect(html).toContain("Skip to content");
    expect(html).toContain("id=\"main\"");
    expect(html).toContain("focus-visible");
    expect(html).toContain("/v1/ontology");
    expect(html).toContain("Live · R2");
    expect(html).toContain("API &amp; Docs");
    expect(html).toContain("Catalog");
    expect(html).toContain("Home");
    expect(html).toContain("Jobs &amp; Pipelines");
    expect(html).toContain("Lineage");
    expect(html).toContain("API / SQL");
    expect(html).toContain("Type to search");
    expect(html).toContain("R2 Lakehouse");
    expect(html).toContain("Lakehouse");
    expect(html).toContain("Serverless");
    expect(html).toContain("eu_macro_panel");
    expect(html).toContain("/v1/catalog");
    expect(html).toContain("Sample Data");
    expect(html).toContain("About this table");
    expect(html).toContain("Catalog Explorer");
    expect(html).toContain("Open in API / SQL");
    expect(html).toContain("Share");
    expect(html).toContain("Download JSON");
    expect(html).toContain("#0e1318");
    expect(html).toContain("#141a21");
    expect(html).toContain("#26313c");
    expect(html).toContain("#52a3f5");
    expect(html).toContain("#1c2d3d");
    expect(html).toContain("#1d2d3d");
    expect(html).toContain("#4299e0");
    expect(html).toContain("#1f9d6c");
    expect(html).toContain("border-radius: 10px");
    expect(html).toContain("Inter, -apple-system");
    expect(html).toContain("JetBrains Mono");
    expect(html).toContain("⌘ + P");
    expect(html).toContain("max-width: 899px");
    expect(html).toContain("preview=true");
    expect(html).toContain("/docs");
    expect(html).toContain("API &amp; Docs");
    expect(html).not.toContain("/pricing");
    expect(html).not.toContain("API Key");
    expect(html).not.toContain("Full marts need X-API-Key");
    expect(html).not.toContain("cdn.");
    expect(html).not.toContain("googleapis");
    expect(html).not.toContain("unpkg.com");
    expect(html).not.toContain("jsdelivr");
    expect(response.headers.get("access-control-allow-origin")).toBe("*");
    expect(response.headers.get("cache-control")).toContain("public");
  });
});

describe("docs and pricing redirect", () => {
  it("serves the open API and data docs page", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/docs", env);
    const html = await response.text();
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/html");
    expect(response.headers.get("cache-control")).toBe("public, max-age=60");
    expect(html).toContain("Open API &amp; Data Docs");
    expect(html).toContain("Open European Public-Data Commons");
    expect(html).toContain("catalog tables");
    expect(html).toContain("/v1/ontology");
    expect(html).toContain("/v1/datapackage.json");
    expect(html).toContain("Eurostat");
    expect(html).toContain("ECB");
    expect(html).toContain("Danmarks Statistik");
    expect(html).toContain("ENTSO-E");
    expect(html).toContain("TED");
    expect(html).toContain("EU Transparency Register");
    expect(html).toContain("EU Sanctions");
    expect(html).toContain("European Parliament");
    expect(html).toContain("eu_energy_flows");
    expect(html).toContain("eu_lobby_register_summary");
    expect(html).toContain("ted_dk_eu_tenders");
    expect(html).toContain("news_signals");
    expect(html).toContain("/v1/catalog");
    expect(html).toContain("/v1/marts/{mart}");
    expect(html).toContain("preview=true");
    expect(html).toContain("/v1/signals/latest");
    expect(html).toContain("/v1/health");
    expect(html).toContain("Skip to content");
    expect(html).toContain("aria-selected");
    expect(html).toContain("role=\"tablist\"");
    expect(html).toContain("format=csv|json");
    expect(html).toContain("country");
    expect(html).toContain("limit");
    expect(html).toContain("offset");
    expect(html).toContain("mart-select");
    expect(html).toContain("Python (requests / pandas)");
    expect(html).toContain("DuckDB / SQL");
    expect(html).toContain("Apache License 2.0");
    expect(html).toContain("CC-BY-4.0");
    expect(html).toContain("EU-TED-REUSE");
    expect(html).toContain("EU-TR-REUSE");
    expect(html).toContain("CC-BY-4.0-ENTSOE");
    expect(html).toContain("href=\"/\"");
    expect(html).toContain("Catalog Explorer");
    expect(html).toContain("#0e1318");
    expect(html).toContain("#52a3f5");
    expect(html).not.toContain("390 kr./md.");
    expect(html).not.toContain("Enterprise &amp; Delta Sharing");
    expect(html).not.toContain("Bestil API-nøgle");
    expect(html).not.toContain("Authorization: Bearer");
    expect(html).not.toContain("cdn.");
    expect(html).not.toContain("googleapis");
  });

  it("redirects /pricing to /docs", async () => {
    const env = await makeEnv();
    const pricing = await fetchPath("/pricing", env);
    const pricingSlash = await fetchPath("/pricing/", env);
    const docs = await fetchPath("/docs", env);
    const docsSlash = await fetchPath("/docs/", env);
    expect(pricing.status).toBe(301);
    expect(pricing.headers.get("location")).toBe("/docs");
    expect(pricingSlash.status).toBe(301);
    expect(pricingSlash.headers.get("location")).toBe("/docs");
    expect(docs.status).toBe(200);
    expect(docsSlash.status).toBe(200);
    expect(docs.headers.get("content-type")).toContain("text/html");
    expect(docs.headers.get("cache-control")).toBe("public, max-age=60");
    expect(await docsSlash.text()).toContain("Open API &amp; Data Docs");
  });
});

describe("health", () => {
  it("confirms Worker and R2 binding availability", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/health", env);
    const body = await response.json() as Record<string, unknown>;
    expect(response.status).toBe(200);
    expect(body.status).toBe("ok");
    expect(body.r2_binding).toBe("DATA_LAKE");
    expect(body.r2_available).toBe(true);
    expect(body.bucket).toBe("eu-data-lake");
    expect(response.headers.get("cache-control")).toBe("no-store");
  });
});

describe("catalog", () => {
  it("builds a live catalog from R2 objects", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/catalog", env);
    const body = await response.json() as {
      datasets: Array<Record<string, unknown>>;
      signals: Record<string, unknown>;
      catalog_name: string;
      schemas: Array<{ name: string; tables: Array<Record<string, unknown>> }>;
    };
    expect(response.status).toBe(200);
    const names = body.datasets.map((item) => item.dataset);
    expect(names).toEqual(expect.arrayContaining([
      "eu_macro_panel",
      "eu_parliament_votes",
      "eu_energy_flows",
      "ted_dk_eu_tenders",
      "ted_procurement_summary",
      "eu_lobby_register_summary",
      "eu_sanctions_summary",
      "news_signals",
      "dim_country",
      "dim_organization",
      "bridge_org_signals",
    ]));
    const lobby = body.datasets.find((item) => item.dataset === "eu_lobby_register_summary");
    expect(lobby?.license).toEqual(expect.arrayContaining(["EU-TR-REUSE"]));
    const sanctions = body.datasets.find((item) => item.dataset === "eu_sanctions_summary");
    expect(sanctions?.license).toEqual(expect.arrayContaining(["EU-SANCTIONS-REUSE"]));
    const macro = body.datasets.find((item) => item.dataset === "eu_macro_panel");
    expect(macro?.formats).toEqual(expect.arrayContaining(["json", "parquet"]));
    expect(macro?.last_modified).toBeTruthy();
    expect(Number(macro?.size_bytes)).toBeGreaterThan(0);
    expect(macro?.license).toEqual(expect.arrayContaining(["OECD-TERMS-DATA"]));
    expect(body.signals.key).toBe("exports/europaposten/news_signals.md");
    expect(response.headers.get("x-license")).toBe("open-data");
    expect(response.headers.get("x-data-source")).toContain("eu-data-lake");
    expect(response.headers.get("cache-control")).toBe("public, max-age=60");
    expect(body.catalog_name).toBe("eu_data_platform");
    expect(body.schemas.map((schema) => schema.name)).toEqual(["bronze", "silver", "gold"]);
    const gold = body.schemas.find((schema) => schema.name === "gold");
    expect(gold?.tables.map((table) => table.name)).toEqual(expect.arrayContaining(["eu_macro_panel"]));
    const bronze = body.schemas.find((schema) => schema.name === "bronze");
    expect((bronze?.tables.length ?? 0)).toBeGreaterThan(0);
    const silver = body.schemas.find((schema) => schema.name === "silver");
    expect((silver?.tables.length ?? 0)).toBeGreaterThan(0);
  });

  it("serves catalog/manifest.json from R2 when present", async () => {
    const manifest = {
      catalog_name: "eu_data_platform",
      generated_at: "2026-12-21T06:00:00Z",
      schemas: [
        {
          name: "bronze",
          description: "bronze",
          tables: [{ name: "raw_payloads", schema: "bronze", full_name: "eu_data_platform.bronze.raw_payloads", sample_rows: [{ source_id: "eurostat" }] }],
        },
        {
          name: "silver",
          description: "silver",
          tables: [{ name: "macro_observations", schema: "silver", full_name: "eu_data_platform.silver.macro_observations", sample_rows: [] }],
        },
        {
          name: "gold",
          description: "gold",
          tables: [{ name: "eu_macro_panel", schema: "gold", full_name: "eu_data_platform.gold.eu_macro_panel", sample_rows: [{ geo_iso2: "DK" }] }],
        },
      ],
    };
    const env = await makeEnv({
      "catalog/manifest.json": JSON.stringify(manifest),
    });
    const response = await fetchPath("/v1/catalog", env);
    const body = await response.json() as typeof manifest & { datasets: unknown[] };
    expect(response.status).toBe(200);
    expect(body.generated_at).toBe("2026-12-21T06:00:00Z");
    expect(body.schemas[0]?.tables[0]?.name).toBe("raw_payloads");
    expect(body.datasets.length).toBeGreaterThan(0);
  });
});

describe("marts preview, auth, json and csv", () => {
  it("returns at most 20 public preview rows without an API key", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?preview=true", env);
    const body = await response.json() as { row_count: number; rows: unknown[]; preview: boolean; limit: number };
    expect(response.status).toBe(200);
    expect(body.preview).toBe(true);
    expect(body.limit).toBe(20);
    expect(body.row_count).toBe(20);
    expect(body.rows).toHaveLength(20);
    expect(response.headers.get("x-preview")).toBe("true");
    expect(response.headers.get("x-plan")).toBe("preview");
    expect(response.headers.get("x-license")).toContain("EU-2011-833-EUROSTAT");
    expect(response.headers.get("cache-control")).toContain("public");
  });

  it("caps preview even when a larger limit is requested", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?preview=true&limit=50", env);
    const body = await response.json() as { row_count: number; limit: number };
    expect(body.limit).toBe(20);
    expect(body.row_count).toBe(20);
  });

  it("returns 404 when a Gold mart has not been exported to R2", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_energy_flows?preview=true", env);
    const body = await response.json() as { detail: string };
    expect(response.status).toBe(404);
    expect(body.detail).toMatch(/eu_energy_flows/);
  });

  it("serves full mart access without an API key", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel", env);
    const body = await response.json() as {
      preview: boolean;
      row_count: number;
      limit: number;
      meta: { license: string[]; open_access: boolean };
    };
    expect(response.status).toBe(200);
    expect(body.preview).toBe(false);
    expect(body.limit).toBe(1000);
    expect(body.row_count).toBeGreaterThan(20);
    expect(body.meta.open_access).toBe(true);
    expect(body.meta.license).toEqual(expect.arrayContaining(["EU-2011-833-EUROSTAT"]));
    expect(response.headers.get("x-plan")).toBe("public");
    expect(response.headers.get("cache-control")).toContain("public");
    expect(response.headers.get("x-license")).not.toBe("commercial-gold");
  });

  it("caps unauthenticated mart pages at 1000 rows", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?limit=5000", env);
    const body = await response.json() as { limit: number };
    expect(response.status).toBe(200);
    expect(body.limit).toBe(1000);
  });

  it("accepts country as an alias for the geo filter", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?preview=true&country=DK", env);
    const body = await response.json() as { rows: Array<{ geo_code: string }>; row_count: number };
    expect(response.status).toBe(200);
    expect(body.row_count).toBeGreaterThan(0);
    expect(body.rows.every((row) => row.geo_code === "DK")).toBe(true);
  });

  it("serves full JSON without requiring a registry key", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?geo=DK&limit=20", env);
    const body = await response.json() as {
      tenant_id: string | null;
      rows: Array<{ geo_code: string }>;
      row_count: number;
    };
    expect(response.status).toBe(200);
    expect(body.tenant_id).toBeNull();
    expect(body.row_count).toBeGreaterThan(0);
    expect(body.rows.every((row) => row.geo_code === "DK")).toBe(true);
    expect(response.headers.get("x-plan")).toBe("public");
    expect(response.headers.get("x-data-source")).toBe("exports/eu_macro_panel.json");
    expect(response.headers.get("x-flow-down-required")).toBe("true");
    expect(response.headers.get("cache-control")).toContain("public");
  });

  it("serves CSV extracts without an API key", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_macro_panel?format=csv", env);
    const csv = await response.text();
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/csv");
    expect(response.headers.get("x-plan")).toBe("public");
    expect(csv.split("\n")[0]).toContain("geo_code");
    expect(csv).toContain("DK");
  });

  it("returns 404 for an unknown mart", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/not_a_mart?preview=true", env);
    expect(response.status).toBe(404);
  });

  it("serves a public preview of the EU Transparency Register mart", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_lobby_register_summary?preview=true", env);
    const body = await response.json() as {
      mart: string;
      preview: boolean;
      row_count: number;
      rows: Array<{ organisation_id: string; _license_id: string }>;
    };
    expect(response.status).toBe(200);
    expect(body.mart).toBe("eu_lobby_register_summary");
    expect(body.preview).toBe(true);
    expect(body.row_count).toBeGreaterThan(0);
    expect(body.rows[0]?.organisation_id).toBe("org-dk-1");
    expect(response.headers.get("x-preview")).toBe("true");
    expect(response.headers.get("x-license")).toContain("EU-TR-REUSE");
  });

  it("serves a public preview of the EU sanctions summary mart", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/marts/eu_sanctions_summary?preview=true", env);
    const body = await response.json() as {
      mart: string;
      preview: boolean;
      row_count: number;
      rows: Array<{ programme: string; _license_id: string }>;
    };
    expect(response.status).toBe(200);
    expect(body.mart).toBe("eu_sanctions_summary");
    expect(body.preview).toBe(true);
    expect(body.row_count).toBeGreaterThan(0);
    expect(body.rows[0]?.programme).toBe("UKR");
    expect(response.headers.get("x-preview")).toBe("true");
    expect(response.headers.get("x-license")).toContain("EU-SANCTIONS-REUSE");
  });
});

describe("signals", () => {
  it("serves latest signals without an API key", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/signals/latest", env);
    expect(response.status).toBe(200);
    expect(response.headers.get("x-plan")).toBe("public");
  });

  it("serves markdown from exports/europaposten/news_signals.md", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/signals/latest", env);
    const markdown = await response.text();
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/markdown");
    expect(markdown).toContain("Nyhedstips til Europaposten");
    expect(response.headers.get("x-data-source")).toBe("exports/europaposten/news_signals.md");
  });

  it("serves JSON when format=json", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/signals/latest?format=json&preview=true", env);
    const body = await response.json() as { count: number; markdown: string };
    expect(response.status).toBe(200);
    expect(body.count).toBe(1);
    expect(body.markdown).toContain("Kildelinje");
  });
});

describe("ontology and datapackage", () => {
  it("serves ontology metadata", async () => {
    const env = await makeEnv({
      "catalog/ontology.json": JSON.stringify({
        ontology_version: "1.0.0",
        entities: [{ name: "dim_country" }],
      }),
    });
    const response = await fetchPath("/v1/ontology", env);
    const body = await response.json() as { ontology_version: string; entities: Array<{ name: string }> };
    expect(response.status).toBe(200);
    expect(body.ontology_version).toBe("1.0.0");
    expect(body.entities[0]?.name).toBe("dim_country");
  });

  it("serves the Frictionless datapackage", async () => {
    const env = await makeEnv({
      "catalog/datapackage.json": JSON.stringify({
        profile: "tabular-data-package",
        name: "eu-data-platform-gold",
        resources: [{ name: "eu_macro_panel" }],
      }),
    });
    const response = await fetchPath("/v1/datapackage.json", env);
    const body = await response.json() as { name: string; resources: Array<{ name: string }> };
    expect(response.status).toBe(200);
    expect(body.name).toBe("eu-data-platform-gold");
    expect(body.resources[0]?.name).toBe("eu_macro_panel");
  });
});

describe("routing", () => {
  it("returns 404 for unknown paths", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/does-not-exist", env);
    expect(response.status).toBe(404);
  });

  it("does not 404 the favicon request", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/favicon.ico", env);
    expect(response.status).toBe(204);
  });

  it("handles CORS preflight", async () => {
    const env = await makeEnv();
    const response = await fetchPath("/v1/catalog", env, { method: "OPTIONS" });
    expect(response.status).toBe(204);
    expect(response.headers.get("access-control-allow-headers")).toContain("X-API-Key");
  });
});


describe("open standards and security endpoints", () => {
  it("serves OpenAPI 3.1 specification at /openapi.json with security headers", async () => {
    const env: Env = { DATA_LAKE: new MemoryR2Bucket() as unknown as R2Bucket };
    const response = await worker.fetch(new Request("https://api.europaposten.dk/openapi.json"), env);
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("application/json");
    expect(response.headers.get("x-content-type-options")).toBe("nosniff");
    expect(response.headers.get("referrer-policy")).toBe("no-referrer");
    const body = (await response.json()) as { openapi: string; paths: Record<string, unknown> };
    expect(body.openapi).toBe("3.1.0");
    expect(body.paths["/v1/marts/{mart}"]).toBeDefined();
    expect(body.paths["/v1/datapackage.json"]).toBeDefined();
  });

  it("serves RFC 9116 security.txt at /.well-known/security.txt", async () => {
    const env: Env = { DATA_LAKE: new MemoryR2Bucket() as unknown as R2Bucket };
    const response = await worker.fetch(
      new Request("https://api.europaposten.dk/.well-known/security.txt"),
      env,
    );
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/plain");
    const text = await response.text();
    expect(text).toContain("Contact: mailto:");
    expect(text).toContain("Policy: https://github.com/europaposten/eu-data-platform/blob/main/SECURITY.md");
  });
});
