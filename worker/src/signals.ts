import type { Env } from "./env";
import { errorResponse, jsonResponse, textResponse, wantsPreview } from "./http";
import { firstExisting, SIGNALS_KEYS } from "./lake";

function markdownToJson(markdown: string): Record<string, unknown> {
  const lines = markdown.split(/\r?\n/);
  const updated = lines.find((line) => line.startsWith("Opdateret:"))?.replace("Opdateret:", "").trim() ?? null;
  const sections: Array<Record<string, string>> = [];
  let current: Record<string, string> | null = null;
  for (const line of lines) {
    const heading = line.match(/^##\s+\d+\.\s+(.*)$/);
    if (heading) {
      if (current) {
        sections.push(current);
      }
      current = { headline_da: heading[1] };
      continue;
    }
    if (!current) {
      continue;
    }
    const bullet = line.match(/^-\s+([^:]+):\s+(.*)$/);
    if (bullet) {
      current[bullet[1].toLowerCase()] = bullet[2];
    }
  }
  if (current) {
    sections.push(current);
  }
  const sourceLine =
    lines.find((line) => line.startsWith("Kildelinje:"))?.replace("Kildelinje:", "").trim() ?? "";
  return {
    generated_at: updated,
    format: "json",
    count: sections.length,
    signals: sections,
    markdown,
    meta: {
      attribution: sourceLine,
      license: ["EU-2011-833-EUROSTAT"],
      flow_down_required: false,
      source_key: "exports/europaposten/news_signals.md",
    },
  };
}

export async function handleSignals(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const preview = wantsPreview(url);
  const plan = preview ? "preview" : "public";

  const object = await firstExisting(env.DATA_LAKE, SIGNALS_KEYS);
  if (!object) {
    return errorResponse(404, "Latest news signals are not available in eu-data-lake", plan);
  }
  const markdown = await object.text();
  const format = (url.searchParams.get("format") || "markdown").toLowerCase();
  const headers = {
    license: "EU-2011-833-EUROSTAT",
    source: object.key,
    plan,
    flowDown: false,
    preview,
    cacheControl: "public, max-age=60",
  };

  if (format === "json") {
    return jsonResponse(markdownToJson(markdown), 200, {
      ...headers,
      contentType: "application/json; charset=utf-8",
    });
  }
  if (format !== "markdown" && format !== "md" && format !== "text") {
    return errorResponse(400, "format must be markdown or json", plan);
  }
  return textResponse(markdown, 200, {
    ...headers,
    contentType: "text/markdown; charset=utf-8",
  });
}
