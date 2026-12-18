import os
import sqlite3
from typing import Any

DB_PATH = os.getenv("DB_PATH", "/app/data/onion_dir.db")

SCHEMA_AND_SEED_SQL = """
CREATE TABLE IF NOT EXISTS onion_services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    onion_address TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL CHECK (
        category IN ('search', 'news', 'email', 'whistleblowing', 'archive', 'privacy_tools', 'government')
    ),
    requires_tor_browser INTEGER NOT NULL DEFAULT 1,
    verified_against_clearnet INTEGER NOT NULL DEFAULT 1,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS service_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL REFERENCES onion_services(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('reachable', 'degraded', 'unreachable')),
    latency_ms INTEGER CHECK (latency_ms >= 0),
    observed_via TEXT NOT NULL DEFAULT 'tor_circuit',
    checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | None = None, seed: bool = True) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_AND_SEED_SQL)
        if not seed:
            return

        if conn.execute("SELECT COUNT(*) FROM onion_services").fetchone()[0]:
            return

        services = [
            ("DuckDuckGo", "duckduckgogg42xjoc72x3sjasowoarfbgcmvfimaftt6twagswzczad.onion", "search", 1, 1, "Clearnet search via Tor"),
            ("Ahmia", "juhanurmihxlp77nkq76byazcldy2hlmovfu2epvl5ankdibsot4csyd.onion", "search", 1, 1, "Filtered dark web search engine"),
            ("BBC News", "bbcnewsd73hkzno2ini43t4gblxvycyac5aw4gnv7t2rccijh7745uqd.onion", "news", 1, 1, "International news mirror"),
            ("The New York Times", "nytimesn7cgmftshazwhfgzm37qxb44r64ytbb2dj3x62d2lljsciiyd.onion", "news", 1, 1, "News mirror"),
            ("Deutsche Welle (DW)", "dwnewsgngmhlplxy6o2twtfgjnrnjxbegbwqx6wnotdhkzt562tszfid.onion", "news", 1, 1, "News mirror"),
            ("Proton Mail", "protonmailrmez3lotccipshtkleegetolb73fuirgj7r4o4vfu7ozyd.onion", "email", 1, 1, "Encrypted email"),
            ("SecureDrop (Directory)", "sdolvtfhatvsysc6l34d65ymdwxcujausv7k5jk4cy5ttzhjoi6fzvyd.onion", "whistleblowing", 1, 1, "Whistleblower submission platform"),
            ("ProPublica (SecureDrop)", "33xu4yhum2eiisxm6fntaslayop76fvaqgt3ak5dakdm3t7cub25cead.onion", "whistleblowing", 1, 1, "Investigative news tip line"),
            ("Internet Archive", "archivep75mbjunhxc6x4j5mwjmomyxb573v42baldlqu56ruil2oiad.onion", "archive", 1, 1, "Web archive"),
            ("Amnesty International", "amnestyl337aduwuvpf57irfl54ggtnuera45ygcxzuftwxjvvmpuzqd.onion", "privacy_tools", 1, 1, "Human rights organization"),
            ("Mullvad", "o54hon2e2vj6c7m3aqqu6uyece65by3vgoxxhlqlsvkmacw6a7m7kiad.onion", "privacy_tools", 1, 1, "Privacy VPN provider"),
            ("Tails", "tzoz3bensgxyzs7da7lpgsn3a74h7hlbm4wa6ytq2tg6ktd57w22vqqd.onion", "privacy_tools", 1, 1, "Privacy-focused operating system"),
            ("Debian", "5ekxbftvqg26oir5wle3p27ax3wksbxcecnm6oemju7bjra2pn26s3qd.onion", "privacy_tools", 1, 1, "Linux OS and package mirror"),
            ("CIA", "ciadotgov4sjwlzihbbgxnqg3xiyrg7so2r2o3lt5wz5ypk4sxyjstad.onion", "government", 1, 1, "Government agency portal"),
        ]

        conn.executemany(
            """
            INSERT INTO onion_services (name, onion_address, category, requires_tor_browser, verified_against_clearnet, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            services,
        )

        svc_ids = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM onion_services")}

        conn.executemany(
            """
            INSERT INTO service_checks (service_id, status, latency_ms, observed_via)
            VALUES (?, ?, ?, ?)
            """,
            [
                (svc_ids["DuckDuckGo"], "reachable", 420, "tor_circuit"),
                (svc_ids["Ahmia"], "reachable", 610, "tor_circuit"),
                (svc_ids["BBC News"], "reachable", 530, "tor_circuit"),
                (svc_ids["Proton Mail"], "reachable", 495, "tor_circuit"),
                (svc_ids["Internet Archive"], "degraded", 1850, "tor_circuit"),
            ],
        )


def run_readonly_query(sql: str, params: tuple[Any, ...] = (), db_path: str | None = None) -> list[dict[str, Any]]:
    cleaned = sql.strip().lstrip("(").lower()
    if not (cleaned.startswith("select") or cleaned.startswith("with")):
        raise ValueError("Only read-only SELECT or WITH queries are allowed.")
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def log_service_check(
    name_or_onion: str,
    status: str,
    latency_ms: int | None = None,
    observed_via: str = "tor_circuit",
    db_path: str | None = None,
) -> dict[str, Any]:
    allowed = {"reachable", "degraded", "unreachable"}
    if status not in allowed:
        raise ValueError(f"Invalid status '{status}'. Must be one of {sorted(allowed)}.")
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM onion_services WHERE name = ? OR onion_address = ?",
            (name_or_onion, name_or_onion),
        ).fetchone()
        if not row:
            raise ValueError(f"Unknown service: {name_or_onion}")
        cur = conn.execute(
            """
            INSERT INTO service_checks (service_id, status, latency_ms, observed_via)
            VALUES (?, ?, ?, ?)
            """,
            (row["id"], status, latency_ms, observed_via),
        )
        inserted = conn.execute("SELECT * FROM service_checks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(inserted)


if __name__ == "__main__":
    init_db(seed=True)
    print(f"Initialized Onion directory database at {DB_PATH}")