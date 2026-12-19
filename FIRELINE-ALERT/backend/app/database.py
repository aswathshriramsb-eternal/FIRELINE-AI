"""SQLite persistence, store-and-forward queue, and delivery tracking for FIRELINE ALERT."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from app.models import AlertRecord, DeliveryStatus, utc_now_iso

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "fireline_alerts.db"


def get_db_path() -> Path:
    env_path = os.environ.get("FIRELINE_ALERT_DB")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL UNIQUE,
                source TEXT NOT NULL,
                simulation_mode INTEGER NOT NULL,
                severity TEXT NOT NULL,
                location_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                affected_zone TEXT NOT NULL,
                message TEXT NOT NULL,
                detected_at TEXT NOT NULL,
                status TEXT NOT NULL,
                delivery_status TEXT NOT NULL DEFAULT 'PENDING',
                delivery_attempts INTEGER NOT NULL DEFAULT 0,
                last_delivery_attempt_at TEXT,
                acknowledged_at TEXT
            )
            """
        )
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(alerts)").fetchall()}
        if "delivery_status" not in cols:
            conn.execute("ALTER TABLE alerts ADD COLUMN delivery_status TEXT NOT NULL DEFAULT 'PENDING'")
        if "delivery_attempts" not in cols:
            conn.execute("ALTER TABLE alerts ADD COLUMN delivery_attempts INTEGER NOT NULL DEFAULT 0")
        if "last_delivery_attempt_at" not in cols:
            conn.execute("ALTER TABLE alerts ADD COLUMN last_delivery_attempt_at TEXT")
        if "acknowledged_at" not in cols:
            conn.execute("ALTER TABLE alerts ADD COLUMN acknowledged_at TEXT")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_detected_at ON alerts(detected_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_delivery ON alerts(delivery_status)")
        conn.commit()


def _row_to_record(row: sqlite3.Row) -> AlertRecord:
    return AlertRecord(
        alert_id=row["alert_id"],
        incident_id=row["incident_id"],
        source=row["source"],
        simulation_mode=bool(row["simulation_mode"]),
        severity=row["severity"],
        location_name=row["location_name"],
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        affected_zone=row["affected_zone"],
        message=row["message"],
        detected_at=row["detected_at"],
        status=row["status"],
        delivery_status=row["delivery_status"],
        delivery_attempts=int(row["delivery_attempts"]),
        last_delivery_attempt_at=row["last_delivery_attempt_at"],
        acknowledged_at=row["acknowledged_at"],
    )


def insert_alert_if_new(record: AlertRecord, db_path: Path | None = None) -> tuple[AlertRecord, bool]:
    with _connect(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM alerts WHERE incident_id = ? OR alert_id = ? LIMIT 1",
            (record.incident_id, record.alert_id),
        ).fetchone()
        if existing is not None:
            return _row_to_record(existing), False

        conn.execute(
            """
            INSERT INTO alerts (
                alert_id, incident_id, source, simulation_mode, severity,
                location_name, latitude, longitude, affected_zone, message,
                detected_at, status, delivery_status, delivery_attempts,
                last_delivery_attempt_at, acknowledged_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.alert_id,
                record.incident_id,
                record.source,
                1 if record.simulation_mode else 0,
                record.severity,
                record.location_name,
                record.latitude,
                record.longitude,
                record.affected_zone,
                record.message,
                record.detected_at,
                record.status,
                record.delivery_status,
                record.delivery_attempts,
                record.last_delivery_attempt_at,
                record.acknowledged_at,
            ),
        )
        conn.commit()
        return record, True


def update_delivery_status(
    alert_id: str,
    delivery_status: DeliveryStatus,
    increment_attempt: bool = True,
    db_path: Path | None = None,
) -> AlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        if increment_attempt:
            conn.execute(
                """
                UPDATE alerts
                SET delivery_status = ?,
                    delivery_attempts = delivery_attempts + 1,
                    last_delivery_attempt_at = ?
                WHERE alert_id = ?
                """,
                (delivery_status, ts, alert_id),
            )
        else:
            conn.execute(
                "UPDATE alerts SET delivery_status = ?, last_delivery_attempt_at = ? WHERE alert_id = ?",
                (delivery_status, ts, alert_id),
            )
        conn.commit()
        row = conn.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_record(row) if row is not None else None


def list_pending_alerts(limit: int = 100, db_path: Path | None = None) -> list[AlertRecord]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM alerts
            WHERE delivery_status IN ('PENDING', 'FAILED_RETRY_QUEUED')
              AND delivery_attempts < 10
            ORDER BY detected_at ASC
            LIMIT ?
            """,
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [_row_to_record(r) for r in rows]


def list_alerts(
    severity: str | None = None,
    status: str | None = None,
    since: str | None = None,
    limit: int = 200,
    db_path: Path | None = None,
) -> list[AlertRecord]:
    clauses: list[str] = []
    params: list[Any] = []
    if severity:
        clauses.append("severity = ?")
        params.append(severity.upper())
    if status:
        clauses.append("status = ?")
        params.append(status.upper())
    if since:
        clauses.append("detected_at > ?")
        params.append(since)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM alerts {where} ORDER BY detected_at DESC LIMIT ?"
    params.append(max(1, min(int(limit), 1000)))
    with _connect(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_record(r) for r in rows]


def get_alert(alert_id: str, db_path: Path | None = None) -> AlertRecord | None:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_record(row) if row is not None else None


def acknowledge_alert(alert_id: str, db_path: Path | None = None) -> AlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            "UPDATE alerts SET status = 'ACKNOWLEDGED', acknowledged_at = COALESCE(acknowledged_at, ?) WHERE alert_id = ?",
            (ts, alert_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_record(row) if row is not None else None
