# Security Policy

## Supported Versions

Security fixes are applied to the latest commit on `main` and deployed to `https://api.europaposten.dk` and `https://api.theeuropost.eu`.

| Version | Supported |
| --- | --- |
| `main` (0.3.x) | Yes |
| Older snapshots | No |

## Reporting a Vulnerability

Please report security vulnerabilities responsibly via email to **silasgraso@gmail.com** or through GitHub Private Vulnerability Reporting on this repository.

Please do not open a public GitHub issue for an unpatched security vulnerability.

Include as much of the following as possible:

- A description of the vulnerability and its potential impact
- Steps to reproduce or a minimal proof of concept
- Any suggested fix or mitigation

## Response Timeline

- Acknowledgement within **3 business days**
- Initial assessment and severity triage within **7 business days**
- Coordinated disclosure once a fix has been verified and deployed

## Security Metadata

Machine-readable disclosure metadata is published at [https://api.europaposten.dk/.well-known/security.txt](https://api.europaposten.dk/.well-known/security.txt) (RFC 9116).

## Scope

- Public Cloudflare Worker API and Catalog Explorer (`worker/`)
- Python ingestion, Silver/Gold transformations and FastAPI server (`src/`, `api/`, `dagster_app/`)
- GitHub Actions workflows and infrastructure templates (`.github/workflows/`, `Dockerfile`, `docker-compose.yml`)
