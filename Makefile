bootstrap:
	uv sync --locked
	npm --prefix web ci
lint:
	uv run ruff check retailiq tests
	uv run ruff format --check retailiq tests
typecheck:
	uv run mypy retailiq
	npm --prefix web run check
test:
	uv run python -m pytest -q
test-integration:
	uv run python -m pytest -q -k integration
up:
	docker compose up -d --build
down:
	docker compose down
migrate:
	uv run python -c "from retailiq.db import migrate; migrate()"
seed smoke demo benchmark:
	uv run python -m retailiq $@
verify: lint typecheck test demo
	npm --prefix web run build
