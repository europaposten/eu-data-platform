import type { Env } from "./env";
import { jsonResponse } from "./http";
import { lakeReachable } from "./lake";

export async function handleHealth(env: Env): Promise<Response> {
  const bindingPresent = Boolean(env.DATA_LAKE);
  const r2Available = bindingPresent ? await lakeReachable(env.DATA_LAKE) : false;
  const ok = bindingPresent && r2Available;
  return jsonResponse(
    {
      status: ok ? "ok" : "degraded",
      worker: "eu-data-api",
      r2_binding: bindingPresent ? "DATA_LAKE" : null,
      r2_available: r2Available,
      bucket: "eu-data-lake",
      checked_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
    },
    ok ? 200 : 503,
    {
      license: "none",
      source: "r2://eu-data-lake",
      plan: "public",
      cacheControl: "no-store",
      contentType: "application/json; charset=utf-8",
    },
  );
}
