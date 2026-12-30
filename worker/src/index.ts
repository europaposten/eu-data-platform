import type { Env } from "./env";
import { handleCatalog } from "./catalog";
import { handleDatapackage } from "./datapackage";
import { handleHealth } from "./health";
import { errorResponse, preflight } from "./http";
import { handleDocs, handlePricingRedirect } from "./docs";
import { handleLanding } from "./landing";
import { handleMart } from "./marts";
import { handleOntology } from "./ontology";
import { handleOpenApi } from "./openapi";
import { handleSecurityTxt } from "./security";
import { guideRecord, renderForAiHtml, renderForAiTxt, renderLlms, renderLlmsFull } from "./guide";
import { textResponse } from "./http";
import { handleSignals } from "./signals";

function methodNotAllowed(): Response {
  return errorResponse(405, "Method not allowed");
}

export async function handleRequest(
  request: Request,
  env: Env,
  ctx?: ExecutionContext,
): Promise<Response> {
  if (request.method === "OPTIONS") {
    return preflight();
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    return methodNotAllowed();
  }

  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, "") || "/";

  try {
    if (path === "/") {
      return handleLanding();
    }
    if (path === "/pricing") {
      return handlePricingRedirect();
    }
    if (path === "/llms.txt" || path === "/llms-full.txt" || path === "/for-ai.txt") {
      const body =
        path === "/llms.txt"
          ? renderLlms(url.origin)
          : path === "/llms-full.txt"
            ? renderLlmsFull(url.origin)
            : renderForAiTxt(url.origin);
      return textResponse(body, 200, {
        license: "open-data",
        source: "eu-data-api",
        plan: "public",
        cacheControl: "public, max-age=3600",
        contentType: "text/plain; charset=utf-8",
      });
    }
    if (path === "/for-ai") {
      return textResponse(renderForAiHtml(url.origin), 200, {
        license: "open-data",
        source: "eu-data-api",
        plan: "public",
        cacheControl: "public, max-age=3600",
        contentType: "text/html; charset=utf-8",
      });
    }
    if (path === "/for-ai.json") {
      return textResponse(JSON.stringify(guideRecord(url.origin), null, 2) + "\n", 200, {
        license: "open-data",
        source: "eu-data-api",
        plan: "public",
        cacheControl: "public, max-age=3600",
        contentType: "application/json; charset=utf-8",
      });
    }
    if (path === "/docs") {
      return handleDocs();
    }
    if (path === "/openapi.json") {
      return handleOpenApi();
    }
    if (path === "/.well-known/security.txt") {
      return handleSecurityTxt();
    }
    if (path === "/favicon.ico") {
      return new Response(null, {
        status: 204,
        headers: { "Cache-Control": "public, max-age=86400" },
      });
    }
    if (path === "/v1/health" || path === "/health") {
      return handleHealth(env);
    }
    if (path === "/v1/catalog") {
      return handleCatalog(env);
    }
    if (path === "/v1/ontology") {
      return handleOntology(env);
    }
    if (path === "/v1/datapackage.json") {
      return handleDatapackage(env);
    }
    if (path === "/v1/signals/latest") {
      return handleSignals(request, env);
    }
    const martMatch = path.match(/^\/v1\/marts\/([a-z0-9_]+)$/i);
    if (martMatch) {
      // Cache API: serve repeat GETs (e.g. previews) without re-reading
      // and re-parsing the whole mart file from R2 on every request.
      // Only successful GET responses are cached; the body/format is
      // unchanged, only Cache-Control is set on the cached copy.
      if (request.method !== "GET" || typeof caches === "undefined") {
        return handleMart(request, env, martMatch[1]);
      }
      const cache = caches.default;
      const cached = await cache.match(request);
      if (cached) {
        return cached;
      }
      const response = await handleMart(request, env, martMatch[1]);
      if (!response.ok) {
        return response;
      }
      const cacheable = new Response(response.body, response);
      cacheable.headers.set(
        "Cache-Control",
        "public, s-maxage=3600, stale-while-revalidate=86400",
      );
      const put = cache.put(request, cacheable.clone()).catch(() => undefined);
      if (ctx) {
        ctx.waitUntil(put);
      } else {
        await put;
      }
      return cacheable;
    }
    return errorResponse(404, "Not found");
  } catch (error) {
    const message = error instanceof Error ? error.message : "Internal error";
    console.error(JSON.stringify({ level: "error", message, path }));
    return errorResponse(500, "Internal error");
  }
}

export default {
  async fetch(request: Request, env: Env, ctx?: ExecutionContext): Promise<Response> {
    const response = await handleRequest(request, env, ctx);
    if (request.method === "HEAD") {
      return new Response(null, { status: response.status, headers: response.headers });
    }
    return response;
  },
} satisfies ExportedHandler<Env>;
