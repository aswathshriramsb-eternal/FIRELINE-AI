"""Migrate FIRELINE ALERT SQLite data to external PostgreSQL (e.g. Neon Free Tier).

Usage:
  pip install psycopg[binary]
  python FIRELINE-ALERT/backend/scripts/migrate_sqlite_to_postgres.py --postgres-url "$DATABASE_URL"
"""
from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

TABLES = (
    "alerts",
    "incidents",
    "operations_alerts",
    "community_subscriptions",
    "community_alerts",
    "device_tokens",
    "delivery_records",
    "audit_logs",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate SQLite alert records into PostgreSQL")
    parser.add_argument(
        "--sqlite",
        default=str(Path(__file__).resolve().parents[1] / "fireline_alerts.db"),
        help="Path to SQLite database",
    )
    parser.add_argument(
        "--postgres-url",
        default=os.environ.get("DATABASE_URL", ""),
        help="PostgreSQL connection string (Neon/Supabase)",
    )
    args = parser.parse_args()
    if not args.postgres_url:
        raise SystemExit("ERROR: --postgres-url or DATABASE_URL is required.")

    import psycopg  # optional dependency

    schema_sql = (Path(__file__).resolve().parents[1] / "migrations" / "postgres_schema.sql").read_text(encoding="utf-8")
    sq = sqlite3.connect(args.sqlite)
    sq.row_factory = sqlite3.Row

    with psycopg.connect(args.postgres_url) as pg:
        with pg.cursor() as cur:
            cur.execute(schema_sql)
            for tbl in TABLES:
                rows = sq.execute(f"SELECT * FROM {tbl}").fetchall()
                if not rows:
                    print(f"{tbl}: 0 rows")
                    continue
                cols = list(rows[0].keys())
                ph = ", ".join(["%s"] * len(cols))
                col_sql = ", ".join(cols)
                cur.executemany(
                    f"INSERT INTO {tbl} ({col_sql}) VALUES ({ph}) ON CONFLICT DO NOTHING",
                    [tuple(r[c] for c in cols) for r in rows],
                )
                print(f"{tbl}: migrated {len(rows)} rows")
        pg.commit()
    sq.close()
    print("Migration complete.")


if __name__ == "__main__":
    main()
