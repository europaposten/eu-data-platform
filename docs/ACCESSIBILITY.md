# Accessibility Statement

We aim for the public web interfaces of `eu-data-platform` — the Catalog Explorer (`https://api.europaposten.dk/`) and the Open API documentation (`https://api.europaposten.dk/docs`) — to conform to **WCAG 2.1 Level AA**.

## Implemented accessibility measures

- **Semantic HTML and landmarks:** Both pages use `lang="en"`, proper heading hierarchy, `<header>`, `<nav>`, and `<main id="main" tabindex="-1">` landmarks.
- **Skip navigation:** Both pages include a visible-on-focus "Skip to content" link targeting `#main`.
- **Keyboard navigation:** All interactive controls, navigation drawers, and code-snippet tabs support full keyboard operation (`Tab`, `Enter`, `Escape`, and arrow keys) with visible `:focus-visible` outlines.
- **Self-contained rendering:** Pages work without external fonts or third-party scripts and respond cleanly across desktop and mobile viewports.
- **Machine-readable alternatives:** Every dataset and documentation artifact is available directly as JSON, CSV, Frictionless Data Package (`/v1/datapackage.json`), and OpenAPI 3.1 (`/openapi.json`).

## Reporting accessibility issues

If you encounter an accessibility barrier on `api.europaposten.dk`, please open an issue at [https://github.com/europaposten/eu-data-platform/issues](https://github.com/europaposten/eu-data-platform/issues) or email `silasgraso@gmail.com`.
