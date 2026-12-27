import type { Env } from "./env";

export interface ApiKeyRecord {
  key_id: string;
  customer: string;
  tenant_id: string;
  tier: string;
  salt: string;
  key_hash: string;
  scopes: string[];
  active: boolean;
}

export interface Principal {
  keyId: string;
  tenantId: string;
  customer: string;
  tier: string;
  scopes: string[];
}

const TIER_ALIASES: Record<string, string> = {
  media: "editorial",
  editorial: "editorial",
  pro: "pro",
  enterprise: "enterprise",
};

export function extractApiKey(request: Request): string | null {
  const headerKey = request.headers.get("X-API-Key");
  if (headerKey && headerKey.trim()) {
    return headerKey.trim();
  }
  const authorization = request.headers.get("Authorization");
  if (!authorization) {
    return null;
  }
  const [scheme, ...rest] = authorization.split(" ");
  const token = rest.join(" ").trim();
  if (scheme.toLowerCase() === "bearer" && token) {
    return token;
  }
  return null;
}

export async function sha256Hex(material: string): Promise<string> {
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(material),
  );
  return [...new Uint8Array(digest)]
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

export async function hashKey(raw: string, salt?: string | null): Promise<string> {
  const material = salt ? `${salt}:${raw}` : raw;
  return sha256Hex(material);
}

export function timingSafeEqual(left: string, right: string): boolean {
  const encoder = new TextEncoder();
  const a = encoder.encode(left);
  const b = encoder.encode(right);
  const length = Math.max(a.length, b.length);
  let mismatch = a.length === b.length ? 0 : 1;
  for (let i = 0; i < length; i += 1) {
    mismatch |= (a[i] ?? 0) ^ (b[i] ?? 0);
  }
  return mismatch === 0;
}

export function normalizeTier(tier: string | undefined): string {
  const key = (tier || "editorial").trim().toLowerCase();
  return TIER_ALIASES[key] || "editorial";
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  return null;
}

function parseScopes(value: unknown, tier: string): string[] {
  if (Array.isArray(value)) {
    return value.map(String);
  }
  if (typeof value === "string" && value.trim()) {
    try {
      const parsed = JSON.parse(value) as unknown;
      if (Array.isArray(parsed)) {
        return parsed.map(String);
      }
    } catch {
      return value.split(",").map((part) => part.trim()).filter(Boolean);
    }
  }
  if (tier === "enterprise") {
    return [
      "catalog:read",
      "signals:read",
      "marts:read",
      "marts:export",
      "charts:read",
      "datasets:read",
      "sharing:read",
    ];
  }
  if (tier === "pro") {
    return [
      "catalog:read",
      "signals:read",
      "marts:read",
      "marts:export",
      "charts:read",
      "datasets:read",
    ];
  }
  return ["catalog:read", "signals:read", "marts:read", "charts:read", "datasets:read"];
}

export function parseRegistryPayload(payload: unknown): ApiKeyRecord[] {
  const records: ApiKeyRecord[] = [];
  const root = asRecord(payload);
  const items: unknown[] = Array.isArray(payload)
    ? payload
    : Array.isArray(root?.keys)
      ? (root?.keys as unknown[])
      : [];

  if (root && items.length === 0) {
    for (const [maybeRaw, value] of Object.entries(root)) {
      const entry = asRecord(value);
      if (!entry) {
        continue;
      }
      if (typeof entry.key_hash === "string") {
        items.push(entry);
        continue;
      }
      if (typeof entry.api_key === "string" || maybeRaw.startsWith("eudp_") || maybeRaw.length > 8) {
        items.push({ ...entry, api_key: entry.api_key ?? maybeRaw });
      }
    }
  }

  for (const item of items) {
    const data = asRecord(item);
    if (!data) {
      continue;
    }
    const tier = normalizeTier(
      typeof data.tier === "string"
        ? data.tier
        : typeof data.plan === "string"
          ? data.plan
          : "editorial",
    );
    const keyHash = typeof data.key_hash === "string" ? data.key_hash : "";
    const raw = typeof data.api_key === "string" ? data.api_key : typeof data.key === "string" ? data.key : "";
    records.push({
      key_id: String(data.key_id || keyHash.slice(0, 16) || raw.slice(0, 12) || "unknown"),
      customer: String(data.customer || data.tenant_id || "unknown"),
      tenant_id: String(data.tenant_id || data.customer || "unknown"),
      tier,
      salt: typeof data.salt === "string" ? data.salt : "",
      key_hash: keyHash,
      scopes: parseScopes(data.scopes, tier),
      active: data.active === undefined ? true : Boolean(data.active),
      ...(raw ? { raw_key: raw } : {}),
    } as ApiKeyRecord & { raw_key?: string });
  }
  return records;
}

async function recordsFromR2(bucket: R2Bucket): Promise<ApiKeyRecord[]> {
  const object = await bucket.get("keys/registry.json");
  if (!object) {
    return [];
  }
  try {
    return parseRegistryPayload(await object.json());
  } catch {
    return [];
  }
}

function recordsFromSecret(secret: string | undefined): ApiKeyRecord[] {
  if (!secret || !secret.trim()) {
    return [];
  }
  try {
    return parseRegistryPayload(JSON.parse(secret) as unknown);
  } catch {
    return [];
  }
}

export async function loadKeyRecords(env: Env): Promise<ApiKeyRecord[]> {
  const merged = new Map<string, ApiKeyRecord>();
  for (const record of await recordsFromR2(env.DATA_LAKE)) {
    merged.set(record.key_id, record);
  }
  for (const record of recordsFromSecret(env.API_KEYS_JSON)) {
    merged.set(record.key_id, record);
  }
  return [...merged.values()];
}

async function recordMatches(raw: string, record: ApiKeyRecord): Promise<boolean> {
  const withRaw = record as ApiKeyRecord & { raw_key?: string };
  if (withRaw.raw_key && timingSafeEqual(withRaw.raw_key, raw)) {
    return true;
  }
  if (!record.key_hash) {
    return false;
  }
  const salted = await hashKey(raw, record.salt || null);
  if (timingSafeEqual(salted, record.key_hash)) {
    return true;
  }
  if (record.salt) {
    const unsalted = await hashKey(raw);
    if (timingSafeEqual(unsalted, record.key_hash)) {
      return true;
    }
  }
  return false;
}

export async function authenticate(
  env: Env,
  rawKey: string | null,
): Promise<{ principal: Principal } | { error: string; status: number }> {
  if (!rawKey) {
    return { error: "Missing API key", status: 401 };
  }
  const records = await loadKeyRecords(env);
  for (const record of records) {
    if (await recordMatches(rawKey, record)) {
      if (!record.active) {
        return { error: "API key revoked", status: 403 };
      }
      return {
        principal: {
          keyId: record.key_id,
          tenantId: record.tenant_id,
          customer: record.customer,
          tier: record.tier,
          scopes: record.scopes,
        },
      };
    }
  }
  return { error: "Invalid API key", status: 401 };
}
