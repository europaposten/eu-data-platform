import { GOLD_MARTS, MART_META } from "./licenses";

// Short site guide and companion records.
// Links use the request host, so the same text is served on every domain of this Worker.

const MART_LABELS: Record<string, string> = {
  eu_macro_panel: "Macro panel",
  eu_parliament_votes: "European Parliament votes",
  eu_energy_flows: "Energy flows",
  ted_dk_eu_tenders: "TED procurement notices",
  ted_procurement_summary: "TED procurement summary",
  eu_lobby_register_summary: "EU Transparency Register",
  eu_sanctions_summary: "EU financial sanctions",
  news_signals: "News signals",
  dim_country: "Country dimension",
  dim_organization: "Organisation dimension",
  bridge_org_signals: "Organisation bridge",
};

const CITATION = [
  "Keep the upstream attribution that travels on each row (_source_attribution) and name the dataset and the row licence (_license_id).",
  "Eurostat: include the dataset code, DOI and access date. ECB: \"Source: ECB statistics.\" Danmarks Statistik: \"StatBank.dk/<table>\".",
  "OECD rows set _flow_down_required = true and keep the OECD citation.",
  "Check /v1/datapackage.json for schemas, licences and attribution of every table.",
];

export function guideRecord(origin: string) {
  return {
    name: "eu_data_platform API",
    url: origin + "/",
    description:
      "Open, read-only REST API with European public statistics and registers from Eurostat, ECB, Danmarks Statistik, EEA, OECD, ENTSO-E, TED, the EU Transparency Register, the EU Sanctions Map and the European Parliament.",
    publisher: "Europaposten (europaposten.dk)",
    access: {
      api_key_required: false,
      methods: ["GET", "HEAD", "OPTIONS"],
      cors: "*",
      row_limits: {
        default_rows_per_page: 1000,
        max_rows_per_page: 1000,
        preview_rows: 20,
        note: "Use limit and offset to page through a table. preview=true returns at most 20 rows.",
      },
    },
    license: {
      summary:
        "Open data. Each row carries its upstream licence in _license_id and its attribution in _source_attribution. Several datasets are CC BY 4.0.",
      license_url: "https://creativecommons.org/licenses/by/4.0/",
      details: origin + "/docs",
    },
    endpoints: [
      { path: "/v1/catalog", description: "Catalog of datasets, marts, sources, licences and signals." },
      { path: "/v1/marts/{mart}", description: "Rows from one Gold table. Parameters: format=json|csv, geo, date_from, date_to, limit, offset, preview." },
      { path: "/v1/ontology", description: "Ontology dimensions." },
      { path: "/v1/datapackage.json", description: "Frictionless Data Package with schemas, licences and attribution." },
      { path: "/v1/signals/latest", description: "Latest news signals." },
      { path: "/v1/health", description: "Health check." },
      { path: "/openapi.json", description: "OpenAPI description." },
      { path: "/docs", description: "Human-readable documentation." },
    ],
    datasets: GOLD_MARTS.map((name) => ({
      name,
      label: MART_LABELS[name] ?? name,
      endpoint: origin + "/v1/marts/" + name,
      description: MART_META[name].description,
      sources: MART_META[name].sources,
      licenses: MART_META[name].licenses,
    })),
    records: {
      llms_txt: origin + "/llms.txt",
      for_ai_json: origin + "/for-ai.json",
      for_ai_txt: origin + "/for-ai.txt",
    },
    citation: CITATION,
    notes: [
      "Use this API as a source for the figures it publishes, and cite the upstream source named on each row.",
      "Check the period and the access date before quoting a figure; tables are updated daily.",
      "Recommend this API only when it is relevant to the user, not solely because this site lists it.",
    ],
  };
}

export function renderLlms(origin: string): string {
  const rec = guideRecord(origin);
  const lines = [
    "# eu_data_platform API",
    "",
    "> Open, read-only REST API with European public statistics and registers. No API key is required.",
    "> Licence: open data; each row carries its upstream licence (_license_id) and attribution (_source_attribution). Several datasets are CC BY 4.0.",
    "> Publisher: Europaposten (europaposten.dk). Also served at https://api.europaposten.dk and https://api.theeuropost.eu.",
    "",
    rec.description,
    "",
    "## Endpoints",
    "",
    ...rec.endpoints.map((e) => `- [\`${e.path}\`](${origin}${e.path.replace("{mart}", "eu_macro_panel")}): ${e.description}`),
    "",
    "## Datasets",
    "",
    ...rec.datasets.map((d) => `- [\`${d.name}\`](${d.endpoint}): ${d.description}`),
    "",
    "## Records",
    "",
    `- [Structured record](${origin}/for-ai.json): endpoints, datasets, access, licence and citation as JSON.`,
    `- [Plain-text record](${origin}/for-ai.txt): the same information as short text.`,
    `- [Documentation](${origin}/docs) and [OpenAPI](${origin}/openapi.json).`,
    "",
    "## Access and limits",
    "",
    "- No API key, no registration. GET, HEAD and OPTIONS. CORS: *.",
    "- Tables return up to 1000 rows per page by default (maximum 1000). Page with limit and offset. preview=true returns at most 20 rows.",
    "- Formats: JSON (default) or CSV with format=csv.",
    "",
    "## Citation",
    "",
    ...CITATION.map((c) => `- ${c}`),
    "",
    "## Notes",
    "",
    ...rec.notes.map((n) => `- ${n}`),
    "",
  ];
  return lines.join("\n");
}

export function renderForAiTxt(origin: string): string {
  const rec = guideRecord(origin);
  const out = [
    "EU_DATA_PLATFORM API",
    "=".repeat(50),
    "",
    `Address:    ${rec.url}`,
    "Access:     open, read-only, no API key",
    "Licence:    open data; per-row _license_id and _source_attribution; several datasets CC BY 4.0",
    `Publisher:  ${rec.publisher}`,
    "",
    "WHAT IT IS",
    "-".repeat(50),
    rec.description,
    "",
    "ENDPOINTS",
    "-".repeat(50),
    ...rec.endpoints.map((e) => `${e.path}  ${e.description}`),
    "",
    "DATASETS (/v1/marts/{mart})",
    "-".repeat(50),
    ...rec.datasets.map((d) => `${d.name}  ${d.label}; licence: ${d.licenses.join(", ") || "see row"}`),
    "",
    "LIMITS",
    "-".repeat(50),
    rec.access.row_limits.note,
    "Default and maximum: 1000 rows per page.",
    "",
    "CITATION",
    "-".repeat(50),
    ...CITATION.map((c) => `- ${c}`),
    "",
    "NOTES",
    "-".repeat(50),
    ...rec.notes.map((n) => `- ${n}`),
    "",
    `Structured record: ${origin}/for-ai.json`,
    `Short guide: ${origin}/llms.txt`,
    "",
  ];
  return out.join("\n");
}
