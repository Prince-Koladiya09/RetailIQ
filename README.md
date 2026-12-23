# RetailIQ

Retail analytics on observed transactions, demand, reviews and randomized campaign data. The ten workspaces share versioned datasets, background jobs and controlled model approvals. See [implementation audit](docs/capabilities.md) and [measured results](docs/observed.json).

![Olist executive report](docs/overview.png)

## Real datasets

The default Compose deployment requires real inputs. Prepare the [local data catalog](docs/catalog.md) before starting. Input data and private checkpoints stay outside Git.

## Docker quick start

Use Docker Desktop with Linux containers and Python 3.12 to generate a local database password once. Skip the first command if you already configured .env. Use a URL-safe password. Keep .env private.

```sh
python -c "import secrets;open('.env','x').write('POSTGRES_PASSWORD='+secrets.token_hex(24)+'\n')"
docker compose up -d --build
docker compose exec -T api python -m retailiq token admin
```

Open [the dashboard](http://127.0.0.1:3210) and paste the last command's output into Access token. [Interactive API](http://127.0.0.1:8210/docs) and [readiness](http://127.0.0.1:8210/health/ready) are local. Setup migrates PostgreSQL. Open Data explorer to import a prepared source or use the bulk load command in the catalog guide. First build downloads dependencies. Stop with `docker compose down`. Named volumes persist. Use `docker compose up -d` to restart.

## Native test environment

The separate test environment uses deterministic fixtures for CI. Use uv, Python 3.12, Node 24 and npm. Run from the repository root. After the first install use uv sync --locked --offline and npm --prefix web ci --offline with warm caches.

```sh
uv sync --locked
npm --prefix web ci
uv run python -m retailiq demo
uv run python -m retailiq token admin
uv run uvicorn retailiq.api:app --port 8000
```

In two separate terminals run `uv run python -m retailiq.jobs` and `npm --prefix web run dev -- --port 3211`. Visit http://127.0.0.1:3211. Native mode uses .local/metadata.db. Keep tokens, databases and private artifacts in their originating environment.

## Workspaces

Use the sidebar to switch analyses. Each screen selects a compatible source when available. The header identifies the exact dataset and snapshot. Run analysis submits a new job. Use Model comparison for validation results, versions and approvals. MLOps shows status and drift. The [capability matrix](docs/capabilities.md) documents units, limits and what ran offline.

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
