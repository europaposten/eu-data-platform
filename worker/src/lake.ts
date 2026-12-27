import { GOLD_MARTS, isGoldMart, type GoldMart } from "./licenses";

export interface ListedObject {
  key: string;
  size: number;
  uploaded: string;
}

export interface MartLocation {
  name: string;
  jsonKey?: string;
  csvKey?: string;
  parquetKey?: string;
  deltaPrefix?: string;
  lastModified: string | null;
  size: number;
  formats: string[];
  keys: string[];
}

const MART_FILE = /^(exports|gold)\/([a-z0-9_]+)\.(json|csv|parquet)$/i;
const DELTA_PREFIX = /^gold\/([a-z0-9_]+)\//i;

export async function listPrefix(
  bucket: R2Bucket,
  prefix: string,
): Promise<ListedObject[]> {
  const objects: ListedObject[] = [];
  let cursor: string | undefined;
  do {
    const page = await bucket.list({ prefix, cursor, limit: 1000 });
    for (const object of page.objects) {
      objects.push({
        key: object.key,
        size: object.size,
        uploaded: object.uploaded.toISOString(),
      });
    }
    cursor = page.truncated ? page.cursor : undefined;
  } while (cursor);
  return objects;
}

export async function lakeReachable(bucket: R2Bucket): Promise<boolean> {
  try {
    await bucket.list({ limit: 1 });
    return true;
  } catch {
    return false;
  }
}

function later(current: string | null, candidate: string): string {
  if (!current || candidate > current) {
    return candidate;
  }
  return current;
}

export async function discoverMarts(bucket: R2Bucket): Promise<MartLocation[]> {
  const listed = [
    ...(await listPrefix(bucket, "exports/")),
    ...(await listPrefix(bucket, "gold/")),
  ];
  const byName = new Map<string, MartLocation>();

  const ensure = (name: string): MartLocation => {
    const existing = byName.get(name);
    if (existing) {
      return existing;
    }
    const created: MartLocation = {
      name,
      lastModified: null,
      size: 0,
      formats: [],
      keys: [],
    };
    byName.set(name, created);
    return created;
  };

  for (const object of listed) {
    const fileMatch = object.key.match(MART_FILE);
    if (fileMatch) {
      const name = fileMatch[2];
      const format = fileMatch[3].toLowerCase();
      if (!isGoldMart(name) && !name.startsWith("eu_") && !name.startsWith("ted_") && name !== "news_signals") {
        continue;
      }
      const mart = ensure(name);
      mart.keys.push(object.key);
      mart.size += object.size;
      mart.lastModified = later(mart.lastModified, object.uploaded);
      if (!mart.formats.includes(format)) {
        mart.formats.push(format);
      }
      if (format === "json" && (!mart.jsonKey || object.key.startsWith("exports/"))) {
        mart.jsonKey = object.key;
      }
      if (format === "csv" && (!mart.csvKey || object.key.startsWith("exports/"))) {
        mart.csvKey = object.key;
      }
      if (format === "parquet" && (!mart.parquetKey || object.key.startsWith("exports/"))) {
        mart.parquetKey = object.key;
      }
      continue;
    }
    const deltaMatch = object.key.match(DELTA_PREFIX);
    if (deltaMatch && isGoldMart(deltaMatch[1])) {
      const mart = ensure(deltaMatch[1]);
      mart.deltaPrefix = `gold/${deltaMatch[1]}/`;
      mart.keys.push(object.key);
      mart.size += object.size;
      mart.lastModified = later(mart.lastModified, object.uploaded);
      if (object.key.endsWith(".parquet") && !mart.formats.includes("delta")) {
        mart.formats.push("delta");
      }
    }
  }

  for (const name of GOLD_MARTS) {
    ensure(name);
  }

  return [...byName.values()].sort((a, b) => a.name.localeCompare(b.name));
}

export function candidateKeys(name: string, format: "json" | "csv"): string[] {
  return [
    `exports/${name}.${format}`,
    `gold/${name}.${format}`,
    `exports/gold/${name}.${format}`,
  ];
}

export async function firstExisting(
  bucket: R2Bucket,
  keys: string[],
): Promise<R2ObjectBody | null> {
  for (const key of keys) {
    const object = await bucket.get(key);
    if (object) {
      return object;
    }
  }
  return null;
}

// Module-level parse cache (per isolate): a mart JSON payload is only
// re-downloaded and re-parsed when the R2 object's etag changes, so
// repeat/preview requests avoid JSON-parsing the whole mart file.
// Keyed by source_key; capped so a warm isolate cannot grow unbounded.
const MAX_PARSED_MARTS = 16;
const parsedMartCache = new Map<string, { etag: string; payload: unknown }>();

function rememberParsedMart(
  sourceKey: string,
  etag: string,
  payload: unknown,
): void {
  parsedMartCache.delete(sourceKey);
  parsedMartCache.set(sourceKey, { etag, payload });
  while (parsedMartCache.size > MAX_PARSED_MARTS) {
    const oldest = parsedMartCache.keys().next().value;
    if (oldest === undefined) {
      break;
    }
    parsedMartCache.delete(oldest);
  }
}

export async function loadMartJson(
  bucket: R2Bucket,
  name: string,
): Promise<{ key: string; payload: unknown } | null> {
  for (const key of candidateKeys(name, "json")) {
    // Head first: cheap etag check before downloading/parsing the body.
    // Optional call keeps test doubles without head() working.
    const head = await bucket.head?.(key);
    if (head === null) {
      continue;
    }
    if (head) {
      const cached = parsedMartCache.get(key);
      if (cached && cached.etag === head.etag) {
        rememberParsedMart(key, cached.etag, cached.payload);
        return { key, payload: cached.payload };
      }
    }
    const object = await bucket.get(key);
    if (!object) {
      continue;
    }
    const payload: unknown = await object.json();
    if (object.etag) {
      rememberParsedMart(key, object.etag, payload);
    }
    return { key: object.key, payload };
  }
  return null;
}

export const SIGNALS_KEYS = [
  "exports/europaposten/news_signals.md",
  "exports/news_signals.md",
  "gold/europaposten/news_signals.md",
];

export type { GoldMart };
