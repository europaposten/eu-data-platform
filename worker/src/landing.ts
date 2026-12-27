import { textResponse } from "./http";

const LANDING_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Catalog Explorer · eu_data_platform</title>
  <meta name="description" content="Catalog Explorer for the open European public-data commons: bronze, silver and gold tables with columns, lineage and sample rows.">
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
      --row-selected: #1d2d3d;
      --search: #182028;
      --tree-input: #11171d;
      --tree-line: #283440;
      --bar: #1b232c;
      --badge: #28333f;
      --secondary: #1b232c;
      --secondary-line: #2d3a47;
      --secondary-hover: #24303c;
      --thead: #19222b;
      --cell: #202a34;
      --row-hover: #1b2530;
      --dot: #8b7cf7;
      --ok: #3dd68c;
      --avatar: #1f9d6c;
      --coral: #ff6b6b;
      --sans: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; }
    .skip-link {
      position: absolute;
      left: 8px;
      top: -40px;
      z-index: 100;
      background: #52a3f5;
      color: #0b141c;
      padding: 8px 12px;
      border-radius: 6px;
      font-weight: 650;
    }
    .skip-link:focus { top: 8px; }
    :focus-visible {
      outline: 2px solid #8ec5ff;
      outline-offset: 2px;
    }
    .drawer-backdrop {
      display: none;
    }
    body {
      font-family: var(--sans);
      color: var(--text);
      background: var(--canvas);
      font-size: 13px;
      line-height: 1.45;
    }
    button, input, select { font: inherit; color: inherit; }
    button { cursor: pointer; }
    a { color: var(--blue); text-decoration: none; }
    a:hover { text-decoration: underline; }
    a.btn, a.nav-btn { text-decoration: none; }
    a.btn:hover, a.nav-btn:hover { text-decoration: none; }
    a.btn { display: inline-flex; align-items: center; justify-content: center; }
    ::-webkit-scrollbar { width: 10px; height: 10px; }
    ::-webkit-scrollbar-track { background: #10161c; }
    ::-webkit-scrollbar-thumb { background: #2d3a47; border-radius: 8px; border: 2px solid #10161c; }
    ::-webkit-scrollbar-thumb:hover { background: #3b4b5b; }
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
      width: 28px;
      height: 28px;
      padding: 0;
      border: 0;
      background: transparent;
      color: var(--muted);
      border-radius: 6px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .icon-btn:hover { background: #182028; color: var(--text); }
    .icon-btn svg, .nav-btn svg, .nav-new svg, .tree-ico, .title-ico, .crumb-ico { display: block; }
    .search-wrap { position: relative; max-width: 560px; width: 100%; justify-self: center; }
    .search-wrap .search-ico {
      position: absolute;
      left: 10px;
      top: 8px;
      color: var(--muted);
      pointer-events: none;
    }
    .search-wrap input, #column-filter, #new-table, .toolbar input {
      width: 100%;
      height: 32px;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 0 12px;
      background: var(--search);
      color: var(--text);
    }
    .search-wrap input { padding: 0 64px 0 34px; }
    .search-hint {
      position: absolute;
      right: 10px;
      top: 8px;
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.01em;
      pointer-events: none;
    }
    .search-results {
      position: absolute;
      top: 36px;
      left: 0;
      right: 0;
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 12px 32px rgba(0,0,0,0.4);
      max-height: 360px;
      overflow: auto;
      z-index: 20;
    }
    .search-results button {
      display: block;
      width: 100%;
      text-align: left;
      border: 0;
      background: transparent;
      padding: 8px 12px;
      color: var(--text);
    }
    .search-results button:hover { background: var(--nav-active); }
    .search-results small { display: block; color: var(--muted); }
    .top-right { display: flex; align-items: center; gap: 8px; }
    .live {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--muted);
      font-size: 12px;
      border: 1px solid var(--line);
      background: #141a21;
      border-radius: 999px;
      padding: 3px 10px;
    }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ok); }
    .btn {
      height: 32px;
      padding: 0 12px;
      border-radius: 6px;
      border: 1px solid var(--secondary-line);
      background: var(--secondary);
      color: var(--text);
    }
    .btn:hover { background: var(--secondary-hover); }
    .btn.compact { height: 28px; padding: 0 10px; font-size: 12px; }
    .btn.primary {
      background: var(--btn);
      color: #0b141c;
      border-color: var(--btn);
      font-weight: 600;
      padding: 0 14px;
    }
    .btn.primary:hover { background: var(--btn-hover); border-color: var(--btn-hover); }
    .avatar {
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: var(--avatar);
      color: #fff;
      font-weight: 700;
      font-size: 13px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: 0 0 28px;
    }
    .shell {
      display: grid;
      grid-template-columns: 180px 1fr;
      min-height: 0;
      background: var(--canvas);
    }
    .shell.nav-collapsed { grid-template-columns: 1fr; }
    .shell.nav-collapsed .nav { display: none; }
    .nav {
      background: var(--canvas);
      padding: 8px 10px 12px;
      overflow: auto;
    }
    .nav-new {
      width: 100%;
      height: 34px;
      border-radius: 6px;
      background: rgba(255, 86, 86, 0.12);
      border: 1px solid rgba(255, 86, 86, 0.22);
      color: var(--text);
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 10px;
      margin-bottom: 10px;
    }
    .nav-new:hover { background: rgba(255, 86, 86, 0.18); }
    .nav-new .plus { color: var(--coral); display: inline-flex; }
    .nav-btn {
      width: 100%;
      display: flex;
      align-items: center;
      gap: 8px;
      border: 0;
      background: transparent;
      color: var(--muted);
      text-align: left;
      padding: 7px 10px;
      border-radius: 8px;
      margin-bottom: 2px;
    }
    .nav-btn:hover { background: #182028; color: var(--text); }
    .nav-btn.active { background: var(--nav-active); color: var(--blue); }
    .nav-btn.active svg { color: var(--blue); }
    .panes {
      display: flex;
      min-width: 0;
      min-height: 0;
      padding: 0 8px 8px 0;
      gap: 8px;
    }
    .catalog-pane, main.workspace {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 10px;
      min-width: 0;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
    }
    .catalog-pane {
      width: 280px;
      flex: 0 0 auto;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .shell.tree-collapsed .catalog-pane, .shell.tree-collapsed .splitter { display: none; }
    .splitter {
      flex: 0 0 6px;
      width: 6px;
      margin: 0 -4px;
      cursor: col-resize;
      border-radius: 4px;
      position: relative;
      z-index: 4;
    }
    .splitter:hover, .splitter.dragging { background: #2d3a47; }
    main.workspace { flex: 1; overflow: auto; padding: 18px 24px 28px; }
    .side-head, .catalog-label, .tree-search {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 10px 12px 8px;
    }
    .side-head h2 { margin: 0; font-size: 14px; font-weight: 700; }
    .side-actions { display: flex; gap: 2px; }
    .sub-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin: 0 10px 8px;
      padding: 6px 8px;
      background: var(--bar);
      border-radius: 6px;
      color: var(--muted);
      font-size: 12px;
    }
    .serverless {
      background: var(--badge);
      border-radius: 4px;
      padding: 1px 6px;
      font-size: 11px;
      color: #d5dee8;
    }
    .catalog-label { padding-top: 2px; }
    .catalog-label strong {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--blue);
      font-size: 13px;
    }
    .tree-search { padding-top: 0; padding-bottom: 8px; }
    .tree-search input {
      flex: 1;
      height: 30px;
      background: var(--tree-input);
      border: 1px solid var(--tree-line);
      border-radius: 6px;
      padding: 0 10px;
    }
    .filter-btn {
      width: 30px;
      height: 30px;
      flex: 0 0 30px;
      border: 1px solid var(--tree-line);
      background: var(--tree-input);
      border-radius: 6px;
      color: var(--muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0;
    }
    .filter-btn:hover, .filter-btn.active { color: var(--blue); border-color: #3a5168; }
    .tree { overflow: auto; padding: 0 8px 16px; }
    .tree-row {
      display: flex;
      align-items: center;
      gap: 6px;
      width: 100%;
      height: 28px;
      border: 0;
      background: transparent;
      text-align: left;
      padding: 0 8px;
      border-radius: 6px;
      color: var(--text);
    }
    .tree-row:hover { background: #1a232c; }
    .tree-row.selected { background: var(--row-selected); color: var(--text); }
    .tree-row .label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .caret { width: 12px; color: var(--muted); flex: 0 0 12px; font-size: 11px; }
    .tree-ico { width: 14px; height: 14px; color: #8ea0b3; flex: 0 0 14px; }
    .tree-row.selected .tree-ico { color: var(--blue); }
    .tree-children {
      margin-left: 14px;
      padding-left: 8px;
      border-left: 1px solid var(--line);
    }
    .tree-empty { color: var(--muted); padding: 8px 10px; }
    .crumb {
      display: flex;
      gap: 6px;
      align-items: center;
      color: var(--blue);
      flex-wrap: wrap;
      font-size: 12.5px;
      margin-bottom: 8px;
    }
    .crumb button { border: 0; background: transparent; color: var(--blue); padding: 0; font-size: 12.5px; }
    .crumb span.sep { color: var(--muted); }
    .title-row { display: flex; align-items: center; gap: 8px; }
    .title-row h1 {
      margin: 0;
      font-size: 22px;
      font-weight: 700;
      color: #fff;
      display: flex;
      align-items: center;
      gap: 8px;
      letter-spacing: -0.01em;
    }
    .title-ico { width: 20px; height: 20px; color: #c5d2df; }
    .star { color: var(--muted); }
    .star.on { color: #f5c451; }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0 4px; align-items: center; }
    .more-btn {
      width: 32px;
      height: 32px;
      border-radius: 6px;
      border: 1px solid var(--secondary-line);
      background: var(--secondary);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0;
    }
    .more-btn:hover { background: var(--secondary-hover); }
    .menu { position: relative; }
    .menu-list {
      position: absolute;
      top: 36px;
      left: 0;
      min-width: 200px;
      background: #182028;
      border: 1px solid var(--line);
      border-radius: 8px;
      z-index: 12;
      box-shadow: 0 10px 24px rgba(0,0,0,0.4);
      overflow: hidden;
    }
    .menu-list button {
      display: block;
      width: 100%;
      text-align: left;
      border: 0;
      background: transparent;
      padding: 8px 10px;
      color: var(--text);
    }
    .menu-list button:hover { background: var(--nav-active); }
    .tabs {
      display: flex;
      gap: 22px;
      padding: 10px 0;
      border-bottom: 1px solid var(--line);
      overflow-x: auto;
      flex-wrap: nowrap;
      -webkit-overflow-scrolling: touch;
    }
    .tab {
      border: 0;
      background: transparent;
      padding: 8px 0;
      color: var(--muted);
      border-bottom: 2px solid transparent;
      border-radius: 0;
      white-space: nowrap;
      flex: 0 0 auto;
    }
    .tab.active { color: #fff; font-weight: 600; border-bottom: 2px solid var(--blue); }
    .sample-dot {
      display: inline-block;
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--dot);
      margin-left: 5px;
      vertical-align: middle;
    }
    .panel { padding: 16px 0 8px; }
    .overview { display: grid; grid-template-columns: minmax(0, 7fr) minmax(240px, 3fr); gap: 20px; }
    .overview > * { min-width: 0; }
    .about {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      height: fit-content;
      background: #12181f;
    }
    .about h3 { margin: 0 0 10px; font-size: 13px; }
    .kv { display: grid; grid-template-columns: 1fr; gap: 2px 0; }
    .kv dt { color: var(--muted); font-size: 11.5px; margin-top: 8px; }
    .kv dt:first-child { margin-top: 0; }
    .kv dd { margin: 0; word-break: break-word; }
    .table-scroll { overflow-x: auto; -webkit-overflow-scrolling: touch; max-width: 100%; }
    table.data { width: 100%; border-collapse: collapse; background: #12181f; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
    table.data th, table.data td {
      border-bottom: 1px solid var(--cell);
      text-align: left;
      padding: 9px 12px;
      vertical-align: top;
    }
    table.data th { color: var(--muted); font-weight: 600; background: var(--thead); }
    table.data tr:hover td { background: var(--row-hover); }
    .type-badge {
      font-family: var(--mono);
      font-size: 11px;
      border-radius: 4px;
      padding: 1px 6px;
      border: 1px solid transparent;
    }
    .type-badge.str { color: #7eb6f6; background: rgba(82,163,245,0.12); border-color: rgba(82,163,245,0.28); }
    .type-badge.num { color: #6dcea0; background: rgba(61,214,140,0.12); border-color: rgba(61,214,140,0.28); }
    .type-badge.time { color: #e0b15a; background: rgba(224,177,90,0.12); border-color: rgba(224,177,90,0.28); }
    .type-badge.bool { color: #b5a8ff; background: rgba(139,124,247,0.12); border-color: rgba(139,124,247,0.28); }
    .join-pill {
      border: 1px solid #2d4d6b;
      background: var(--nav-active);
      color: var(--blue);
      border-radius: 999px;
      padding: 1px 8px;
      font-family: var(--mono);
      font-size: 11px;
    }
    .schema-table tr { cursor: pointer; }
    .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; }
    .geo, .view-toggle { display: flex; gap: 4px; flex-wrap: wrap; }
    .geo button.active, .view-toggle button.active { background: var(--nav-active); border-color: #2d4d6b; color: var(--blue); }
    .grid-wrap {
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
      max-height: calc(100vh - 320px);
      background: #12181f;
    }
    table.grid { border-collapse: separate; border-spacing: 0; min-width: 100%; }
    table.grid th, table.grid td {
      border-bottom: 1px solid var(--cell);
      border-right: 1px solid var(--cell);
      padding: 6px 10px;
      white-space: nowrap;
      max-width: 280px;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    table.grid th {
      position: sticky;
      top: 0;
      background: var(--thead);
      z-index: 1;
      color: var(--text);
    }
    table.grid th .muted { display: block; font-weight: 400; font-family: var(--mono); font-size: 10px; color: var(--muted); }
    table.grid td.num, table.grid th.num { text-align: right; font-variant-numeric: tabular-nums; }
    table.grid tbody tr:hover td { background: var(--row-hover); }
    table.grid td.copyable { cursor: copy; }
    table.grid .idx {
      color: var(--muted);
      width: 40px;
      background: #12181f;
      position: sticky;
      left: 0;
      z-index: 1;
    }
    table.grid th.idx { z-index: 2; background: var(--thead); }
    pre.json {
      font-family: var(--mono);
      font-size: 12px;
      background: #12181f;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      overflow: auto;
      max-height: calc(100vh - 280px);
      color: var(--text);
    }
    .lineage-lists { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
    .lineage-lists ul { margin: 8px 0 0; padding: 0; list-style: none; }
    .lineage-lists li { margin: 4px 0; }
    .lineage-svg { width: 100%; height: auto; border: 1px solid var(--line); border-radius: 8px; background: #12181f; }
    .node { cursor: pointer; }
    .hidden { display: none !important; }
    .muted { color: var(--muted); }
    .popover, .modal-card {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 14px;
      box-shadow: 0 12px 32px rgba(0,0,0,0.45);
    }
    .popover {
      position: absolute;
      right: 12px;
      top: 48px;
      width: 320px;
      z-index: 30;
    }
    .modal {
      position: fixed;
      inset: 0;
      background: rgba(6, 10, 14, 0.62);
      z-index: 40;
      display: flex;
      align-items: flex-start;
      justify-content: center;
      padding: 72px 16px 16px;
    }
    .modal-card { width: min(640px, 100%); }
    .modal-card h2 { margin: 0 0 8px; font-size: 16px; }
    .modal-actions { display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0; }
    .cards { display: grid; gap: 12px; }
    .card { background: #12181f; border: 1px solid var(--line); border-radius: 8px; padding: 12px; }
    .home-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 12px 0 18px; }
    .metric { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
    .mobile-bar { display: none; }
    .join-hits { margin: 10px 0; padding: 10px; border: 1px solid var(--line); background: #12181f; border-radius: 8px; }
    .toast {
      position: fixed;
      left: 50%;
      bottom: 22px;
      transform: translateX(-50%);
      background: #1b232c;
      border: 1px solid var(--line);
      color: var(--text);
      border-radius: 8px;
      padding: 8px 12px;
      z-index: 50;
      box-shadow: 0 8px 24px rgba(0,0,0,0.35);
    }
    #column-filter { margin-bottom: 10px; }
    @media (max-width: 899px) {
      header.top { grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px; padding: 0 8px; }
      .shell, .shell.nav-collapsed { grid-template-columns: 1fr; }
      .nav { display: none; }
      .panes { padding: 0 8px 8px; }
      .splitter { display: none; }
      .catalog-pane {
        position: fixed;
        top: 56px;
        left: 8px;
        bottom: 8px;
        width: min(300px, calc(100vw - 16px));
        z-index: 15;
        display: none;
        box-shadow: 8px 0 24px rgba(0,0,0,0.45);
      }
      .catalog-pane.open { display: flex; }
      .drawer-backdrop.open {
        display: block;
        position: fixed;
        inset: 48px 0 0 0;
        background: rgba(4, 8, 12, 0.55);
        z-index: 14;
        border: 0;
        padding: 0;
      }
      .overview, .lineage-lists { grid-template-columns: 1fr; }
      .mobile-bar {
        display: flex;
        padding: 0 0 10px;
        gap: 8px;
        flex-wrap: wrap;
        overflow-x: visible;
      }
      .mobile-bar .btn { flex: 0 0 auto; }
      .tabs { padding-right: 18px; }
      main.workspace { padding: 14px 14px 24px; }
      .brand-lockup small { display: none; }
    }
    @media (max-width: 520px) {
      .brand-lockup, .live { display: none; }
      .search-wrap { max-width: none; }
      .search-hint { display: none; }
      .search-wrap input { padding-right: 10px; min-width: 0; }
    }
  </style>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="app">
    <header class="top">
      <div class="brand">
        <button class="icon-btn" id="toggle-nav" type="button" title="Collapse sidebar" aria-label="Collapse sidebar" aria-expanded="true" aria-controls="sidebar">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2" y="2.5" width="12" height="11" rx="1.5"/><path d="M6 2.5v11"/></svg>
        </button>
        <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true">
          <rect width="32" height="32" rx="6" fill="#141a21"></rect>
          <path d="M7 21.5 16 8l9 13.5H7Z" fill="none" stroke="#52a3f5" stroke-width="2"></path>
          <path d="M10 24h12" stroke="#52a3f5" stroke-width="2"></path>
        </svg>
        <div class="brand-lockup">
          <strong>eu_data_platform</strong>
          <small>Lakehouse</small>
        </div>
      </div>
      <div class="search-wrap">
        <svg class="search-ico" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="7" cy="7" r="4.2"/><path d="M10.2 10.2 14 14"/></svg>
        <input id="global-search" type="search" placeholder="Search data, tables, columns..." autocomplete="off" aria-label="Search catalog">
        <span class="search-hint">⌘ + P</span>
        <div id="search-results" class="search-results hidden"></div>
      </div>
      <div class="top-right">
        <div class="live"><span class="dot"></span> Live · R2</div>
        <a class="btn compact" href="/docs">API &amp; Docs</a>
        <div class="avatar" title="Open data commons" aria-hidden="true">E</div>
      </div>
    </header>
    <div class="shell" id="shell">
      <nav class="nav" aria-label="Workspace">
        <button class="nav-new" id="nav-new" type="button">
          <span class="plus"><svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M8 3v10M3 8h10"/></svg></span>
          New
        </button>
        <button class="nav-btn" data-view="home" type="button">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M2.5 7.2 8 2.8l5.5 4.4V13a1 1 0 0 1-1 1H3.5a1 1 0 0 1-1-1V7.2Z"/><path d="M6.2 14V9.2h3.6V14"/></svg>
          Home
        </button>
        <button class="nav-btn active" data-view="catalog" type="button">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v4c0 1.1 2.2 2 5 2s5-.9 5-2V4"/><path d="M3 8v4c0 1.1 2.2 2 5 2s5-.9 5-2V8"/></svg>
          Catalog
        </button>
        <button class="nav-btn" data-view="jobs" type="button">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2.2" y="3" width="11.6" height="10" rx="1.4"/><path d="M2.2 6.2h11.6M6 3v10"/></svg>
          Jobs &amp; Pipelines
        </button>
        <button class="nav-btn" data-view="lineage" type="button">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="3.5" cy="8" r="1.6"/><circle cx="12.5" cy="4" r="1.6"/><circle cx="12.5" cy="12" r="1.6"/><path d="M5 7.4 11 4.6M5 8.6 11 11.4"/></svg>
          Lineage
        </button>
        <button class="nav-btn" data-view="api" type="button">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M5.2 4.2 2.5 8l2.7 3.8M10.8 4.2 13.5 8l-2.7 3.8M9 3.5 7 12.5"/></svg>
          API / SQL
        </button>
        <a class="nav-btn" href="/docs">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2.4" y="3.2" width="11.2" height="9.6" rx="1.3"/><path d="M5 6.4h6M5 8.6h4.2"/></svg>
          API &amp; Docs
        </a>
      </nav>
      <div class="panes" id="panes">
        <button class="drawer-backdrop" id="drawer-backdrop" type="button" tabindex="-1" aria-label="Close catalog drawer"></button>
        <aside class="catalog-pane" id="sidebar" aria-label="Catalog tree">
          <div class="side-head">
            <h2>Catalog</h2>
            <div class="side-actions">
              <button class="icon-btn" id="refresh-catalog" type="button" title="Refresh" aria-label="Refresh catalog">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M13.2 8A5.2 5.2 0 1 1 11 3.6"/><path d="M13.2 3.2v3.2H10"/></svg>
              </button>
              <button class="icon-btn" id="collapse-tree" type="button" title="Expand or collapse all" aria-label="Expand or collapse all">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M3 4.5h10M3 8h10M3 11.5h10"/><path d="M12.2 3.2 13.5 4.5 12.2 5.8M12.2 10.2 13.5 11.5 12.2 12.8"/></svg>
              </button>
            </div>
          </div>
          <div class="sub-bar"><span>R2 Lakehouse</span><span class="serverless">Serverless</span></div>
          <div class="catalog-label">
            <strong>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v4c0 1.1 2.2 2 5 2s5-.9 5-2V4"/><path d="M3 8v4c0 1.1 2.2 2 5 2s5-.9 5-2V8"/></svg>
              Catalog ▾
            </strong>
            <button class="icon-btn" id="collapse-all" type="button" title="Collapse all" aria-label="Collapse all">⊟</button>
          </div>
          <div class="tree-search">
            <input id="tree-filter" type="search" placeholder="Type to search" aria-label="Filter catalog tree">
            <button class="filter-btn" id="tree-filter-btn" type="button" title="Filter: All" aria-label="Cycle tree filter">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M2.5 4h11M4.5 8h7M6.5 12h3"/><circle cx="5" cy="4" r="1.1" fill="currentColor" stroke="none"/><circle cx="10.5" cy="8" r="1.1" fill="currentColor" stroke="none"/><circle cx="8" cy="12" r="1.1" fill="currentColor" stroke="none"/></svg>
            </button>
          </div>
          <div class="tree" id="catalog-tree"></div>
        </aside>
        <div class="splitter" id="splitter" title="Drag to resize"></div>
        <main class="workspace" id="main" tabindex="-1"></main>
      </div>
    </div>
  </div>
  <div class="modal hidden" id="new-modal" role="dialog" aria-labelledby="new-title">
    <div class="modal-card">
      <h2 id="new-title">New query</h2>
      <p class="muted">Preview a Gold mart or jump into API / SQL.</p>
      <select id="new-table"></select>
      <div class="modal-actions">
        <button class="btn primary" id="new-preview" type="button">Preview 20 rows</button>
        <button class="btn" id="new-open-api" type="button">Open API / SQL</button>
        <button class="btn" id="new-close" type="button">Close</button>
      </div>
      <pre class="json" id="new-output">Choose a table and preview public rows.</pre>
    </div>
  </div>
  <div class="toast hidden" id="toast" role="status"></div>
  <script>
    (function () {
      var PUBLIC_API = "https://api.europaposten.dk";
      var DEFAULT_TABLE = "eu_data_platform.gold.eu_macro_panel";
      var FAV_KEY = "eudp-catalog-favorites";
      var WIDTH_KEY = "eudp-catalog-tree-width";
      var state = {
        catalog: null,
        view: "catalog",
        selected: { kind: "table", schema: "gold", name: "eu_macro_panel" },
        tab: "overview",
        expanded: { org: true, catalog: true, gold: true, silver: false, bronze: false, goldTables: true, silverTables: true, bronzeTables: true },
        filter: "",
        treeScope: "all",
        sampleView: "table",
        sampleGeo: "",
        sampleQuery: "",
        sampleRows: null,
        joinKey: "",
        favorites: {},
        menu: ""
      };

      var workspace = document.getElementById("main");
      var treeEl = document.getElementById("catalog-tree");
      var searchInput = document.getElementById("global-search");
      var searchResults = document.getElementById("search-results");
      var toastEl = document.getElementById("toast");
      var toastTimer = 0;

      try { state.favorites = JSON.parse(localStorage.getItem(FAV_KEY) || "{}") || {}; } catch (error) { state.favorites = {}; }

      function tables() {
        var out = [];
        ((state.catalog && state.catalog.schemas) || []).forEach(function (schema) {
          (schema.tables || []).forEach(function (table) { out.push(table); });
        });
        return out;
      }
      function findTable(fullName) {
        return tables().find(function (table) { return table.full_name === fullName; }) || null;
      }
      function currentTable() {
        if (state.selected.kind !== "table") return null;
        return findTable("eu_data_platform." + state.selected.schema + "." + state.selected.name);
      }
      function schemaByName(name) {
        return ((state.catalog && state.catalog.schemas) || []).find(function (schema) { return schema.name === name; });
      }
      function el(tag, attrs, children) {
        var node = document.createElement(tag);
        Object.keys(attrs || {}).forEach(function (key) {
          if (key === "class") node.className = attrs[key];
          else if (key === "text") node.textContent = attrs[key];
          else if (key.slice(0, 2) === "on") node.addEventListener(key.slice(2).toLowerCase(), attrs[key]);
          else if (attrs[key] !== undefined && attrs[key] !== null) node.setAttribute(key, attrs[key]);
        });
        (children || []).forEach(function (child) {
          if (child === null || child === undefined) return;
          node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
        });
        return node;
      }
      function svgIcon(kind) {
        var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", kind === "table-lg" ? "title-ico" : "tree-ico");
        svg.setAttribute("viewBox", "0 0 16 16");
        svg.setAttribute("fill", "none");
        svg.setAttribute("stroke", "currentColor");
        svg.setAttribute("stroke-width", "1.4");
        svg.setAttribute("aria-hidden", "true");
        var paths = {
          org: '<path d="M3 13.5V5.2L8 2.8l5 2.4v8.3"/><path d="M6 13.5V9h4v4.5"/>',
          catalog: '<ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v4c0 1.1 2.2 2 5 2s5-.9 5-2V4"/><path d="M3 8v4c0 1.1 2.2 2 5 2s5-.9 5-2V8"/>',
          schema: '<ellipse cx="8" cy="4.2" rx="4.4" ry="1.8"/><path d="M3.6 4.2v7.4c0 1 2 1.8 4.4 1.8s4.4-.8 4.4-1.8V4.2"/>',
          folder: '<path d="M2.4 4.4h4l1.2 1.4H13.6v6.8H2.4z"/>',
          table: '<rect x="2.4" y="3" width="11.2" height="10" rx="1.2"/><path d="M2.4 6.2h11.2M6.2 6.2V13M9.8 6.2V13"/>',
          "table-lg": '<rect x="2.4" y="3" width="11.2" height="10" rx="1.2"/><path d="M2.4 6.2h11.2M6.2 6.2V13M9.8 6.2V13"/>',
          copy: '<rect x="5.2" y="5.2" width="7.2" height="7.2" rx="1"/><path d="M3.6 10.2V3.8A1.2 1.2 0 0 1 4.8 2.6h6.2"/>',
          star: '<path d="M8 2.4 9.6 6l3.8.3-2.9 2.5.9 3.7L8 10.6 4.6 12.5l.9-3.7L2.6 6.3 6.4 6z"/>',
          more: '<circle cx="8" cy="3.6" r="1"/><circle cx="8" cy="8" r="1"/><circle cx="8" cy="12.4" r="1"/>'
        };
        svg.innerHTML = paths[kind] || paths.table;
        if (kind === "table-lg") {
          svg.setAttribute("width", "20");
          svg.setAttribute("height", "20");
        } else if (kind === "copy" || kind === "star" || kind === "more") {
          svg.setAttribute("width", "16");
          svg.setAttribute("height", "16");
          svg.removeAttribute("class");
        } else {
          svg.setAttribute("width", "14");
          svg.setAttribute("height", "14");
        }
        return svg;
      }
      function showToast(message) {
        toastEl.textContent = message;
        toastEl.classList.remove("hidden");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toastEl.classList.add("hidden"); }, 1400);
      }
      function matchesFilter(table, q) {
        if (state.treeScope === "gold" && table.schema !== "gold") return false;
        if (state.treeScope === "starred" && !state.favorites[table.full_name]) return false;
        if (!q) return true;
        var hay = [table.name, table.full_name, table.description].concat((table.columns || []).map(function (col) { return col.name; })).join(" ").toLowerCase();
        return hay.indexOf(q) !== -1;
      }
      function treeButton(opts) {
        var row = el("button", { class: "tree-row" + (opts.selected ? " selected" : ""), type: "button" });
        row.appendChild(el("span", { class: "caret", text: opts.caret || "" }));
        row.appendChild(svgIcon(opts.icon || "table"));
        row.appendChild(el("span", { class: "label", text: opts.label }));
        if (opts.onClick) row.addEventListener("click", opts.onClick);
        return row;
      }
      function renderTree() {
        treeEl.replaceChildren();
        var q = (state.filter || "").toLowerCase();
        treeEl.appendChild(treeButton({
          caret: state.expanded.org ? "▾" : "▸",
          icon: "org",
          label: "Europaposten",
          selected: state.selected.kind === "org",
          onClick: function () {
            state.expanded.org = !state.expanded.org;
            state.selected = { kind: "org" };
            render();
          }
        }));
        if (!state.expanded.org) return;
        var catalogWrap = el("div", { class: "tree-children" });
        catalogWrap.appendChild(treeButton({
          caret: state.expanded.catalog ? "▾" : "▸",
          icon: "catalog",
          label: "eu_data_platform",
          selected: state.selected.kind === "catalog",
          onClick: function () {
            state.expanded.catalog = !state.expanded.catalog;
            state.selected = { kind: "catalog" };
            render();
          }
        }));
        if (state.expanded.catalog) {
          var schemaRoot = el("div", { class: "tree-children" });
          var shown = 0;
          ["gold", "silver", "bronze"].forEach(function (schemaName) {
            if (state.treeScope === "gold" && schemaName !== "gold") return;
            var schema = schemaByName(schemaName) || { tables: [] };
            var visible = (schema.tables || []).filter(function (table) { return matchesFilter(table, q); });
            if ((q || state.treeScope !== "all") && !visible.length) return;
            shown += 1;
            var schemaOpen = state.expanded[schemaName] || ((q || state.treeScope !== "all") && visible.length);
            var schemaWrap = el("div");
            schemaWrap.appendChild(treeButton({
              caret: schemaOpen ? "▾" : "▸",
              icon: "schema",
              label: schemaName,
              selected: state.selected.kind === "schema" && state.selected.schema === schemaName,
              onClick: function () {
                state.expanded[schemaName] = true;
                state.selected = { kind: "schema", schema: schemaName };
                render();
              }
            }));
            if (schemaOpen) {
              var folderKey = schemaName + "Tables";
              var folderOpen = state.expanded[folderKey] || ((q || state.treeScope !== "all") && visible.length);
              var folderWrap = el("div", { class: "tree-children" });
              folderWrap.appendChild(treeButton({
                caret: folderOpen ? "▾" : "▸",
                icon: "folder",
                label: "Tables (" + ((q || state.treeScope !== "all") ? visible.length : (schema.tables || []).length) + ")",
                onClick: function () {
                  state.expanded[folderKey] = !state.expanded[folderKey];
                  renderTree();
                }
              }));
              if (folderOpen) {
                var tableWrap = el("div", { class: "tree-children" });
                visible.forEach(function (table) {
                  var selected = state.selected.kind === "table" && state.selected.schema === schemaName && state.selected.name === table.name;
                  tableWrap.appendChild(treeButton({
                    caret: "",
                    icon: "table",
                    label: table.name,
                    selected: selected,
                    onClick: function () { openTable(table.full_name); }
                  }));
                });
                folderWrap.appendChild(tableWrap);
              }
              schemaWrap.appendChild(folderWrap);
            }
            schemaRoot.appendChild(schemaWrap);
          });
          if (!shown) schemaRoot.appendChild(el("div", { class: "tree-empty", text: state.treeScope === "starred" ? "No starred tables yet." : "No matching tables." }));
          catalogWrap.appendChild(schemaRoot);
        }
        treeEl.appendChild(catalogWrap);
      }
      function openTable(fullName) {
        var table = findTable(fullName);
        if (!table) return;
        state.view = "catalog";
        state.selected = { kind: "table", schema: table.schema, name: table.name };
        state.tab = "overview";
        state.sampleRows = table.sample_rows || [];
        state.sampleGeo = "";
        state.sampleQuery = "";
        state.joinKey = "";
        state.menu = "";
        if (window.matchMedia("(max-width: 899px)").matches) setDrawer(false);
        if (location.hash !== "#" + table.full_name) history.replaceState(null, "", "#" + table.full_name);
        render();
      }
      function copyText(value) {
        var done = function () { showToast("Copied"); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          return navigator.clipboard.writeText(value).then(done).catch(function () { showToast("Copy failed"); });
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
      function downloadJson(table) {
        var blob = new Blob([JSON.stringify(table, null, 2)], { type: "application/json" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = table.name + ".json";
        a.click();
        URL.revokeObjectURL(url);
      }
      function numericType(type) {
        return /DOUBLE|FLOAT|INT|DECIMAL|NUMERIC|HUGEINT|REAL/i.test(type || "");
      }
      function typeFamily(type) {
        var value = String(type || "").toUpperCase();
        if (/BOOL/.test(value)) return "bool";
        if (/DATE|TIME/.test(value)) return "time";
        if (/DOUBLE|FLOAT|INT|BIGINT|DECIMAL|NUMERIC|REAL|HUGEINT/.test(value)) return "num";
        return "str";
      }
      function cellText(value) {
        if (value === null || value === undefined) return "";
        if (typeof value === "object") return JSON.stringify(value);
        return String(value);
      }
      function permalink(table) {
        return location.origin + location.pathname + "#" + table.full_name;
      }
      function mobileBar() {
        var mobile = el("div", { class: "mobile-bar" });
        var catalogBtn = el("button", { class: "btn", type: "button", text: "Catalog" });
        catalogBtn.setAttribute("aria-controls", "sidebar");
        catalogBtn.setAttribute("aria-expanded", document.getElementById("sidebar").classList.contains("open") ? "true" : "false");
        catalogBtn.addEventListener("click", function () {
          toggleDrawer();
        });
        mobile.appendChild(catalogBtn);
        var docs = el("a", { class: "btn", href: "/docs", text: "API & Docs" });
        mobile.appendChild(docs);
        [
          ["home", "Home"],
          ["jobs", "Jobs"],
          ["lineage", "Lineage"],
          ["api", "API / SQL"]
        ].forEach(function (pair) {
          var btn = el("button", { class: "btn" + (state.view === pair[0] ? " primary" : ""), type: "button", text: pair[1] });
          btn.addEventListener("click", function () {
            state.view = pair[0];
            if (window.matchMedia("(max-width: 899px)").matches) setDrawer(false);
            render();
          });
          mobile.appendChild(btn);
        });
        return mobile;
      }
      function renderSchemaOverview(kind, schemaName) {
        var title = kind === "org" ? "Europaposten" : kind === "catalog" ? "eu_data_platform" : schemaName;
        var rows = [];
        if (kind === "schema") rows = ((schemaByName(schemaName) || {}).tables) || [];
        else tables().forEach(function (table) { rows.push(table); });
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        wrap.appendChild(el("div", { class: "crumb" }, [
          el("button", { type: "button", text: "Catalog Explorer", onClick: function () { state.selected = { kind: "catalog" }; render(); } }),
          el("span", { class: "sep", text: "›" }),
          el("span", { text: title })
        ]));
        wrap.appendChild(el("div", { class: "title-row" }, [el("h1", { text: title })]));
        wrap.appendChild(el("p", { class: "muted", text: "Schema overview of tables in this location." }));
        var table = el("table", { class: "data schema-table" });
        table.appendChild(el("thead", {}, [el("tr", {}, ["Name", "Type", "Rows", "Columns", "Sources", "Updated"].map(function (label) { return el("th", { text: label }); }))]));
        var tbody = el("tbody");
        rows.forEach(function (item) {
          var tr = el("tr");
          tr.appendChild(el("td", { text: item.schema + "." + item.name }));
          tr.appendChild(el("td", { text: item.table_type }));
          tr.appendChild(el("td", { text: String(item.row_count) }));
          tr.appendChild(el("td", { text: String(item.column_count) }));
          tr.appendChild(el("td", { text: (item.sources || []).join(", ") }));
          tr.appendChild(el("td", { text: item.updated_at || "" }));
          tr.addEventListener("click", function () { openTable(item.full_name); });
          tbody.appendChild(tr);
        });
        table.appendChild(tbody);
        var scroller = el("div", { class: "table-scroll" });
        scroller.appendChild(table);
        wrap.appendChild(scroller);
        workspace.replaceChildren(wrap);
      }
      function joinKeyTables(key) {
        return tables().filter(function (table) {
          return (table.columns || []).some(function (col) { return col.name === key; });
        });
      }
      function renderOverview(table) {
        var left = el("div");
        var filter = el("input", { id: "column-filter", type: "search", placeholder: "Filter columns" });
        filter.setAttribute("aria-label", "Filter columns");
        left.appendChild(filter);
        if (state.joinKey) {
          var hits = joinKeyTables(state.joinKey);
          var box = el("div", { class: "join-hits" });
          box.appendChild(el("strong", { text: "Tables sharing " + state.joinKey }));
          hits.forEach(function (item) {
            var btn = el("button", { class: "btn", type: "button", text: item.full_name });
            btn.style.margin = "6px 6px 0 0";
            btn.addEventListener("click", function () { openTable(item.full_name); });
            box.appendChild(btn);
          });
          left.appendChild(box);
        }
        var scroller = el("div", { class: "table-scroll" });
        var grid = el("table", { class: "data" });
        grid.appendChild(el("thead", {}, [el("tr", {}, ["Column", "Type", "Key / Join", "Comment"].map(function (label) { return el("th", { text: label }); }))]));
        var tbody = el("tbody");
        function fill(query) {
          tbody.replaceChildren();
          (table.columns || []).forEach(function (col) {
            if (query && col.name.toLowerCase().indexOf(query) === -1 && String(col.comment || "").toLowerCase().indexOf(query) === -1) return;
            var tr = el("tr");
            tr.appendChild(el("td", { text: col.name }));
            var typeTd = el("td");
            typeTd.appendChild(el("span", { class: "type-badge " + typeFamily(col.type), text: col.type }));
            tr.appendChild(typeTd);
            var joinTd = el("td");
            if (col.join_key) {
              var pill = el("button", { class: "join-pill", type: "button", text: col.name });
              pill.addEventListener("click", function () { state.joinKey = col.name; render(); });
              joinTd.appendChild(pill);
            }
            tr.appendChild(joinTd);
            tr.appendChild(el("td", { text: col.comment || "" }));
            tbody.appendChild(tr);
          });
        }
        fill("");
        filter.addEventListener("input", function () { fill(filter.value.toLowerCase()); });
        grid.appendChild(tbody);
        scroller.appendChild(grid);
        left.appendChild(scroller);
        var about = el("aside", { class: "about" });
        about.appendChild(el("h3", { text: "About this table" }));
        var dl = el("dl", { class: "kv" });
        [
          ["Description", table.description],
          ["Owner", "eu-data-platform"],
          ["Layer", table.schema],
          ["Format", table.format === "PARQUET" ? "Parquet" : table.format],
          ["Rows", String(table.row_count)],
          ["Columns", String(table.column_count)],
          ["Upstream Sources", (table.sources || []).join(", ") || "—"],
          ["Storage Location", table.storage_path],
          ["Last Updated", table.updated_at]
        ].forEach(function (pair) {
          dl.appendChild(el("dt", { text: pair[0] }));
          dl.appendChild(el("dd", { text: pair[1] || "—" }));
        });
        about.appendChild(dl);
        return el("div", { class: "overview" }, [left, about]);
      }
      function filteredSample(table) {
        var rows = state.sampleRows || table.sample_rows || [];
        var geo = state.sampleGeo;
        if (geo) {
          rows = rows.filter(function (row) {
            return ["geo_iso2", "geo_code", "country_code", "buyer_country"].some(function (key) {
              return String(row[key] || "").toUpperCase() === geo || (geo === "EU27" && String(row[key] || "").toUpperCase().indexOf("EU27") === 0);
            });
          });
        }
        var q = (state.sampleQuery || "").toLowerCase();
        if (q) rows = rows.filter(function (row) { return JSON.stringify(row).toLowerCase().indexOf(q) !== -1; });
        return rows;
      }
      function renderSample(table) {
        var wrap = el("div");
        var toolbar = el("div", { class: "toolbar" });
        var rows = filteredSample(table);
        toolbar.appendChild(el("span", { class: "muted", text: "Showing first " + rows.length + " rows of " + table.row_count + " · All " + table.column_count + " columns" }));
        var hasGeo = (table.columns || []).some(function (col) { return col.name === "geo_iso2" || col.name === "country_code" || col.name === "geo_code"; });
        if (hasGeo) {
          var geo = el("div", { class: "geo" });
          ["", "DK", "DE", "FR", "SE", "EU27"].forEach(function (code) {
            var btn = el("button", { class: "btn" + ((state.sampleGeo || "") === code ? " active" : ""), type: "button", text: code || "All" });
            btn.addEventListener("click", function () {
              state.sampleGeo = code;
              if (table.schema === "gold" && table.api_endpoint) refreshGoldPreview(table, code);
              else render();
            });
            geo.appendChild(btn);
          });
          toolbar.appendChild(geo);
        }
        var search = el("input", { type: "search", placeholder: "Search visible rows", value: state.sampleQuery });
        search.addEventListener("input", function () { state.sampleQuery = search.value; render(); });
        toolbar.appendChild(search);
        var toggle = el("div", { class: "view-toggle" });
        ["table", "json"].forEach(function (mode) {
          var btn = el("button", { class: "btn" + (state.sampleView === mode ? " active" : ""), type: "button", text: mode === "table" ? "Table" : "JSON" });
          btn.addEventListener("click", function () { state.sampleView = mode; render(); });
          toggle.appendChild(btn);
        });
        toolbar.appendChild(toggle);
        wrap.appendChild(toolbar);
        if (state.sampleView === "json") {
          wrap.appendChild(el("pre", { class: "json", text: JSON.stringify(rows, null, 2) }));
          return wrap;
        }
        var scroller = el("div", { class: "grid-wrap" });
        var grid = el("table", { class: "grid" });
        var head = el("tr");
        head.appendChild(el("th", { class: "idx", text: "#" }));
        (table.columns || []).forEach(function (col) {
          var th = el("th", { class: numericType(col.type) ? "num" : "" });
          th.appendChild(document.createTextNode(col.name));
          th.appendChild(el("span", { class: "muted", text: col.type }));
          head.appendChild(th);
        });
        grid.appendChild(el("thead", {}, [head]));
        var body = el("tbody");
        rows.forEach(function (row, index) {
          var tr = el("tr");
          tr.appendChild(el("td", { class: "idx", text: String(index + 1) }));
          (table.columns || []).forEach(function (col) {
            var value = cellText(row[col.name]);
            var td = el("td", { class: (numericType(col.type) ? "num " : "") + "copyable", text: value, title: value ? "Click to copy" : "" });
            td.addEventListener("click", function () { if (value) copyText(value); });
            tr.appendChild(td);
          });
          body.appendChild(tr);
        });
        grid.appendChild(body);
        scroller.appendChild(grid);
        wrap.appendChild(scroller);
        return wrap;
      }
      function refreshGoldPreview(table, geo) {
        var path = table.api_endpoint + "?preview=true" + (geo ? "&geo=" + encodeURIComponent(geo) : "");
        fetch(path).then(function (response) { return response.json(); }).then(function (payload) {
          state.sampleRows = payload.rows || table.sample_rows || [];
          render();
        }).catch(function () {
          state.sampleRows = table.sample_rows || [];
          render();
        });
      }
      function renderDetails(table) {
        var grid = el("table", { class: "data" });
        grid.appendChild(el("thead", {}, [el("tr", {}, [el("th", { text: "Key" }), el("th", { text: "Value" })])]));
        var body = el("tbody");
        [
          ["Full name", table.full_name],
          ["Schema", table.schema],
          ["Table type", table.table_type],
          ["Format", table.format],
          ["Storage location", table.storage_path],
          ["Row count", String(table.row_count)],
          ["Column count", String(table.column_count)],
          ["Refresh schedule", "Daily 06:00 UTC via GitHub Actions"],
          ["Public preview endpoint", table.api_endpoint ? table.api_endpoint + "?preview=true" : "—"],
          ["Authenticated API endpoint", table.api_endpoint || "—"]
        ].forEach(function (pair) {
          var tr = el("tr");
          tr.appendChild(el("td", { text: pair[0] }));
          tr.appendChild(el("td", { text: pair[1] }));
          body.appendChild(tr);
        });
        grid.appendChild(body);
        var scroller = el("div", { class: "table-scroll" });
        scroller.appendChild(grid);
        return scroller;
      }
      function lineagePath(table) {
        var names = {};
        function walk(full, dir) {
          var item = findTable(full);
          if (!item || names[full]) return;
          names[full] = true;
          (item[dir] || []).forEach(function (next) { walk(next, dir); });
        }
        names[table.full_name] = true;
        (table.upstream || []).forEach(function (item) { walk(item, "upstream"); });
        (table.downstream || []).forEach(function (item) { walk(item, "downstream"); });
        return names;
      }
      function renderLineageGraph(highlight) {
        var layers = { bronze: [], silver: [], gold: [] };
        tables().forEach(function (table) { layers[table.schema].push(table); });
        var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", "lineage-svg");
        var maxRows = Math.max(layers.bronze.length, layers.silver.length, layers.gold.length, 1);
        svg.setAttribute("viewBox", "0 0 980 " + (80 + maxRows * 32));
        function box(x, y, w, h, label, active, full) {
          var g = document.createElementNS("http://www.w3.org/2000/svg", "g");
          g.setAttribute("class", "node");
          var rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
          rect.setAttribute("x", x); rect.setAttribute("y", y); rect.setAttribute("width", w); rect.setAttribute("height", h);
          rect.setAttribute("rx", "4");
          rect.setAttribute("fill", active ? "#1c2d3d" : "#1b232c");
          rect.setAttribute("stroke", active ? "#52a3f5" : "#26313c");
          var text = document.createElementNS("http://www.w3.org/2000/svg", "text");
          text.setAttribute("x", x + 8); text.setAttribute("y", y + 18);
          text.setAttribute("fill", "#f0f4f8");
          text.setAttribute("font-size", "11");
          text.textContent = label;
          g.appendChild(rect); g.appendChild(text);
          if (full) g.addEventListener("click", function () { openTable(full); });
          svg.appendChild(g);
        }
        box(20, 20, 180, 28, "Official sources", false);
        ["bronze", "silver", "gold"].forEach(function (schema, index) {
          var x = 240 + index * 240;
          box(x, 20, 200, 28, schema, false);
          (layers[schema] || []).forEach(function (table, row) {
            box(x, 64 + row * 32, 200, 26, table.name, Boolean(highlight && highlight[table.full_name]), table.full_name);
          });
        });
        return svg;
      }
      function renderTableLineage(table) {
        var wrap = el("div");
        var lists = el("div", { class: "lineage-lists" });
        [["Upstream", table.upstream], ["Downstream", table.downstream]].forEach(function (pair) {
          var col = el("div");
          col.appendChild(el("h3", { text: pair[0] }));
          var ul = el("ul");
          (pair[1] || []).forEach(function (name) {
            var li = el("li");
            var btn = el("button", { class: "btn", type: "button", text: name });
            btn.addEventListener("click", function () { openTable(name); });
            li.appendChild(btn);
            ul.appendChild(li);
          });
          if (!(pair[1] || []).length) ul.appendChild(el("li", { class: "muted", text: "None" }));
          col.appendChild(ul);
          lists.appendChild(col);
        });
        wrap.appendChild(lists);
        wrap.appendChild(renderLineageGraph(lineagePath(table)));
        return wrap;
      }
      function renderApiTab(table) {
        var wrap = el("div");
        var endpoint = table.api_endpoint ? table.api_endpoint + "?preview=true" : "/v1/catalog";
        wrap.appendChild(el("p", { class: "muted", text: table.api_endpoint ? "Public preview for this Gold mart." : "Bronze and Silver tables are browsed from the catalog manifest." }));
        wrap.appendChild(el("pre", { class: "json", text: 'curl "' + PUBLIC_API + endpoint + '"' }));
        return wrap;
      }
      function dropdown(id, label, items, primary) {
        var wrap = el("div", { class: "menu" });
        var btn = el("button", { class: "btn" + (primary ? " primary" : ""), type: "button", text: label });
        btn.addEventListener("click", function () {
          state.menu = state.menu === id ? "" : id;
          render();
        });
        wrap.appendChild(btn);
        if (state.menu === id) {
          var list = el("div", { class: "menu-list" });
          items.forEach(function (item) {
            var option = el("button", { type: "button", text: item.label });
            option.addEventListener("click", function () { state.menu = ""; item.onClick(); render(); });
            list.appendChild(option);
          });
          wrap.appendChild(list);
        }
        return wrap;
      }
      function renderTable(table) {
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        var crumb = el("div", { class: "crumb" });
        crumb.appendChild(el("button", { type: "button", text: "Catalog Explorer", onClick: function () { state.selected = { kind: "catalog" }; render(); } }));
        crumb.appendChild(el("span", { class: "sep", text: "›" }));
        crumb.appendChild(el("button", { type: "button", text: "eu_data_platform", onClick: function () { state.selected = { kind: "catalog" }; render(); } }));
        crumb.appendChild(el("span", { class: "sep", text: "›" }));
        crumb.appendChild(el("button", { type: "button", text: table.schema, onClick: function () { state.selected = { kind: "schema", schema: table.schema }; render(); } }));
        crumb.appendChild(el("span", { class: "sep", text: "›" }));
        wrap.appendChild(crumb);
        var title = el("div", { class: "title-row" });
        var h1 = el("h1");
        h1.appendChild(svgIcon("table-lg"));
        h1.appendChild(el("span", { text: table.name }));
        title.appendChild(h1);
        var copyIcon = el("button", { class: "icon-btn", type: "button", title: "Copy table name" });
        copyIcon.setAttribute("aria-label", "Copy table name");
        copyIcon.appendChild(svgIcon("copy"));
        copyIcon.addEventListener("click", function () { copyText(table.full_name); });
        title.appendChild(copyIcon);
        var starred = Boolean(state.favorites[table.full_name]);
        var star = el("button", { class: "icon-btn star" + (starred ? " on" : ""), type: "button", title: "Favorite" });
        star.setAttribute("aria-label", starred ? "Remove favorite" : "Add favorite");
        star.setAttribute("aria-pressed", starred ? "true" : "false");
        star.appendChild(svgIcon("star"));
        if (starred) {
          star.querySelector("svg").setAttribute("fill", "currentColor");
          star.querySelector("svg").setAttribute("stroke", "currentColor");
        }
        star.addEventListener("click", function () {
          if (state.favorites[table.full_name]) delete state.favorites[table.full_name];
          else state.favorites[table.full_name] = true;
          localStorage.setItem(FAV_KEY, JSON.stringify(state.favorites));
          render();
        });
        title.appendChild(star);
        wrap.appendChild(title);
        var actions = el("div", { class: "actions" });
        var more = el("div", { class: "menu" });
        var moreBtn = el("button", { class: "more-btn", type: "button", title: "More actions" });
        moreBtn.setAttribute("aria-label", "More actions");
        moreBtn.setAttribute("aria-expanded", state.menu === "more" ? "true" : "false");
        moreBtn.appendChild(svgIcon("more"));
        moreBtn.addEventListener("click", function () {
          state.menu = state.menu === "more" ? "" : "more";
          render();
        });
        more.appendChild(moreBtn);
        if (state.menu === "more") {
          var moreList = el("div", { class: "menu-list" });
          [
            { label: "Copy table name", onClick: function () { copyText(table.full_name); } },
            { label: "Open Sample Data", onClick: function () { state.tab = "sample"; } }
          ].forEach(function (item) {
            var option = el("button", { type: "button", text: item.label });
            option.addEventListener("click", function () { state.menu = ""; item.onClick(); render(); });
            moreList.appendChild(option);
          });
          more.appendChild(moreList);
        }
        actions.appendChild(more);
        var apiItems = [
          { label: "Open API tab", onClick: function () { state.tab = "api"; } },
          { label: "Open API / SQL workspace", onClick: function () { state.view = "api"; } }
        ];
        if (table.api_endpoint) {
          apiItems.push({ label: "Copy preview curl", onClick: function () { copyText('curl "' + PUBLIC_API + table.api_endpoint + '?preview=true"'); } });
          apiItems.push({ label: "Copy open mart curl", onClick: function () { copyText('curl "' + PUBLIC_API + table.api_endpoint + '?limit=100&format=json"'); } });
        } else {
          apiItems.push({ label: "Copy catalog curl", onClick: function () { copyText('curl "' + PUBLIC_API + '/v1/catalog"'); } });
        }
        actions.appendChild(dropdown("api", "Open in API / SQL ▾", apiItems));
        var shareItems = [
          { label: "Copy table permalink", onClick: function () { copyText(permalink(table)); } },
          { label: "Copy catalog URL", onClick: function () { copyText(PUBLIC_API + "/v1/catalog"); } }
        ];
        if (table.api_endpoint) {
          shareItems.splice(1, 0, { label: "Copy preview API URL", onClick: function () { copyText(PUBLIC_API + table.api_endpoint + "?preview=true"); } });
        }
        actions.appendChild(dropdown("share", "Share ▾", shareItems));
        actions.appendChild(dropdown("download", "Download JSON ▾", [
          { label: "Download table JSON", onClick: function () { downloadJson(table); } },
          { label: "Open Sample Data", onClick: function () { state.tab = "sample"; } }
        ], true));
        wrap.appendChild(actions);
        var tabs = el("div", { class: "tabs", role: "tablist", "aria-label": "Table views" });
        var tabOrder = ["overview", "sample", "details", "lineage", "api"];
        [["overview", "Overview"], ["sample", "Sample Data"], ["details", "Details"], ["lineage", "Lineage"], ["api", "API"]].forEach(function (pair) {
          var selected = state.tab === pair[0];
          var tab = el("button", { class: "tab" + (selected ? " active" : ""), type: "button" });
          tab.setAttribute("role", "tab");
          tab.setAttribute("id", "tab-" + pair[0]);
          tab.setAttribute("aria-selected", selected ? "true" : "false");
          tab.setAttribute("aria-controls", "table-panel");
          tab.tabIndex = selected ? 0 : -1;
          tab.appendChild(document.createTextNode(pair[1]));
          if (pair[0] === "sample") tab.appendChild(el("span", { class: "sample-dot" }));
          tab.addEventListener("click", function () {
            state.tab = pair[0];
            if (pair[0] === "sample") state.sampleRows = table.sample_rows || [];
            render();
          });
          tab.addEventListener("keydown", function (event) {
            var index = tabOrder.indexOf(state.tab);
            var next = index;
            if (event.key === "ArrowRight") next = (index + 1) % tabOrder.length;
            else if (event.key === "ArrowLeft") next = (index - 1 + tabOrder.length) % tabOrder.length;
            else if (event.key === "Home") next = 0;
            else if (event.key === "End") next = tabOrder.length - 1;
            else return;
            event.preventDefault();
            state.tab = tabOrder[next];
            render();
            var focusTab = document.getElementById("tab-" + state.tab);
            if (focusTab) focusTab.focus();
          });
          tabs.appendChild(tab);
        });
        wrap.appendChild(tabs);
        var panel = el("div", { class: "panel", id: "table-panel", role: "tabpanel" });
        panel.setAttribute("aria-labelledby", "tab-" + state.tab);
        if (state.tab === "overview") panel.appendChild(renderOverview(table));
        else if (state.tab === "sample") panel.appendChild(renderSample(table));
        else if (state.tab === "details") panel.appendChild(renderDetails(table));
        else if (state.tab === "lineage") panel.appendChild(renderTableLineage(table));
        else panel.appendChild(renderApiTab(table));
        wrap.appendChild(panel);
        workspace.replaceChildren(wrap);
      }
      function renderHomeView() {
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        wrap.appendChild(el("h1", { text: "Lakehouse home" }));
        wrap.appendChild(el("p", { class: "muted", text: "Browse open EU Gold marts, ontology dimensions, typed Silver tables and Bronze payloads from Cloudflare R2. Gold tables are open-access. See /v1/ontology and /v1/datapackage.json." }));
        var grid = el("div", { class: "home-grid" });
        var schemas = (state.catalog && state.catalog.schemas) || [];
        schemas.forEach(function (schema) {
          var card = el("article", { class: "card" });
          card.appendChild(el("div", { class: "muted", text: schema.name }));
          card.appendChild(el("div", { class: "metric", text: String((schema.tables || []).length) }));
          card.appendChild(el("div", { class: "muted", text: "tables" }));
          grid.appendChild(card);
        });
        wrap.appendChild(grid);
        var open = el("button", { class: "btn primary", type: "button", text: "Open Catalog Explorer" });
        open.addEventListener("click", function () {
          state.view = "catalog";
          state.selected = { kind: "table", schema: "gold", name: "eu_macro_panel" };
          render();
        });
        wrap.appendChild(open);
        workspace.replaceChildren(wrap);
      }
      function renderLineageView() {
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        wrap.appendChild(el("h1", { text: "Architecture and dataflow" }));
        wrap.appendChild(el("p", { class: "muted", text: "Official sources land in bronze, typed silver tables feed dbt, and open gold marts publish to the REST API." }));
        wrap.appendChild(renderLineageGraph(null));
        workspace.replaceChildren(wrap);
      }
      function renderJobsView() {
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        wrap.appendChild(el("h1", { text: "Jobs & Pipelines" }));
        var cards = el("div", { class: "cards" });
        var schedule = el("div", { class: "card" });
        schedule.appendChild(el("h3", { text: "Daily pipeline" }));
        schedule.appendChild(el("p", { text: "GitHub Actions schedule: 05:00 UTC. Catalog refresh target: 06:00 UTC." }));
        schedule.appendChild(el("p", { class: "muted", text: "Python + DuckDB + dbt materialize bronze, silver and gold, then export catalog/manifest.json to R2." }));
        cards.appendChild(schedule);
        var status = el("div", { class: "card" });
        status.appendChild(el("h3", { text: "Ingest status" }));
        var line = el("p", { class: "muted", text: "Checking /v1/health…" });
        status.appendChild(line);
        cards.appendChild(status);
        wrap.appendChild(cards);
        workspace.replaceChildren(wrap);
        Promise.all([fetch("/v1/health").then(function (r) { return r.json(); }), fetch("/v1/catalog").then(function (r) { return r.json(); })]).then(function (pair) {
          var health = pair[0];
          var catalog = pair[1];
          line.textContent = "Worker " + health.status + " · R2 " + (health.r2_available ? "available" : "unavailable") + " · catalog generated " + (catalog.generated_at || "unknown");
        }).catch(function (error) {
          line.textContent = String(error);
        });
      }
      function renderApiView() {
        var wrap = el("div");
        wrap.appendChild(mobileBar());
        wrap.appendChild(el("h1", { text: "API / SQL" }));
        wrap.appendChild(el("p", { class: "muted", text: "Open catalog, Gold marts and news signals. No API key is required. Default mart pages return up to 1000 rows." }));
        wrap.appendChild(el("p", {}, [el("a", { href: "/docs", text: "Open API and data documentation" })]));
        var list = el("ul");
        [
          ["GET /v1/health", "/v1/health"],
          ["GET /v1/catalog", "/v1/catalog"],
          ["GET /v1/marts/eu_macro_panel?preview=true", "/v1/marts/eu_macro_panel?preview=true"],
          ["GET /v1/marts/eu_macro_panel?country=DK&limit=100", "/v1/marts/eu_macro_panel?country=DK&limit=100"],
          ["GET /v1/signals/latest", "/v1/signals/latest"]
        ].forEach(function (pair) {
          var li = el("li");
          li.appendChild(el("a", { href: pair[1], text: pair[0] }));
          list.appendChild(li);
        });
        wrap.appendChild(list);
        wrap.appendChild(el("pre", { class: "json", text: 'curl "' + PUBLIC_API + '/v1/marts/eu_macro_panel?country=DK&limit=100&format=json"' }));
        var signals = el("pre", { class: "json", text: "Loading /v1/signals/latest…" });
        wrap.appendChild(el("h3", { text: "Live news signals" }));
        wrap.appendChild(signals);
        fetch("/v1/signals/latest").then(function (response) { return response.text(); }).then(function (text) {
          signals.textContent = text;
        }).catch(function (error) { signals.textContent = String(error); });
        workspace.replaceChildren(wrap);
      }
      function renderWorkspace() {
        document.querySelectorAll(".nav-btn").forEach(function (btn) {
          btn.classList.toggle("active", btn.getAttribute("data-view") === state.view);
        });
        if (state.view === "home") return renderHomeView();
        if (state.view === "lineage") return renderLineageView();
        if (state.view === "jobs") return renderJobsView();
        if (state.view === "api") return renderApiView();
        if (state.selected.kind === "org") return renderSchemaOverview("org");
        if (state.selected.kind === "catalog") return renderSchemaOverview("catalog");
        if (state.selected.kind === "schema") return renderSchemaOverview("schema", state.selected.schema);
        var table = currentTable() || findTable(DEFAULT_TABLE) || tables()[0];
        if (!table) {
          workspace.replaceChildren(el("div", { class: "panel" }, [el("p", { text: "Catalog is empty." })]));
          return;
        }
        renderTable(table);
      }
      function render() {
        renderTree();
        renderWorkspace();
      }
      function searchCatalog(query) {
        var q = query.trim().toLowerCase();
        searchResults.replaceChildren();
        if (!q) {
          searchResults.classList.add("hidden");
          return;
        }
        var hits = [];
        tables().forEach(function (table) {
          if (table.name.toLowerCase().indexOf(q) !== -1 || table.full_name.toLowerCase().indexOf(q) !== -1) {
            hits.push({ label: table.full_name, hint: "Table", full: table.full_name });
          }
          (table.columns || []).forEach(function (col) {
            if (col.name.toLowerCase().indexOf(q) !== -1) {
              hits.push({ label: table.full_name + " · " + col.name, hint: "Column " + col.type, full: table.full_name });
            }
          });
        });
        hits.slice(0, 20).forEach(function (hit) {
          var btn = el("button", { type: "button" });
          btn.appendChild(el("div", { text: hit.label }));
          btn.appendChild(el("small", { text: hit.hint }));
          btn.addEventListener("click", function () {
            searchResults.classList.add("hidden");
            searchInput.value = "";
            openTable(hit.full);
          });
          searchResults.appendChild(btn);
        });
        searchResults.classList.toggle("hidden", hits.length === 0);
      }
      function fillNewTables() {
        var select = document.getElementById("new-table");
        select.replaceChildren();
        tables().filter(function (table) { return table.schema === "gold"; }).forEach(function (table) {
          select.appendChild(el("option", { value: table.full_name, text: table.full_name }));
        });
      }
      async function loadCatalog() {
        var response = await fetch("/v1/catalog");
        state.catalog = await response.json();
        var hash = (location.hash || "").replace(/^#/, "");
        var hashed = hash ? findTable(hash) : null;
        var table = hashed || findTable(DEFAULT_TABLE);
        if (table) {
          state.selected = { kind: "table", schema: table.schema, name: table.name };
          state.sampleRows = table.sample_rows || [];
        }
        fillNewTables();
        render();
      }
      function treeFullyExpanded() {
        return state.expanded.gold && state.expanded.silver && state.expanded.bronze && state.expanded.goldTables && state.expanded.silverTables && state.expanded.bronzeTables;
      }
      document.querySelectorAll(".nav-btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
          state.view = btn.getAttribute("data-view");
          render();
        });
      });
      document.getElementById("tree-filter").addEventListener("input", function (event) {
        state.filter = event.target.value;
        renderTree();
      });
      document.getElementById("tree-filter-btn").addEventListener("click", function () {
        state.treeScope = state.treeScope === "all" ? "gold" : state.treeScope === "gold" ? "starred" : "all";
        var labels = { all: "Filter: All", gold: "Filter: Gold only", starred: "Filter: Starred" };
        this.title = labels[state.treeScope];
        this.classList.toggle("active", state.treeScope !== "all");
        if (state.treeScope === "gold") state.expanded.gold = true;
        renderTree();
        showToast(labels[state.treeScope]);
      });
      document.getElementById("collapse-all").addEventListener("click", function () {
        state.expanded = { org: true, catalog: true, gold: false, silver: false, bronze: false, goldTables: false, silverTables: false, bronzeTables: false };
        renderTree();
      });
      document.getElementById("refresh-catalog").addEventListener("click", function () { loadCatalog(); });
      document.getElementById("collapse-tree").addEventListener("click", function () {
        if (treeFullyExpanded()) {
          state.expanded = { org: true, catalog: true, gold: false, silver: false, bronze: false, goldTables: false, silverTables: false, bronzeTables: false };
        } else {
          state.expanded = { org: true, catalog: true, gold: true, silver: true, bronze: true, goldTables: true, silverTables: true, bronzeTables: true };
        }
        renderTree();
      });
      function drawerOpen() {
        return document.getElementById("sidebar").classList.contains("open");
      }
      function setDrawer(open) {
        var sidebar = document.getElementById("sidebar");
        var backdrop = document.getElementById("drawer-backdrop");
        var toggle = document.getElementById("toggle-nav");
        sidebar.classList.toggle("open", open);
        if (backdrop) backdrop.classList.toggle("open", open);
        var mobile = window.matchMedia("(max-width: 899px)").matches;
        toggle.setAttribute("aria-expanded", open || !mobile ? "true" : "false");
        toggle.setAttribute("aria-label", mobile ? (open ? "Close catalog drawer" : "Open catalog drawer") : (document.getElementById("shell").classList.contains("nav-collapsed") ? "Expand sidebar" : "Collapse sidebar"));
        document.querySelectorAll('[aria-controls="sidebar"]').forEach(function (control) {
          control.setAttribute("aria-expanded", open ? "true" : "false");
        });
        if (open) {
          var first = sidebar.querySelector("button, input, a");
          if (first) first.focus();
        }
      }
      function toggleDrawer() {
        if (window.matchMedia("(max-width: 899px)").matches) {
          setDrawer(!drawerOpen());
          return;
        }
        document.getElementById("shell").classList.toggle("nav-collapsed");
        var collapsed = document.getElementById("shell").classList.contains("nav-collapsed");
        document.getElementById("toggle-nav").setAttribute("aria-expanded", collapsed ? "false" : "true");
        document.getElementById("toggle-nav").setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
      }
      document.getElementById("toggle-nav").addEventListener("click", toggleDrawer);
      document.getElementById("drawer-backdrop").addEventListener("click", function () { setDrawer(false); });
      searchInput.addEventListener("input", function () { searchCatalog(searchInput.value); });
      document.addEventListener("keydown", function (event) {
        var meta = event.metaKey || event.ctrlKey;
        if ((event.key === "/" && document.activeElement.tagName !== "INPUT") || (meta && event.key.toLowerCase() === "p")) {
          event.preventDefault();
          searchInput.focus();
        }
        if (event.key === "Escape") {
          searchResults.classList.add("hidden");
          document.getElementById("new-modal").classList.add("hidden");
          if (drawerOpen()) {
            setDrawer(false);
            document.getElementById("toggle-nav").focus();
          }
        }
      });
      document.getElementById("nav-new").addEventListener("click", function () {
        fillNewTables();
        document.getElementById("new-modal").classList.remove("hidden");
      });
      document.getElementById("new-close").addEventListener("click", function () {
        document.getElementById("new-modal").classList.add("hidden");
      });
      document.getElementById("new-open-api").addEventListener("click", function () {
        document.getElementById("new-modal").classList.add("hidden");
        state.view = "api";
        render();
      });
      document.getElementById("new-preview").addEventListener("click", function () {
        var full = document.getElementById("new-table").value;
        var table = findTable(full);
        var output = document.getElementById("new-output");
        if (!table || !table.api_endpoint) {
          output.textContent = "Select a Gold table.";
          return;
        }
        output.textContent = "Loading preview…";
        fetch(table.api_endpoint + "?preview=true").then(function (response) { return response.json(); }).then(function (payload) {
          output.textContent = JSON.stringify(payload.rows || payload, null, 2);
        }).catch(function (error) {
          output.textContent = String(error);
        });
      });
      (function bindSplitter() {
        var splitter = document.getElementById("splitter");
        var pane = document.getElementById("sidebar");
        var saved = Number(localStorage.getItem(WIDTH_KEY) || "280");
        if (saved >= 220 && saved <= 460) pane.style.width = saved + "px";
        var dragging = false;
        splitter.addEventListener("mousedown", function (event) {
          dragging = true;
          splitter.classList.add("dragging");
          event.preventDefault();
        });
        document.addEventListener("mousemove", function (event) {
          if (!dragging) return;
          var left = document.getElementById("panes").getBoundingClientRect().left;
          var width = Math.max(220, Math.min(460, event.clientX - left));
          pane.style.width = width + "px";
        });
        document.addEventListener("mouseup", function () {
          if (!dragging) return;
          dragging = false;
          splitter.classList.remove("dragging");
          localStorage.setItem(WIDTH_KEY, String(parseInt(pane.style.width, 10) || 280));
        });
      })();
      if (window.matchMedia("(max-width: 899px)").matches) setDrawer(false);
      window.matchMedia("(max-width: 899px)").addEventListener("change", function (event) {
        setDrawer(false);
        if (!event.matches) {
          document.getElementById("toggle-nav").setAttribute("aria-expanded", document.getElementById("shell").classList.contains("nav-collapsed") ? "false" : "true");
        }
      });
      loadCatalog().catch(function (error) {
        workspace.replaceChildren(el("div", { class: "panel" }, [el("p", { text: "Could not load /v1/catalog: " + error })]));
      });
    })();
  </script>
</body>
</html>
`;

export function handleLanding(): Response {
  return textResponse(LANDING_HTML, 200, {
    license: "Apache-2.0",
    source: "eu-data-api",
    plan: "public",
    cacheControl: "public, max-age=60",
    contentType: "text/html; charset=utf-8",
  });
}
