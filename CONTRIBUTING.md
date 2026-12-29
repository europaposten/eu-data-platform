# Contributing to eu-data-platform

Contributions are welcome, including new European public-data connectors, dbt models, data quality tests, Worker improvements and documentation.

## Development setup

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), and Node.js 22+ (for the Cloudflare Worker).

```bash
cp .env.example .env
uv sync --extra dev
uv run python scripts/build_fixtures.py
uv run eu-data run --mode fixture
```

## Running checks locally

Python tests and linting:

```bash
uv run ruff check src dagster_app tests api
uv run pytest -m "not live"
uv run dbt test --project-dir dbt_project --profiles-dir dbt_project
```

Cloudflare Worker tests and typecheck:

```bash
cd worker
npm ci
npm run typecheck
npm test
```

REUSE license compliance:

```bash
uvx reuse lint
```

## Pull request guidelines

- Keep changes focused and include deterministic fixture tests for new connectors or dbt models.
- Never include upstream data whose license restricts open redistribution in published Gold tables. Add a circuit-breaker test in `dbt_project/tests/` whenever adding a source with exclusion rules.
- Ensure `ruff`, `pytest`, `dbt test`, `npm test`, `npm run typecheck` and `reuse lint` pass before opening a pull request.
- All code contributions are licensed under [Apache-2.0](LICENSE) in accordance with [REUSE 3.3](REUSE.toml).

## Code of Conduct

Participation in this project is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).
