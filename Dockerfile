FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev && useradd -m retail && mkdir .local && chown retail .local
COPY retailiq retailiq
ENV PATH="/app/.venv/bin:$PATH"
USER retail
CMD ["uvicorn","retailiq.api:app","--host","0.0.0.0"]
