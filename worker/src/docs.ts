import { textResponse } from "./http";

const DOCS_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Open API &amp; Data Docs · eu_data_platform</title>
  <meta name="description" content="Open European public-data commons: Gold marts, ontology dimensions and catalog tables from Eurostat, ECB, DST, ENTSO-E, TED, the EU Transparency Register, EU sanctions and the European Parliament. No API key required.">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='%230e1318'/><path d='M8 20.5 16 8l8 12.5H8Z' fill='none' stroke='%2352a3f5' stroke-width='2'/><path d='M10 23h12' stroke='%2352a3f5' stroke-width='2'/></svg>">
  <style>
    :root {
      --canvas: #0e1318;
      --card: #141a21;
      --line: #26313c;
      --text: #f0f4f8;
      --muted: #c5d0dc;
      --blue: #52a3f5;
      --btn: #4299e0;
      --btn-hover: #52a7eb;
      --nav-active: #1c2d3d;
      --search: #182028;
      --badge: #28333f;
      --secondary: #1b232c;
      --secondary-line: #2d3a47;
      --secondary-hover: #24303c;
      --thead: #19222b;
      --cell: #202a34;
      --row-hover: #1b2530;
      --ok: #3dd68c;
      --avatar: #1f9d6c;
      --sans: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; }
    .skip-link {
      position: absolute; left: 8px; top: -40px; z-index: 100;
      background: #52a3f5; color: #0b141c; padding: 8px 12px; border-radius: 6px; font-weight: 650;
    }
    .skip-link:focus { top: 8px; }
    :focus-visible { outline: 2px solid #8ec5ff; outline-offset: 2px; }
    body {
      font-family: var(--sans);
      color: var(--text);
      background: var(--canvas);
      font-size: 13px;
      line-height: 1.5;
    }
    button, input, select, textarea { font: inherit; color: inherit; }
    button { cursor: pointer; }
    a { color: var(--blue); text-decoration: none; }
    a:hover { text-decoration: underline; }
    ::-webkit-scrollbar { width: 10px; height: 10px; }
    ::-webkit-scrollbar-track { background: #10161c; }
    ::-webkit-scrollbar-thumb { background: #2d3a47; border-radius: 8px; border: 2px solid #10161c; }
    .app { display: grid; grid-template-rows: 48px 1fr; height: 100%; background: var(--canvas); }
    header.top {
      display: grid;
      grid-template-columns: minmax(220px, 280px) 1fr auto;
      align-items: center;
      gap: 16px;
      padding: 0 14px 0 10px;
      background: var(--canvas);
      height: 48px;
    }
    .brand { display: flex; align-items: center; gap: 8px; min-width: 0; }
    .brand-lockup { display: flex; flex-direction: column; min-width: 0; line-height: 1.1; }
    .brand-lockup strong { font-size: 13.5px; font-weight: 650; letter-spacing: -0.01em; }
    .brand-lockup small { color: var(--muted); font-size: 10.5px; margin-top: 1px; }
    .icon-btn {
      width: 28px; height: 28px; padding: 0; border: 0; background: transparent;
      color: var(--muted); border-radius: 6px; display: inline-flex; align-items: center; justify-content: center;
    }
    .icon-btn:hover { background: #182028; color: var(--text); }
    .top-tabs { display: flex; gap: 6px; justify-self: center; }
    .top-tabs a {
      height: 32px; padding: 0 12px; border-radius: 6px; display: inline-flex; align-items: center;
      color: var(--muted); border: 1px solid transparent;
    }
    .top-tabs a:hover { background: #182028; color: var(--text); text-decoration: none; }
    .top-tabs a.active { background: var(--nav-active); color: var(--blue); border-color: #2d4d6b; }
    .top-right { display: flex; align-items: center; gap: 8px; }
    .live {
      display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: 12px;
      border: 1px solid var(--line); background: #141a21; border-radius: 999px; padding: 3px 10px;
    }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ok); }
    .btn {
      height: 32px; padding: 0 12px; border-radius: 6px; border: 1px solid var(--secondary-line);
      background: var(--secondary); color: var(--text); display: inline-flex; align-items: center; justify-content: center;
    }
    .btn:hover { background: var(--secondary-hover); text-decoration: none; }
    a.btn { text-decoration: none; }
    .btn.compact { height: 28px; padding: 0 10px; font-size: 12px; }
    .btn.primary { background: var(--btn); color: #0b141c; border-color: var(--btn); font-weight: 600; padding: 0 14px; }
    .btn.primary:hover { background: var(--btn-hover); border-color: var(--btn-hover); }
    .avatar {
      width: 28px; height: 28px; border-radius: 50%; background: var(--avatar); color: #fff;
      font-weight: 700; font-size: 13px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 28px;
    }
    .shell { display: grid; grid-template-columns: 200px 1fr; min-height: 0; background: var(--canvas); }
    .shell.nav-collapsed { grid-template-columns: 0 1fr; }
    .shell.nav-collapsed .nav { display: none; }
    .nav { background: var(--canvas); padding: 8px 10px 12px; overflow: auto; }
    .nav-btn {
      width: 100%; display: flex; align-items: center; gap: 8px; border: 0; background: transparent;
      color: var(--muted); text-align: left; padding: 7px 10px; border-radius: 8px; margin-bottom: 2px; text-decoration: none;
    }
    .nav-btn:hover { background: #182028; color: var(--text); text-decoration: none; }
    .nav-btn.active { background: var(--nav-active); color: var(--blue); }
    .nav-btn.active svg { color: var(--blue); }
    .nav-label { color: var(--muted); font-size: 11px; letter-spacing: 0.04em; text-transform: uppercase; padding: 12px 10px 6px; }
    main.workspace {
      background: var(--card); border: 1px solid var(--line); border-radius: 10px; min-width: 0;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22); margin: 0 8px 8px 0; overflow: auto; padding: 22px 28px 40px;
    }
    .hero { max-width: 920px; }
    .kicker { color: var(--blue); font-size: 12px; font-weight: 650; letter-spacing: 0.04em; text-transform: uppercase; margin: 0 0 8px; }
    h1 { margin: 0 0 10px; font-size: 28px; line-height: 1.2; letter-spacing: -0.02em; color: #fff; }
    h2 { margin: 0 0 8px; font-size: 18px; color: #fff; }
    h3 { margin: 0 0 6px; font-size: 14px; color: #fff; }
    .lead { color: var(--muted); font-size: 14px; max-width: 760px; margin: 0 0 16px; }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; margin: 0 0 18px; }
    .metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 8px 0 28px; }
    .metric-card, .source-card, .panel {
      background: #12181f; border: 1px solid var(--line); border-radius: 8px; padding: 14px;
    }
    .metric { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
    .muted { color: var(--muted); }
    section { margin: 0 0 32px; }
    .sources { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    .source-card p { margin: 0 0 8px; color: var(--muted); }
    .pills { display: flex; flex-wrap: wrap; gap: 6px; }
    .pill {
      font-family: var(--mono); font-size: 11px; border-radius: 999px; padding: 1px 8px;
      border: 1px solid #2d4d6b; background: var(--nav-active); color: var(--blue);
    }
    .table-scroll { overflow-x: auto; }
    table.data { width: 100%; border-collapse: collapse; background: #12181f; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
    table.data th, table.data td { border-bottom: 1px solid var(--cell); text-align: left; padding: 9px 12px; vertical-align: top; }
    table.data th { color: var(--muted); font-weight: 600; background: var(--thead); }
    table.data tr:hover td { background: var(--row-hover); }
    code, .mono { font-family: var(--mono); font-size: 12px; }
    .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 12px 0; }
    .toolbar label { color: var(--muted); }
    select {
      width: 100%; border: 1px solid var(--line); border-radius: 6px; padding: 0 10px;
      background: var(--search); color: var(--text); height: 34px;
    }
    .tabs { display: flex; gap: 18px; border-bottom: 1px solid var(--line); margin-top: 8px; }
    .tab { border: 0; background: transparent; padding: 8px 0; color: var(--muted); border-bottom: 2px solid transparent; }
    .tab.active { color: #fff; font-weight: 600; border-bottom-color: var(--blue); }
    pre.code {
      font-family: var(--mono); font-size: 12px; background: #12181f; border: 1px solid var(--line);
      border-radius: 8px; padding: 12px; overflow: auto; color: var(--text); margin: 10px 0 0; white-space: pre;
    }
    .code-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 10px; }
    .hidden { display: none !important; }
    .toast {
      position: fixed; left: 50%; top: 60px; transform: translateX(-50%);
      background: #1b232c; border: 1px solid var(--line); color: var(--text);
      border-radius: 8px; padding: 8px 12px; z-index: 50; box-shadow: 0 8px 24px rgba(0,0,0,0.35);
    }
    footer.page-foot { color: var(--muted); padding-top: 8px; }
    .drawer-backdrop { display: none; }
    @media (max-width: 980px) {
      .metrics, .sources { grid-template-columns: 1fr; }
      header.top { grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px; padding: 0 8px; }
      .top-tabs { display: none; }
      .shell, .shell.nav-collapsed { grid-template-columns: 1fr; }
      .nav {
        display: none;
        position: fixed;
        top: 56px;
        left: 8px;
        bottom: 8px;
        width: min(240px, calc(100vw - 16px));
        z-index: 15;
        background: var(--card);
        border: 1px solid var(--line);
        border-radius: 10px;
        box-shadow: 8px 0 24px rgba(0,0,0,0.45);
      }
      .nav.open { display: block; }
      .shell.nav-collapsed .nav { display: none; }
      .shell.nav-collapsed .nav.open { display: block; }
      .drawer-backdrop.open {
        display: block;
        position: fixed;
        inset: 48px 0 0 0;
        background: rgba(4, 8, 12, 0.55);
        z-index: 14;
        border: 0;
        padding: 0;
      }
      main.workspace { margin: 0 8px 8px; padding: 16px 14px 28px; }
      .brand-lockup small, .live { display: none; }
      h1 { font-size: 24px; }
    }
    @media (max-width: 640px) {
      .brand-lockup { display: none; }
    }
  </style>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="app">
    <header class="top">
      <div class="brand">
        <button class="icon-btn" id="toggle-nav" type="button" title="Hide menu" aria-label="Hide menu" aria-expanded="true" aria-controls="docs-nav">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2" y="2.5" width="12" height="11" rx="1.5"/><path d="M6 2.5v11"/></svg>
        </button>
        <a href="/" aria-label="Catalog Explorer" style="display:inline-flex">
          <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="6" fill="#141a21"></rect>
            <path d="M7 21.5 16 8l9 13.5H7Z" fill="none" stroke="#52a3f5" stroke-width="2"></path>
            <path d="M10 24h12" stroke="#52a3f5" stroke-width="2"></path>
          </svg>
        </a>
        <div class="brand-lockup">
          <strong>eu_data_platform</strong>
          <small>API &amp; Docs</small>
        </div>
      </div>
      <nav class="top-tabs" aria-label="Product">
        <a href="/">Catalog Explorer</a>
        <a class="active" href="/docs">API &amp; Docs</a>
      </nav>
      <div class="top-right">
        <div class="live"><span class="dot"></span> Live · R2</div>
        <a class="btn compact" href="/">Catalog Explorer</a>
        <a class="btn compact primary" href="#endpoints">Open API</a>
        <div class="avatar" title="Open data commons" aria-hidden="true">E</div>
      </div>
    </header>
    <div class="shell" id="shell">
      <nav class="nav" id="docs-nav" aria-label="Workspace">
        <div class="nav-label">Workspace</div>
        <a class="nav-btn" href="/">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v4c0 1.1 2.2 2 5 2s5-.9 5-2V4"/><path d="M3 8v4c0 1.1 2.2 2 5 2s5-.9 5-2V8"/></svg>
          Catalog Explorer
        </a>
        <a class="nav-btn active" href="/docs">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M5.2 4.2 2.5 8l2.7 3.8M10.8 4.2 13.5 8l-2.7 3.8M9 3.5 7 12.5"/></svg>
          API &amp; Docs
        </a>
        <div class="nav-label">On this page</div>
        <a class="nav-btn" href="#mission">Mission</a>
        <a class="nav-btn" href="#endpoints">Endpoints</a>
        <a class="nav-btn" href="#examples">Code examples</a>
        <a class="nav-btn" href="#licenses">Licenses</a>
      </nav>
      <button class="drawer-backdrop" id="drawer-backdrop" type="button" tabindex="-1" aria-label="Close menu"></button>
      <main class="workspace" id="main" tabindex="-1">
        <section class="hero" id="hero">
          <p class="kicker">Open European Public-Data Commons</p>
          <h1>Open API &amp; Data Docs</h1>
          <p class="lead">eu_data_platform publishes a daily lakehouse of European public data. Gold marts, ontology dimensions and catalog tables are open-access. No API key is required. Every row keeps upstream attribution and the source license.</p>
          <div class="actions">
            <a class="btn primary" href="/">Open Catalog Explorer</a>
            <a class="btn" href="/v1/catalog">GET /v1/catalog</a>
          </div>
          <div class="metrics">
            <article class="metric-card"><div class="muted">Gold tables</div><div class="metric">11</div><div class="muted">marts and ontology dimensions</div></article>
            <article class="metric-card"><div class="muted">Catalog</div><div class="metric">63</div><div class="muted">tables in total</div></article>
            <article class="metric-card"><div class="muted">Refresh</div><div class="metric">06:00</div><div class="muted">UTC, daily</div></article>
            <article class="metric-card"><div class="muted">Access</div><div class="metric">Open</div><div class="muted">no API key</div></article>
          </div>
        </section>

        <section id="mission">
          <h2>Open European Public-Data Commons</h2>
          <p class="lead">The commons republishes official European statistics and registers so researchers, journalists, civic technologists and public institutions can query the same Gold layer. Upstream publishers remain the source of truth.</p>
          <div class="sources">
            <article class="source-card">
              <h3>Eurostat</h3>
              <p>Macro, prices, demography, trade and energy series for EU-27, EFTA, candidate countries and EU aggregates.</p>
              <div class="pills"><span class="pill">eu_macro_panel</span><span class="pill">EU-2011-833-EUROSTAT</span></div>
            </article>
            <article class="source-card">
              <h3>ECB Data Portal</h3>
              <p>Euro-area rates, HICP and EUR reference rates. Raw figures stay unchanged; derived changes are labelled separately.</p>
              <div class="pills"><span class="pill">eu_macro_panel</span><span class="pill">ESCB-REUSE</span></div>
            </article>
            <article class="source-card">
              <h3>Danmarks Statistik</h3>
              <p>Danish StatBank tables used in the macro panel, with StatBank.dk attribution on each series.</p>
              <div class="pills"><span class="pill">eu_macro_panel</span><span class="pill">DST-FREE-REUSE</span></div>
            </article>
            <article class="source-card">
              <h3>ENTSO-E Transparency</h3>
              <p>CC BY 4.0 physical flows, day-ahead load forecasts and imbalance prices. Day-ahead electricity prices are excluded.</p>
              <div class="pills"><span class="pill">eu_energy_flows</span><span class="pill">CC-BY-4.0-ENTSOE</span></div>
            </article>
            <article class="source-card">
              <h3>TED</h3>
              <p>Recent EU and Danish public procurement notices, plus country and CPV summaries.</p>
              <div class="pills"><span class="pill">ted_dk_eu_tenders</span><span class="pill">EU-TED-REUSE</span></div>
            </article>
            <article class="source-card">
              <h3>EU Transparency Register</h3>
              <p>Registered organisations, declared lobby spend, FTEs and European Parliament accreditations.</p>
              <div class="pills"><span class="pill">eu_lobby_register_summary</span><span class="pill">EU-TR-REUSE</span></div>
            </article>
            <article class="source-card">
              <h3>EU Sanctions</h3>
              <p>Financial sanctions summaries by programme and entity type, including recent additions.</p>
              <div class="pills"><span class="pill">eu_sanctions_summary</span><span class="pill">EU-SANCTIONS-REUSE</span></div>
            </article>
            <article class="source-card">
              <h3>European Parliament</h3>
              <p>Plenary votes and Danish MEP vote splits from the European Parliament Open Data Portal.</p>
              <div class="pills"><span class="pill">eu_parliament_votes</span><span class="pill">EP-ODP-REUSE</span></div>
            </article>
          </div>
        </section>

        <section id="endpoints">
          <h2>Live public endpoints</h2>
          <p class="lead">Base URL: <code>https://api.europaposten.dk</code>. All listed endpoints are open. Default mart pages return up to 1000 rows. Catalog Explorer previews use <code>preview=true</code> and stay capped at 20 rows.</p>
          <div class="table-scroll">
            <table class="data">
              <thead>
                <tr><th>Endpoint</th><th>Access</th><th>Description</th></tr>
              </thead>
              <tbody>
                <tr><td><code>GET /v1/health</code></td><td>Open</td><td>Worker and R2 status.</td></tr>
                <tr><td><code>GET /v1/catalog</code></td><td>Open</td><td>Unity Catalog-style manifest for bronze, silver and gold.</td></tr>
                <tr><td><code>GET /v1/ontology</code></td><td>Open</td><td>Machine-readable EU ontology: country codes, organisation resolution and cross-source bridges.</td></tr>
                <tr><td><code>GET /v1/datapackage.json</code></td><td>Open</td><td>Frictionless Data Package with Gold schemas, licenses, attribution and ENTSO-E A44 exclusion flags.</td></tr>
                <tr><td><code>GET /v1/marts/{mart}</code></td><td>Open</td><td>Gold mart extract in JSON or CSV. Default <code>limit=1000</code>, maximum 1000 rows per request.</td></tr>
                <tr><td><code>GET /v1/marts/{mart}?preview=true</code></td><td>Open</td><td>Catalog Explorer preview, maximum 20 rows.</td></tr>
                <tr><td><code>GET /v1/signals/latest</code></td><td>Open</td><td>Latest daily news signals as markdown or JSON.</td></tr>
                <tr><td><code>GET /openapi.json</code></td><td>Open</td><td>Machine-readable OpenAPI 3.1 specification for all public endpoints.</td></tr>
                <tr><td><code>GET /.well-known/security.txt</code></td><td>Open</td><td>RFC 9116 vulnerability disclosure metadata.</td></tr>
              </tbody>
            </table>
          </div>
          <p class="muted" style="margin-top:12px">Query parameters: <code>country</code> (alias for <code>geo</code>, for example <code>DK</code>), <code>format=csv|json</code>, <code>limit</code>, <code>offset</code>, <code>date_from</code>, <code>date_to</code>, <code>preview=true</code>. Responses include <code>X-License</code>, <code>X-Data-License</code> and <code>X-Flow-Down-Required</code>.</p>
        </section>

        <section id="examples">
          <h2>Copyable examples</h2>
          <p class="lead">Pick a Gold mart. The snippets call the open API with no credentials.</p>
          <div class="toolbar">
            <label for="mart-select">Gold mart</label>
            <select id="mart-select" style="max-width:280px">
              <option value="eu_macro_panel">eu_macro_panel</option>
              <option value="eu_energy_flows">eu_energy_flows</option>
              <option value="eu_parliament_votes">eu_parliament_votes</option>
              <option value="ted_dk_eu_tenders">ted_dk_eu_tenders</option>
              <option value="ted_procurement_summary">ted_procurement_summary</option>
              <option value="eu_lobby_register_summary">eu_lobby_register_summary</option>
              <option value="eu_sanctions_summary">eu_sanctions_summary</option>
              <option value="news_signals">news_signals</option>
              <option value="dim_country">dim_country</option>
              <option value="dim_organization">dim_organization</option>
              <option value="bridge_org_signals">bridge_org_signals</option>
            </select>
          </div>
          <div class="tabs" role="tablist" aria-label="Code examples">
            <button class="tab active" type="button" role="tab" id="tab-curl" data-snippet="curl" aria-selected="true" aria-controls="snippet">curl</button>
            <button class="tab" type="button" role="tab" id="tab-python" data-snippet="python" aria-selected="false" aria-controls="snippet">Python (requests / pandas)</button>
            <button class="tab" type="button" role="tab" id="tab-duckdb" data-snippet="duckdb" aria-selected="false" aria-controls="snippet">DuckDB / SQL</button>
          </div>
          <div class="code-head">
            <span class="muted" id="snippet-label">curl</span>
            <button class="btn compact" id="copy-snippet" type="button">Copy code</button>
          </div>
          <pre class="code" id="snippet" role="tabpanel" aria-labelledby="tab-curl"></pre>
        </section>

        <section id="licenses">
          <h2>Upstream attribution and code license</h2>
          <p class="lead">Redistribute Gold rows with the upstream license and attribution that travel on each record. OECD rows set <code>_flow_down_required = true</code> and keep the OECD citation.</p>
          <div class="table-scroll">
            <table class="data">
              <thead>
                <tr><th>Source</th><th>License</th><th>Attribution</th></tr>
              </thead>
              <tbody>
                <tr><td>Eurostat</td><td><code>EU-2011-833-EUROSTAT</code></td><td>Eurostat dataset code, DOI and access date.</td></tr>
                <tr><td>ECB</td><td><code>ESCB-REUSE</code></td><td><code>Source: ECB statistics.</code></td></tr>
                <tr><td>Danmarks Statistik</td><td><code>DST-FREE-REUSE</code></td><td><code>StatBank.dk/&lt;table&gt;</code></td></tr>
                <tr><td>EEA</td><td><code>CC-BY-4.0</code> / <code>CC-BY-4.0-EEA</code></td><td>European Environment Agency, CC BY 4.0.</td></tr>
                <tr><td>OECD</td><td><code>OECD-TERMS-DATA</code></td><td>OECD citation with flow-down to downstream users.</td></tr>
                <tr><td>ENTSO-E</td><td><code>CC-BY-4.0-ENTSOE</code></td><td>ENTSO-E Transparency Platform, CC BY 4.0 articles only.</td></tr>
                <tr><td>TED</td><td><code>EU-TED-REUSE</code></td><td>Tenders Electronic Daily.</td></tr>
                <tr><td>EU Transparency Register</td><td><code>EU-TR-REUSE</code> / <code>CC-BY-4.0</code></td><td>EU Transparency Register.</td></tr>
                <tr><td>EU Sanctions</td><td><code>EU-SANCTIONS-REUSE</code> / <code>CC-BY-4.0</code></td><td>EU Sanctions Map / Financial Sanctions Files.</td></tr>
                <tr><td>European Parliament</td><td><code>EP-ODP-REUSE</code></td><td>European Parliament Open Data Portal.</td></tr>
              </tbody>
            </table>
          </div>
          <p class="lead" style="margin-top:16px">Platform source code is licensed under the Apache License 2.0. Data remain under the upstream open-data licenses listed above. See the repository <code>LICENSE</code> file.</p>
        </section>
        <footer class="page-foot">eu_data_platform · Open European Public-Data Commons · <a href="/">Catalog Explorer</a> · <a href="/v1/catalog">/v1/catalog</a> · Apache-2.0</footer>
      </main>
    </div>
  </div>
  <div class="toast hidden" id="toast" role="status"></div>
  <script>
    (function () {
      var PUBLIC_API = "https://api.europaposten.dk";
      var martSelect = document.getElementById("mart-select");
      var snippetEl = document.getElementById("snippet");
      var snippetLabel = document.getElementById("snippet-label");
      var toastEl = document.getElementById("toast");
      var toastTimer = 0;
      var activeSnippet = "curl";

      function showToast(message) {
        toastEl.textContent = message;
        toastEl.classList.remove("hidden");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toastEl.classList.add("hidden"); }, 1600);
      }
      function copyText(value) {
        var done = function () { showToast("Copied"); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          return navigator.clipboard.writeText(value).then(done).catch(function () { showToast("Could not copy"); });
        }
        var area = document.createElement("textarea");
        area.value = value;
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        area.remove();
        done();
        return Promise.resolve();
      }
      function snippets(mart) {
        var preview = PUBLIC_API + "/v1/marts/" + mart + "?preview=true";
        var full = PUBLIC_API + "/v1/marts/" + mart + "?country=DK&limit=100&format=json";
        var csv = PUBLIC_API + "/v1/marts/" + mart + "?country=DK&limit=100&offset=0&format=csv";
        return {
          curl: [
            'curl "' + PUBLIC_API + '/v1/health"',
            'curl "' + PUBLIC_API + '/v1/catalog"',
            'curl "' + PUBLIC_API + '/v1/ontology"',
            'curl "' + PUBLIC_API + '/v1/datapackage.json"',
            'curl "' + preview + '"',
            'curl "' + full + '"',
            'curl "' + csv + '"',
            'curl "' + PUBLIC_API + '/v1/signals/latest?format=json"'
          ].join("\\n"),
          python: [
            "import requests",
            "import pandas as pd",
            "",
            "response = requests.get(",
            '    "' + PUBLIC_API + "/v1/marts/" + mart + '",',
            '    params={"country": "DK", "limit": 100, "offset": 0, "format": "json"},',
            "    timeout=30,",
            ")",
            "response.raise_for_status()",
            'df = pd.DataFrame(response.json()["rows"])',
            "print(df.head())"
          ].join("\\n"),
          duckdb: [
            "INSTALL httpfs;",
            "LOAD httpfs;",
            "",
            "SELECT *",
            "FROM read_json_auto('" + full + "');",
            "",
            "SELECT *",
            "FROM read_csv_auto('" + csv + "');"
          ].join("\\n")
        };
      }
      function renderSnippet() {
        var pack = snippets(martSelect.value);
        snippetEl.textContent = pack[activeSnippet];
        snippetLabel.textContent = activeSnippet === "python" ? "Python (requests / pandas)" : activeSnippet === "duckdb" ? "DuckDB / SQL" : "curl";
      }

      function docsDrawerOpen() {
        return document.getElementById("docs-nav").classList.contains("open");
      }
      function setDocsDrawer(open) {
        var nav = document.getElementById("docs-nav");
        var toggle = document.getElementById("toggle-nav");
        var backdrop = document.getElementById("drawer-backdrop");
        var mobile = window.matchMedia("(max-width: 980px)").matches;
        nav.classList.toggle("open", open);
        if (backdrop) backdrop.classList.toggle("open", open);
        toggle.setAttribute("aria-expanded", open || !mobile ? "true" : "false");
        toggle.setAttribute("aria-label", mobile ? (open ? "Close menu" : "Open menu") : "Hide menu");
        if (open && mobile) {
          var first = nav.querySelector("a");
          if (first) first.focus();
        }
      }
      document.getElementById("toggle-nav").addEventListener("click", function () {
        if (window.matchMedia("(max-width: 980px)").matches) {
          setDocsDrawer(!docsDrawerOpen());
          return;
        }
        document.getElementById("shell").classList.toggle("nav-collapsed");
        var collapsed = document.getElementById("shell").classList.contains("nav-collapsed");
        document.getElementById("toggle-nav").setAttribute("aria-expanded", collapsed ? "false" : "true");
        document.getElementById("toggle-nav").setAttribute("aria-label", collapsed ? "Show menu" : "Hide menu");
      });
      document.getElementById("drawer-backdrop").addEventListener("click", function () {
        setDocsDrawer(false);
        document.getElementById("toggle-nav").focus();
      });
      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && docsDrawerOpen()) {
          setDocsDrawer(false);
          document.getElementById("toggle-nav").focus();
        }
      });
      document.querySelectorAll(".nav a").forEach(function (link) {
        link.addEventListener("click", function () {
          if (window.matchMedia("(max-width: 980px)").matches) setDocsDrawer(false);
        });
      });
      if (window.matchMedia("(max-width: 980px)").matches) setDocsDrawer(false);
      window.matchMedia("(max-width: 980px)").addEventListener("change", function () {
        setDocsDrawer(false);
      });
      martSelect.addEventListener("change", renderSnippet);
      var snippetTabs = Array.prototype.slice.call(document.querySelectorAll(".tab"));
      function selectSnippetTab(tab) {
        activeSnippet = tab.getAttribute("data-snippet");
        snippetTabs.forEach(function (item) {
          var selected = item === tab;
          item.classList.toggle("active", selected);
          item.setAttribute("aria-selected", selected ? "true" : "false");
          item.tabIndex = selected ? 0 : -1;
        });
        snippetEl.setAttribute("aria-labelledby", tab.id);
        renderSnippet();
      }
      snippetTabs.forEach(function (tab, index) {
        tab.tabIndex = tab.classList.contains("active") ? 0 : -1;
        tab.addEventListener("click", function () { selectSnippetTab(tab); });
        tab.addEventListener("keydown", function (event) {
          var next = index;
          if (event.key === "ArrowRight") next = (index + 1) % snippetTabs.length;
          else if (event.key === "ArrowLeft") next = (index - 1 + snippetTabs.length) % snippetTabs.length;
          else if (event.key === "Home") next = 0;
          else if (event.key === "End") next = snippetTabs.length - 1;
          else return;
          event.preventDefault();
          selectSnippetTab(snippetTabs[next]);
          snippetTabs[next].focus();
        });
      });
      document.getElementById("copy-snippet").addEventListener("click", function () {
        copyText(snippetEl.textContent);
      });
      renderSnippet();
    })();
  </script>
</body>
</html>
`;

export function handleDocs(): Response {
  return textResponse(DOCS_HTML, 200, {
    license: "Apache-2.0",
    source: "eu-data-api",
    plan: "public",
    cacheControl: "public, max-age=60",
    contentType: "text/html; charset=utf-8",
  });
}

export function handlePricingRedirect(): Response {
  return new Response(null, {
    status: 301,
    headers: {
      Location: "/docs",
      "Cache-Control": "public, max-age=3600",
    },
  });
}
