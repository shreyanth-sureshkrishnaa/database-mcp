from fastmcp import FastMCP
from db import get_connection, init_db, log_service_check, run_readonly_query

init_db(seed=True)
mcp = FastMCP("OnionDirectoryMCP")


@mcp.tool
def schema_overview() -> dict[str, list[dict]]:
    """Return tables and columns for the onion directory database."""
    overview: dict[str, list[dict]] = {}
    with get_connection() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        for t in tables:
            cols = conn.execute(f"PRAGMA table_info({t['name']})").fetchall()
            overview[t["name"]] = [
                {"name": c["name"], "type": c["type"], "pk": bool(c["pk"])}
                for c in cols
            ]
    return overview


@mcp.tool
def query_onion_db(sql: str) -> list[dict]:
    """Run a read-only SELECT or WITH query against onion_services and service_checks."""
    return run_readonly_query(sql)


@mcp.tool
def record_check(
    name_or_onion: str,
    status: str,
    latency_ms: int | None = None,
    observed_via: str = "tor_circuit",
) -> dict:
    """Log a reachability check ('reachable', 'degraded', or 'unreachable') for a service."""
    return log_service_check(name_or_onion, status, latency_ms, observed_via)


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)