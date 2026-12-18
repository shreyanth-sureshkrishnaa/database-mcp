# Local MCP Server (`OnionDirectoryMCP`)

A lightweight, containerized [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server built with **FastMCP** and **SQLite**. It exposes a local directory of verified `.onion` services and reachability check logs over HTTP.

---

## Features

- **Streamable HTTP MCP Server** — Served via `FastMCP("OnionDirectoryMCP")` on `0.0.0.0:8000`.
- **SQLite Persistence** — Auto-initializes and seeds `onion_services` (14 services across 7 categories) and `service_checks` on startup.
- **Read-Only SQL Querying** — Enforces `SELECT` / `WITH` queries for safe inspection by MCP clients.
- **Reachability Logging** — Record service status (`reachable`, `degraded`, `unreachable`), latency, and circuit metadata.
- **Docker-Ready** — Packaged with `python:3.14-slim` and `uv` with persistent volume support for `/app/data`.

---

## Project Structure

```text
local-mcp-server/
├── Dockerfile          # Container image definition (Python 3.14 + uv)
├── LICENSE             # MIT License
├── pyproject.toml      # Project metadata and dependencies
├── README.md
├── data/               # Local data directory
└── src/
    ├── db.py           # SQLite schema, seed data, and query/logging helpers
    └── server.py       # FastMCP server and tool definitions
```

---

## MCP Tools

| Tool | Parameters | Description |
| :--- | :--- | :--- |
| `schema_overview` | — | Returns all tables and column definitions (`name`, `type`, `pk`) in the SQLite database. |
| `query_onion_db` | `sql: str` | Executes a read-only `SELECT` or `WITH` query against `onion_services` and `service_checks`. |
| `record_check` | `name_or_onion: str`<br>`status: str`<br>`latency_ms: int \| None = None`<br>`observed_via: str = "tor_circuit"` | Logs a reachability check (`reachable`, `degraded`, or `unreachable`) for a service by name or `.onion` address. |

---

## Database Schema

- **`onion_services`**: `id`, `name`, `onion_address`, `category` (`search`, `news`, `email`, `whistleblowing`, `archive`, `privacy_tools`, `government`), `requires_tor_browser`, `verified_against_clearnet`, `notes`
- **`service_checks`**: `id`, `service_id` (FK → `onion_services.id`), `status`, `latency_ms`, `observed_via`, `checked_at`

---

## Getting Started

### Prerequisites

- **Docker** (recommended), or
- **Python 3.14+** and **[uv](https://docs.astral.sh/uv/)** for local execution

### Run with Docker

Build the image and start the container with a persistent volume for the SQLite database:

```bash
docker build -t local-mcp-server .
docker run -d \
  --name local-mcp-server \
  -p 8000:8000 \
  -v onion-mcp-data:/app/data \
  local-mcp-server
```

> **Note:** If `docker build` fails on Linux due to container DNS resolution, pass `--network=host`:
> ```bash
> docker build --network=host -t local-mcp-server .
> ```

### Run Locally

Install dependencies with `uv` and start the server (set `DB_PATH` so the database is written locally instead of `/app/data/onion_dir.db`):

```bash
uv sync --no-dev --no-install-project
DB_PATH=./data/onion_dir.db uv run --no-sync python src/server.py
```

The MCP server listens on `http://0.0.0.0:8000` (MCP endpoint: `http://localhost:8000/mcp`).

---

## Configuration

| Environment Variable | Default | Description |
| :--- | :--- | :--- |
| `DB_PATH` | `/app/data/onion_dir.db` | Path to the SQLite database file. Parent directories are created automatically. |

---

## License

This project is licensed under the [MIT License](LICENSE).
