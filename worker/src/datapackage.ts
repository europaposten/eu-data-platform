import type { Env } from "./env";
import { jsonResponse } from "./http";
import { GOLD_MARTS } from "./licenses";

const FALLBACK_PACKAGE = {
  profile: "tabular-data-package",
  name: "eu-data-platform-gold",
  title: "eu_data_platform Gold marts",
  homepage: "https://api.europaposten.dk",
  resources: GOLD_MARTS.map((name) => ({
    name,
    path: `gold/${name}.json`,
    profile: "tabular-data-resource",
  })),
  exclusions: {
    entsoe_day_ahead_prices: {
      article: "12.1.d",
      document_type: "A44",
      published_in_gold: false,
    },
  },
};

export async function handleDatapackage(env: Env): Promise<Response> {
  const object =
    (await env.DATA_LAKE.get("catalog/datapackage.json")) ||
    (await env.DATA_LAKE.get("datapackage.json"));
  let payload: unknown = FALLBACK_PACKAGE;
  if (object) {
    try {
      payload = await object.json();
    } catch {
      payload = FALLBACK_PACKAGE;
    }
  }
  return jsonResponse(payload, 200, {
    license: "open-data",
    source: object ? object.key : "eu-data-api",
    plan: "public",
    flowDown: true,
    cacheControl: "public, max-age=60",
    contentType: "application/json; charset=utf-8",
  });
}
