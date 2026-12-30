import { describe, expect, it } from "vitest";
import worker from "../src/index";
import type { Env } from "../src/env";

const env = {} as Env;

function get(path: string, host = "api.europaposten.dk"): Promise<Response> {
  return worker.fetch(new Request(`https://${host}${path}`), env);
}

describe("site guide", () => {
  it("serves a short llms.txt", async () => {
    const response = await get("/llms.txt");
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("text/plain");
    const text = await response.text();
    expect(text.startsWith("# eu_data_platform API")).toBe(true);
    expect(text.split("\n").length).toBeLessThanOrEqual(60);
    for (const needle of ["/v1/catalog", "/v1/marts/", "/v1/ontology", "/v1/datapackage.json", "CC BY 4.0", "No API key", "/for-ai.json"]) {
      expect(text).toContain(needle);
    }
  });

  it("serves a valid structured record", async () => {
    const response = await get("/for-ai.json");
    expect(response.status).toBe(200);
    expect(response.headers.get("content-type")).toContain("application/json");
    const data = JSON.parse(await response.text());
    expect(data.access.api_key_required).toBe(false);
    expect(data.datasets.length).toBe(11);
    expect(data.endpoints.some((e: { path: string }) => e.path === "/v1/marts/{mart}")).toBe(true);
    expect(data.records.llms_txt).toBe("https://api.europaposten.dk/llms.txt");
  });

  it("serves the guide page and the full guide", async () => {
    for (const path of ["/for-ai", "/for-ai/"]) {
      const response = await get(path);
      expect(response.status).toBe(200);
      expect(response.headers.get("content-type")).toContain("text/html");
      expect(await response.text()).toContain("/v1/marts/eu_macro_panel");
    }
    const full = await get("/llms-full.txt");
    expect(full.status).toBe(200);
    expect(await full.text()).toContain("## Full plain-text record");
  });

  it("serves the plain-text record and uses the request host", async () => {
    const response = await get("/for-ai.txt", "api.theeuropost.eu");
    expect(response.status).toBe(200);
    const text = await response.text();
    expect(text).toContain("https://api.theeuropost.eu/");
    const json = await (await get("/for-ai.json", "api.theeuropost.eu")).json() as { url: string };
    expect(json.url).toBe("https://api.theeuropost.eu/");
  });
});
