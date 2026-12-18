FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml ./
RUN uv sync --no-dev --no-install-project

COPY src/db.py src/server.py ./
ENV DB_PATH=/app/data/onion_dir.db

EXPOSE 8000
CMD ["uv", "run", "--no-sync", "python", "server.py"]