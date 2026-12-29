export const CORS_HEADERS: Record<string, string> = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Authorization, Content-Type, X-API-Key",
  "Access-Control-Expose-Headers":
    "X-License, X-Data-License, X-Data-Source, X-Plan, X-Flow-Down-Required, X-Preview, Cache-Control",
};

export interface DataHeaders {
  license: string;
  source: string;
  plan: string;
  flowDown?: boolean;
  preview?: boolean;
  cacheControl: string;
  contentType: string;
  extra?: Record<string, string>;
}

export function jsonResponse(
  body: unknown,
  status: number,
  headers: DataHeaders,
): Response {
  return new Response(JSON.stringify(body, null, 2), {
    status,
    headers: buildHeaders(headers),
  });
}

export function textResponse(
  body: string,
  status: number,
  headers: DataHeaders,
): Response {
  return new Response(body, {
    status,
    headers: buildHeaders(headers),
  });
}

export function errorResponse(
  status: number,
  detail: string,
  plan = "anonymous",
): Response {
  return jsonResponse(
    { detail },
    status,
    {
      license: "none",
      source: "eu-data-lake",
      plan,
      cacheControl: "no-store",
      contentType: "application/json; charset=utf-8",
    },
  );
}

export function preflight(): Response {
  return new Response(null, {
    status: 204,
    headers: {
      ...CORS_HEADERS,
      "Cache-Control": "public, max-age=86400",
    },
  });
}

export function buildHeaders(headers: DataHeaders): Headers {
  const result = new Headers({
    ...CORS_HEADERS,
    "Content-Type": headers.contentType,
    "Cache-Control": headers.cacheControl,
    "X-License": headers.license,
    "X-Data-License": headers.license,
    "X-Data-Source": headers.source,
    "X-Plan": headers.plan,
    "X-Flow-Down-Required": headers.flowDown ? "true" : "false",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  });
  if (headers.preview) {
    result.set("X-Preview", "true");
  }
  if (headers.extra) {
    for (const [key, value] of Object.entries(headers.extra)) {
      result.set(key, value);
    }
  }
  return result;
}

export function wantsPreview(url: URL): boolean {
  const value = (url.searchParams.get("preview") || "").toLowerCase();
  return value === "true" || value === "1" || value === "yes";
}
