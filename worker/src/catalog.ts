import {
  buildFallbackCatalog,
  isCatalogManifest,
  type CatalogManifest,
} from "./catalog-fallback";
import type { Env } from "./env";
import { jsonResponse } from "./http";
import { discoverMarts, listPrefix } from "./lake";
import { MART_META, SOURCE_LICENSES, isGoldMart } from "./licenses";

async function loadUnityCatalog(env: Env): Promise<CatalogManifest> {
  const object = await env.DATA_LAKE.get("catalog/manifest.json");
  if (object) {
    try {
      const payload = await object.json();
      if (isCatalogManifest(payload)) {
        return payload;
      }
    } catch {
      // Fall through to the live Gold/Bronze/Silver fallback.
    }
  }
  return buildFallbackCatalog(env.DATA_LAKE);
}

async function legacyCatalog(env: Env): Promise<Record<string, unknown>> {
  const marts = await discoverMarts(env.DATA_LAKE);
  const extras = [
    ...(await listPrefix(env.DATA_LAKE, "exports/europaposten/")),
    ...(await listPrefix(env.DATA_LAKE, "keys/")),
  ];

  const datasets = marts
    .filter((mart) => isGoldMart(mart.name) || mart.keys.length > 0)
    .map((mart) => {
      const meta = isGoldMart(mart.name) ? MART_META[mart.name] : null;
      return {
        dataset: mart.name,
        name: mart.name,
        description: meta?.description ?? "Lake object discovered in eu-data-lake",
        last_modified: mart.lastModified,
        size_bytes: mart.size,
        formats: mart.formats.length > 0 ? mart.formats : ["json", "csv"],
        keys: mart.keys,
        license: meta?.licenses ?? ["open-data"],
        sources: meta?.sources ?? [],
        flow_down_required: meta?.flowDownRequired ?? false,
        filters: meta?.filters ?? ["format"],
        open_access: true,
        preview_url: `/v1/marts/${mart.name}?preview=true`,
      };
    });

  const signals = extras.find((object) => object.key.endsWith("news_signals.md"));
  return {
    storage: "r2",
    bucket: "eu-data-lake",
    binding: "DATA_LAKE",
    datasets,
    marts: datasets,
    sources: SOURCE_LICENSES,
    artifacts: extras.map((object) => ({
      key: object.key,
      size_bytes: object.size,
      last_modified: object.uploaded,
    })),
    signals: signals
      ? {
          key: signals.key,
          last_modified: signals.uploaded,
          size_bytes: signals.size,
          latest_url: "/v1/signals/latest",
        }
      : { key: "exports/europaposten/news_signals.md", latest_url: "/v1/signals/latest" },
    license: {
      open_access: true,
      oecd_flow_down_required: true,
      entsoe_day_ahead_prices_blocked: true,
    },
  };
}

export async function handleCatalog(env: Env): Promise<Response> {
  const [manifest, legacy] = await Promise.all([loadUnityCatalog(env), legacyCatalog(env)]);
  const payload = {
    ...manifest,
    ...legacy,
    catalog_name: manifest.catalog_name,
    generated_at: manifest.generated_at,
    schemas: manifest.schemas,
  };

  return jsonResponse(payload, 200, {
    license: "open-data",
    source: "r2://eu-data-lake",
    plan: "public",
    flowDown: true,
    cacheControl: "public, max-age=60",
    contentType: "application/json; charset=utf-8",
  });
}
