import type { Env } from "./env";
import { jsonResponse } from "./http";

const FALLBACK_ONTOLOGY = {
  ontology_version: "1.0.0",
  title: "eu_data_platform lightweight EU ontology",
  open_access: true,
  endpoints: {
    ontology: "/v1/ontology",
    datapackage: "/v1/datapackage.json",
    catalog: "/v1/catalog",
    dim_country: "/v1/marts/dim_country",
    dim_organization: "/v1/marts/dim_organization",
    bridge_org_signals: "/v1/marts/bridge_org_signals",
  },
  entities: [
    { name: "dim_country", primary_key: "country_key" },
    { name: "dim_organization", primary_key: "org_id" },
  ],
  relationships: [{ name: "bridge_org_signals", from: "dim_organization.org_id" }],
  match_policy: {
    method: "deterministic_normalized_name_and_identifier",
    fuzzy_matching: false,
  },
};

export async function handleOntology(env: Env): Promise<Response> {
  const object =
    (await env.DATA_LAKE.get("catalog/ontology.json")) ||
    (await env.DATA_LAKE.get("ontology.json"));
  let payload: unknown = FALLBACK_ONTOLOGY;
  if (object) {
    try {
      payload = await object.json();
    } catch {
      payload = FALLBACK_ONTOLOGY;
    }
  }
  return jsonResponse(payload, 200, {
    license: "Apache-2.0",
    source: object ? object.key : "eu-data-api",
    plan: "public",
    flowDown: false,
    cacheControl: "public, max-age=60",
    contentType: "application/json; charset=utf-8",
  });
}
