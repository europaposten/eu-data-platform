FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src:/app
ENV EU_DATA_ROOT=/app
ENV EU_DATA_MODE=fixture
ENV EU_DATA_STORAGE=local
ENV EU_DATA_LAKE_URI=/data/lake
ENV EU_DATA_WAREHOUSE=/data/warehouse/eu_data.duckdb
ENV EU_DATA_EXPORT_DIR=/data/export
ENV EU_DATA_API_DB=/data/api/tenants.sqlite
ENV EU_DATA_KEY_REGISTRY=sqlite

RUN pip install --no-cache-dir uv

COPY pyproject.toml README.md ./
COPY src ./src
COPY api ./api
COPY dagster_app ./dagster_app
COPY dbt_project ./dbt_project
COPY contracts ./contracts
COPY sharing ./sharing
COPY docs ./docs
COPY tests/fixtures ./tests/fixtures
COPY workspace.yaml ./workspace.yaml

RUN uv pip install --system .

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "eu_data_platform.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
