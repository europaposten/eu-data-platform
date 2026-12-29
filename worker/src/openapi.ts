import { jsonResponse } from "./http";

const OPENAPI_SPEC = {
  openapi: "3.1.0",
  info: {
    title: "eu-data-platform Open API",
    version: "0.3.0",
    summary: "Open European public-data lakehouse and commons API",
    description:
      "Read-only open-access REST API serving license-attributed European public statistics, EU ontology dimensions, Frictionless Data Package metadata and daily news signals from Eurostat, ECB, Danmarks Statistik, European Parliament Open Data, EEA, OECD, ENTSO-E, TED, the EU Transparency Register and EU Financial Sanctions. No API key is required.",
    license: {
      name: "Apache-2.0",
      identifier: "Apache-2.0",
      url: "https://www.apache.org/licenses/LICENSE-2.0",
    },
    contact: {
      name: "eu-data-platform maintainers",
      url: "https://github.com/europaposten/eu-data-platform/issues",
    },
  },
  servers: [
    {
      url: "https://api.europaposten.dk",
      description: "Public Cloudflare Worker API",
    },
  ],
  paths: {
    "/v1/health": {
      get: {
        operationId: "getHealth",
        summary: "Worker and storage health status",
        responses: {
          "200": {
            description: "Service health status",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    status: { type: "string", example: "ok" },
                    worker: { type: "string", example: "eu-data-api" },
                    r2_available: { type: "boolean" },
                    checked_at: { type: "string", format: "date-time" },
                  },
                },
              },
            },
          },
        },
      },
    },
    "/v1/catalog": {
      get: {
        operationId: "getCatalog",
        summary: "Catalog manifest for Bronze, Silver and Gold tables",
        responses: {
          "200": {
            description: "Catalog manifest JSON with schemas, lineage and sample rows",
            content: {
              "application/json": {
                schema: { type: "object" },
              },
            },
          },
        },
      },
    },
    "/v1/ontology": {
      get: {
        operationId: "getOntology",
        summary: "Lightweight EU ontology metadata",
        description:
          "Describes shared Gold dimensions (dim_country, dim_organization) and cross-source bridge tables (bridge_org_signals).",
        responses: {
          "200": {
            description: "Ontology metadata JSON",
            content: {
              "application/json": {
                schema: { type: "object" },
              },
            },
          },
        },
      },
    },
    "/v1/datapackage.json": {
      get: {
        operationId: "getDataPackage",
        summary: "Frictionless Data Package descriptor for published Gold tables",
        description:
          "Machine-readable Frictionless Data Package with schemas, upstream sources, SPDX/source license identifiers, attribution strings and non-commercial exclusion flags.",
        responses: {
          "200": {
            description: "Frictionless Data Package JSON",
            content: {
              "application/json": {
                schema: { type: "object" },
              },
            },
          },
        },
      },
    },
    "/v1/marts/{mart}": {
      get: {
        operationId: "getMart",
        summary: "Query a published Gold mart in JSON or CSV",
        parameters: [
          {
            name: "mart",
            in: "path",
            required: true,
            description: "Gold mart or dimension table name",
            schema: {
              type: "string",
              enum: [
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
              ],
            },
          },
          {
            name: "country",
            in: "query",
            required: false,
            description: "Optional ISO-2 country filter (e.g. DK, DE, FR)",
            schema: { type: "string" },
          },
          {
            name: "format",
            in: "query",
            required: false,
            description: "Response format",
            schema: { type: "string", enum: ["json", "csv"], default: "json" },
          },
          {
            name: "limit",
            in: "query",
            required: false,
            description: "Maximum rows to return (1..1000)",
            schema: { type: "integer", minimum: 1, maximum: 1000, default: 1000 },
          },
          {
            name: "offset",
            in: "query",
            required: false,
            description: "Row offset for pagination",
            schema: { type: "integer", minimum: 0, default: 0 },
          },
          {
            name: "preview",
            in: "query",
            required: false,
            description: "If true, returns at most 20 sample rows",
            schema: { type: "boolean", default: false },
          },
        ],
        responses: {
          "200": {
            description: "Gold mart rows with license headers (X-Data-License, X-Flow-Down-Required)",
            headers: {
              "X-Data-License": {
                description: "Applicable data license identifier(s)",
                schema: { type: "string" },
              },
              "X-Data-Source": {
                description: "Upstream data source identifier",
                schema: { type: "string" },
              },
              "X-Flow-Down-Required": {
                description: "Whether downstream redistributors must pass through attribution/terms (e.g. OECD)",
                schema: { type: "string", enum: ["true", "false"] },
              },
            },
            content: {
              "application/json": { schema: { type: "object" } },
              "text/csv": { schema: { type: "string" } },
            },
          },
          "404": { description: "Unknown mart name" },
        },
      },
    },
    "/v1/signals/latest": {
      get: {
        operationId: "getLatestSignals",
        summary: "Latest daily news signals",
        parameters: [
          {
            name: "format",
            in: "query",
            required: false,
            schema: { type: "string", enum: ["json", "markdown"], default: "json" },
          },
        ],
        responses: {
          "200": {
            description: "Latest news signals in JSON or Markdown",
            content: {
              "application/json": { schema: { type: "object" } },
              "text/markdown": { schema: { type: "string" } },
            },
          },
        },
      },
    },
    "/openapi.json": {
      get: {
        operationId: "getOpenApiSpec",
        summary: "OpenAPI 3.1 specification for this API",
        responses: {
          "200": {
            description: "OpenAPI 3.1 JSON document",
            content: {
              "application/json": { schema: { type: "object" } },
            },
          },
        },
      },
    },
    "/.well-known/security.txt": {
      get: {
        operationId: "getSecurityTxt",
        summary: "RFC 9116 vulnerability disclosure metadata",
        responses: {
          "200": {
            description: "Plain-text security.txt document",
            content: {
              "text/plain": { schema: { type: "string" } },
            },
          },
        },
      },
    },
  },
} as const;

export function handleOpenApi(): Response {
  return jsonResponse(OPENAPI_SPEC, 200, {
    license: "Apache-2.0",
    source: "eu-data-api",
    plan: "public",
    cacheControl: "public, max-age=3600",
    contentType: "application/json; charset=utf-8",
  });
}
