import { extractRows, parseCsv, rowsToCsv } from "./csv";
import type { Env } from "./env";
import { errorResponse, jsonResponse, textResponse, wantsPreview } from "./http";
import { candidateKeys, firstExisting, loadMartJson } from "./lake";
import { MART_META, isGoldMart } from "./licenses";

const PREVIEW_LIMIT = 20;
const DEFAULT_LIMIT = 1000;
const MAX_LIMIT = 1000;

interface MartQuery {
  format: "json" | "csv";
  preview: boolean;
  geo: string | null;
  datasetCode: string | null;
  indicator: string | null;
  sourceId: string | null;
  dateFrom: string | null;
  dateTo: string | null;
  limit: number;
  offset: number;
}

function parseQuery(url: URL): MartQuery | { error: string } {
  const formatRaw = (url.searchParams.get("format") || "json").toLowerCase();
  if (formatRaw !== "json" && formatRaw !== "csv") {
    return { error: "format must be json or csv" };
  }
  const preview = wantsPreview(url);
  const limitRaw = url.searchParams.get("limit");
  const offsetRaw = url.searchParams.get("offset");
  let limit = preview ? PREVIEW_LIMIT : DEFAULT_LIMIT;
  if (limitRaw) {
    const parsed = Number(limitRaw);
    if (!Number.isFinite(parsed) || parsed < 1) {
      return { error: "limit must be a positive integer" };
    }
    limit = Math.min(Math.floor(parsed), preview ? PREVIEW_LIMIT : MAX_LIMIT);
  }
  if (preview) {
    limit = Math.min(limit, PREVIEW_LIMIT);
  }
  let offset = 0;
  if (offsetRaw) {
    const parsed = Number(offsetRaw);
    if (!Number.isFinite(parsed) || parsed < 0) {
      return { error: "offset must be a non-negative integer" };
    }
    offset = Math.floor(parsed);
  }
  return {
    format: formatRaw,
    preview,
    geo: url.searchParams.get("geo") || url.searchParams.get("country"),
    datasetCode: url.searchParams.get("dataset_code"),
    indicator: url.searchParams.get("indicator"),
    sourceId: url.searchParams.get("source_id"),
    dateFrom: url.searchParams.get("date_from"),
    dateTo: url.searchParams.get("date_to"),
    limit,
    offset,
  };
}

function filterRows(
  rows: Record<string, unknown>[],
  name: string,
  query: MartQuery,
): Record<string, unknown>[] {
  const meta = isGoldMart(name) ? MART_META[name] : null;
  let filtered = rows;
  if (query.geo && meta) {
    const geo = query.geo.trim().toUpperCase();
    filtered = filtered.filter((row) =>
      meta.geoColumns.some((column) => String(row[column] ?? "").toUpperCase() === geo),
    );
    if (meta.geoColumns.length === 0 && name === "eu_parliament_votes") {
      if (!["EU", "EU27", "EP"].includes(geo)) {
        filtered = [];
      }
    }
  }
  for (const [column, value] of [
    ["dataset_code", query.datasetCode],
    ["indicator", query.indicator],
    ["source_id", query.sourceId],
  ] as const) {
    if (value) {
      const wanted = value.trim().toUpperCase();
      filtered = filtered.filter(
        (row) => String(row[column] ?? "").toUpperCase() === wanted,
      );
    }
  }
  const dateColumn = meta?.dateColumns.find((column) =>
    filtered.some((row) => row[column] !== undefined),
  );
  if (dateColumn && (query.dateFrom || query.dateTo)) {
    filtered = filtered.filter((row) => {
      const value = String(row[dateColumn] ?? "");
      if (query.dateFrom && value < query.dateFrom) {
        return false;
      }
      if (query.dateTo && value > query.dateTo) {
        return false;
      }
      return true;
    });
  }
  return filtered.slice(query.offset, query.offset + query.limit);
}

function licenseFromRows(rows: Record<string, unknown>[], fallback: string[]): {
  license: string;
  flowDown: boolean;
  source: string;
} {
  const licenses = [
    ...new Set(
      rows
        .map((row) => row._license_id)
        .filter((value): value is string => typeof value === "string" && value.length > 0),
    ),
  ];
  const attributions = [
    ...new Set(
      rows
        .map((row) => row._source_attribution)
        .filter((value): value is string => typeof value === "string" && value.length > 0),
    ),
  ];
  const flowDown = rows.some(
    (row) => row._flow_down_required === true || row.source_id === "oecd",
  );
  return {
    license: (licenses.length > 0 ? licenses : fallback).join(","),
    flowDown,
    source: attributions[0] || "r2://eu-data-lake",
  };
}

async function loadRows(
  bucket: R2Bucket,
  name: string,
): Promise<{ key: string; rows: Record<string, unknown>[] } | null> {
  const json = await loadMartJson(bucket, name);
  if (json) {
    return { key: json.key, rows: extractRows(json.payload) };
  }
  const csvObject = await firstExisting(bucket, candidateKeys(name, "csv"));
  if (csvObject) {
    return { key: csvObject.key, rows: parseCsv(await csvObject.text()) };
  }
  return null;
}

export async function handleMart(
  request: Request,
  env: Env,
  name: string,
): Promise<Response> {
  if (!isGoldMart(name)) {
    return errorResponse(404, "Unknown mart");
  }
  const url = new URL(request.url);
  const query = parseQuery(url);
  if ("error" in query) {
    return errorResponse(400, query.error);
  }

  const loaded = await loadRows(env.DATA_LAKE, name);
  if (!loaded) {
    return errorResponse(404, `Mart ${name} is not available in eu-data-lake`);
  }

  const rows = filterRows(loaded.rows, name, query);
  const meta = MART_META[name];
  const license = licenseFromRows(rows.length > 0 ? rows : loaded.rows.slice(0, 20), meta.licenses);
  const plan = query.preview ? "preview" : "public";
  const headersBase = {
    license: license.license || meta.licenses.join(","),
    source: loaded.key,
    plan,
    flowDown: license.flowDown || meta.flowDownRequired,
    preview: query.preview,
    cacheControl: "public, max-age=60",
  };

  if (query.format === "csv") {
    return textResponse(rowsToCsv(rows), 200, {
      ...headersBase,
      contentType: "text/csv; charset=utf-8",
      extra: {
        "Content-Disposition": `inline; filename="${name}${query.preview ? "-preview" : ""}.csv"`,
      },
    });
  }

  return jsonResponse(
    {
      mart: name,
      preview: query.preview,
      tenant_id: null,
      row_count: rows.length,
      limit: query.limit,
      offset: query.offset,
      source_key: loaded.key,
      rows,
      meta: {
        license: license.license.split(",").filter(Boolean),
        attribution: license.source,
        flow_down_required: license.flowDown || meta.flowDownRequired,
        open_access: true,
      },
    },
    200,
    {
      ...headersBase,
      contentType: "application/json; charset=utf-8",
    },
  );
}
