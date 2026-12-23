# RetailIQ

A local retail analytics workspace with FastAPI, a SQL-backed worker, Next.js and private Parquet snapshots. Explore synthetic order history, compare fitted models, inspect uncertainty and run non-actuating scenarios. This is a development release with [known limits](docs/coverage.md).

![Synthetic dashboard showing 4,705 orders](docs/overview.png)

## Real datasets

Open **Data hub → Import** to choose Olist, Online Retail II, M5, Instacart or IEEE-CIS. Follow the [catalog guide](docs/catalog.md) to prepare local inputs on a fresh installation. The source files stay outside Git. Use the snapshot selector to switch reports.

## Docker quick start

Use Docker Desktop with Linux containers and Python 3.12 to generate a local database password once. Skip the first command if you already configured .env. Use a URL-safe password. Keep .env private.

```sh
python -c "import secrets;open('.env','x').write('POSTGRES_PASSWORD='+secrets.token_hex(24)+'\n')"
docker compose up -d --build
docker compose exec -T api python -m retailiq token admin
```

Open [the dashboard](http://127.0.0.1:3210) and paste the last command's output into Access token. [Interactive API](http://127.0.0.1:8210/docs) and [readiness](http://127.0.0.1:8210/health/ready) are local. Setup migrates PostgreSQL and runs all synthetic tasks. First build downloads dependencies. Stop with `docker compose down`. Named volumes persist. Use `docker compose up -d` to restart.

## Native CPU environment

Use uv, Python 3.12, Node 24 and npm. Run from the repository root. After the first install use uv sync --locked --offline and npm --prefix web ci --offline with warm caches.

```sh
uv sync --locked
npm --prefix web ci
uv run python -m retailiq demo
uv run python -m retailiq token admin
uv run uvicorn retailiq.api:app --port 8000
```

In two separate terminals run `uv run python -m retailiq.jobs` and `npm --prefix web run dev -- --port 3211`. Visit http://127.0.0.1:3211. Native mode uses .local/metadata.db. Keep tokens, databases and private artifacts in their originating environment.

## Walkthrough

1. Review monthly sales and filter the trend table. Export aggregate JSON. Data hub shows manifest checksums, column names, coverage and feature materialization.
2. In Customers compare churn validation and test scores. Sales includes a seven-day SKU forecast. Expand series to see quantities, residual bounds and coverage. Discovery lists rankings and basket rules. Risk shows alerts for investigation.
3. Under Models, inspect the artifact ID and validation metrics. An admin can promote with a reason. Run again, promote a second version and roll back. Predictions are available under /api/v1/predictions/{task}/{snapshot} for promoted churn, sales and CLV.
4. Evidence uses generated samples. Decisions simulates pricing, inventory and reward policies without executing changes. Operations lists jobs, errors and drift. Select an earlier run to compare results.

Use viewer for read-only access, analyst for reports and scenarios, engineer to train and admin for promotion. Generate a token by substituting the role in the token command. These identities are for trusted local development.

## Verify

```sh
uv run ruff check retailiq tests scripts
uv run ruff format --check retailiq tests scripts
uv run mypy retailiq
uv run python -m pytest -q
npm --prefix web run build
npm --prefix web run check
uv run python scripts/e2e.py
uv run python scripts/benchmark.py
```

The browser suite requires Playwright Chromium installed with `npx playwright install chromium` from web/ and free ports 8000 and 3100. TEST_DB can select a fresh disposable PostgreSQL database for tests. Never point it at live data.

See [data](docs/data.md), [models](docs/models.md), [benchmark](docs/benchmark.json), [operations](docs/operations.md), [phase evidence](docs/phases), [OpenAPI](openapi.json) and the original [design](docs/specs).
