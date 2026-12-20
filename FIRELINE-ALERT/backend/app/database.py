"""SQLite persistence for Shared Incidents, System A Operations, System B Community, Devices, Deliveries & Audit Logs."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.models import (
    AlertRecord,
    AuditLogEntry,
    CommunityAlertRecord,
    CommunitySubscriptionRecord,
    DeliveryRecord,
    DeliveryStatus,
    DeviceRecord,
    ImpactBBox,
    IncidentRecord,
    MatchedSubscriptionInfo,
    OperationsAlertRecord,
    utc_now_iso,
)
from app.security import mask_token

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "fireline_alerts.db"


def get_db_path() -> Path:
    env_path = os.environ.get("FIRELINE_ALERT_DB")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: Path | None = None) -> None:
    with _connect(db_path) as conn:
        # Legacy Model 10 table preserved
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

        # Shared incident database
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                source TEXT NOT NULL,
                simulation_mode INTEGER NOT NULL,
                is_verified_observation INTEGER NOT NULL,
                is_ml_prediction_only INTEGER NOT NULL,
                severity TEXT NOT NULL,
                location_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                impact_radius_km REAL NOT NULL,
                impact_bbox_json TEXT,
                affected_zone TEXT NOT NULL,
                affected_settlements_json TEXT NOT NULL,
                summary TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # System A: Internal Operations Alerts
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS operations_alerts (
                alert_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                location_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                affected_zone TEXT NOT NULL,
                source TEXT NOT NULL,
                simulation_mode INTEGER NOT NULL,
                target_roles_json TEXT NOT NULL,
                title_en TEXT NOT NULL,
                title_ta TEXT NOT NULL,
                message_en TEXT NOT NULL,
                message_ta TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                delivery_status TEXT NOT NULL DEFAULT 'PENDING',
                delivery_attempts INTEGER NOT NULL DEFAULT 0,
                ws_delivered_count INTEGER NOT NULL DEFAULT 0,
                fcm_sent_count INTEGER NOT NULL DEFAULT 0,
                fcm_failed_count INTEGER NOT NULL DEFAULT 0,
                last_delivery_attempt_at TEXT,
                acknowledged_at TEXT,
                acknowledged_by TEXT,
                UNIQUE(incident_id, event_type)
            )
            """
        )

        # System B: Voluntary Community Subscriptions
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS community_subscriptions (
                subscription_id TEXT PRIMARY KEY,
                subscriber_label TEXT NOT NULL,
                locality_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                radius_km REAL NOT NULL,
                language_pref TEXT NOT NULL,
                location_consent_granted INTEGER NOT NULL,
                delivery_channel TEXT NOT NULL,
                device_id TEXT,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
            """
        )

        # System B: Proposed / Approved / Rejected / Dispatched Community Warnings
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS community_alerts (
                alert_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                state TEXT NOT NULL,
                severity TEXT NOT NULL,
                location_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                impact_radius_km REAL NOT NULL,
                source TEXT NOT NULL,
                simulation_mode INTEGER NOT NULL,
                is_ml_prediction_only INTEGER NOT NULL,
                public_broadcast_enabled INTEGER NOT NULL,
                title_en TEXT NOT NULL,
                title_ta TEXT NOT NULL,
                message_en TEXT NOT NULL,
                message_ta TEXT NOT NULL,
                affected_settlements_json TEXT NOT NULL,
                matched_subscriptions_json TEXT NOT NULL,
                matched_count INTEGER NOT NULL,
                proposed_by TEXT NOT NULL,
                proposed_at TEXT NOT NULL,
                approved_by TEXT,
                approved_role TEXT,
                approved_at TEXT,
                approval_note TEXT,
                delivery_status TEXT NOT NULL DEFAULT 'PENDING',
                delivery_attempts INTEGER NOT NULL DEFAULT 0,
                ws_delivered_count INTEGER NOT NULL DEFAULT 0,
                fcm_sent_count INTEGER NOT NULL DEFAULT 0,
                fcm_failed_count INTEGER NOT NULL DEFAULT 0,
                last_delivery_attempt_at TEXT
            )
            """
        )

        # Device Tokens (separated by audience: OPERATIONS vs COMMUNITY)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS device_tokens (
                device_id TEXT PRIMARY KEY,
                fcm_token TEXT,
                platform TEXT NOT NULL,
                audience TEXT NOT NULL,
                role_or_locality TEXT NOT NULL,
                language_pref TEXT NOT NULL,
                consent_granted INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # Per-attempt delivery tracking
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS delivery_records (
                delivery_id TEXT PRIMARY KEY,
                alert_id TEXT NOT NULL,
                incident_id TEXT NOT NULL,
                channel_scope TEXT NOT NULL,
                transport TEXT NOT NULL,
                recipient_ref TEXT NOT NULL,
                status TEXT NOT NULL,
                attempt_count INTEGER NOT NULL,
                error_detail TEXT,
                attempted_at TEXT NOT NULL
            )
            """
        )

        # Security & approval audit log
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                audit_id TEXT PRIMARY KEY,
                actor TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_detected_at ON alerts(detected_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ops_ts ON operations_alerts(timestamp DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_comm_state ON community_alerts(state)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_delivery_alert ON delivery_records(alert_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_logs(created_at DESC)")
        conn.commit()


# ---------------------------------------------------------------------------
# Legacy Model 10 functions (kept intact)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Shared Incidents CRUD
# ---------------------------------------------------------------------------

def _row_to_incident(row: sqlite3.Row) -> IncidentRecord:
    bbox_raw = json.loads(row["impact_bbox_json"]) if row["impact_bbox_json"] else None
    return IncidentRecord(
        incident_id=row["incident_id"],
        event_type=row["event_type"],
        source=row["source"],
        simulation_mode=bool(row["simulation_mode"]),
        is_verified_observation=bool(row["is_verified_observation"]),
        is_ml_prediction_only=bool(row["is_ml_prediction_only"]),
        severity=row["severity"],
        location_name=row["location_name"],
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        impact_radius_km=float(row["impact_radius_km"]),
        impact_bbox=ImpactBBox(**bbox_raw) if bbox_raw else None,
        affected_zone=row["affected_zone"],
        affected_settlements=json.loads(row["affected_settlements_json"]),
        summary=row["summary"],
        metadata=json.loads(row["metadata_json"]),
        created_at=row["created_at"],
    )


def upsert_incident(record: IncidentRecord, db_path: Path | None = None) -> tuple[IncidentRecord, bool]:
    with _connect(db_path) as conn:
        existing = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (record.incident_id,)).fetchone()
        if existing is not None:
            return _row_to_incident(existing), False
        conn.execute(
            """
            INSERT INTO incidents (
                incident_id, event_type, source, simulation_mode,
                is_verified_observation, is_ml_prediction_only, severity,
                location_name, latitude, longitude, impact_radius_km, impact_bbox_json,
                affected_zone, affected_settlements_json, summary, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.incident_id,
                record.event_type,
                record.source,
                1 if record.simulation_mode else 0,
                1 if record.is_verified_observation else 0,
                1 if record.is_ml_prediction_only else 0,
                record.severity,
                record.location_name,
                record.latitude,
                record.longitude,
                record.impact_radius_km,
                json.dumps(record.impact_bbox.model_dump()) if record.impact_bbox else None,
                record.affected_zone,
                json.dumps(record.affected_settlements),
                record.summary,
                json.dumps(record.metadata),
                record.created_at,
            ),
        )
        conn.commit()
        return record, True


def get_incident(incident_id: str, db_path: Path | None = None) -> IncidentRecord | None:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
        return _row_to_incident(row) if row is not None else None


def list_incidents(limit: int = 200, db_path: Path | None = None) -> list[IncidentRecord]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [_row_to_incident(r) for r in rows]


# ---------------------------------------------------------------------------
# System A: Operations Alerts CRUD
# ---------------------------------------------------------------------------

def _row_to_ops(row: sqlite3.Row) -> OperationsAlertRecord:
    return OperationsAlertRecord(
        alert_id=row["alert_id"],
        incident_id=row["incident_id"],
        event_type=row["event_type"],
        severity=row["severity"],
        timestamp=row["timestamp"],
        location_name=row["location_name"],
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        affected_zone=row["affected_zone"],
        source=row["source"],
        simulation_mode=bool(row["simulation_mode"]),
        target_roles=json.loads(row["target_roles_json"]),
        title_en=row["title_en"],
        title_ta=row["title_ta"],
        message_en=row["message_en"],
        message_ta=row["message_ta"],
        status=row["status"],
        delivery_status=row["delivery_status"],
        delivery_attempts=int(row["delivery_attempts"]),
        ws_delivered_count=int(row["ws_delivered_count"]),
        fcm_sent_count=int(row["fcm_sent_count"]),
        fcm_failed_count=int(row["fcm_failed_count"]),
        last_delivery_attempt_at=row["last_delivery_attempt_at"],
        acknowledged_at=row["acknowledged_at"],
        acknowledged_by=row["acknowledged_by"],
    )


def insert_ops_alert_if_new(record: OperationsAlertRecord, db_path: Path | None = None) -> tuple[OperationsAlertRecord, bool]:
    with _connect(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM operations_alerts WHERE alert_id = ? OR (incident_id = ? AND event_type = ?) LIMIT 1",
            (record.alert_id, record.incident_id, record.event_type),
        ).fetchone()
        if existing is not None:
            return _row_to_ops(existing), False
        conn.execute(
            """
            INSERT INTO operations_alerts (
                alert_id, incident_id, event_type, severity, timestamp,
                location_name, latitude, longitude, affected_zone, source,
                simulation_mode, target_roles_json, title_en, title_ta,
                message_en, message_ta, status, delivery_status, delivery_attempts,
                ws_delivered_count, fcm_sent_count, fcm_failed_count,
                last_delivery_attempt_at, acknowledged_at, acknowledged_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.alert_id,
                record.incident_id,
                record.event_type,
                record.severity,
                record.timestamp,
                record.location_name,
                record.latitude,
                record.longitude,
                record.affected_zone,
                record.source,
                1 if record.simulation_mode else 0,
                json.dumps(record.target_roles),
                record.title_en,
                record.title_ta,
                record.message_en,
                record.message_ta,
                record.status,
                record.delivery_status,
                record.delivery_attempts,
                record.ws_delivered_count,
                record.fcm_sent_count,
                record.fcm_failed_count,
                record.last_delivery_attempt_at,
                record.acknowledged_at,
                record.acknowledged_by,
            ),
        )
        conn.commit()
        return record, True


def update_ops_delivery(
    alert_id: str,
    delivery_status: DeliveryStatus,
    ws_count: int = 0,
    fcm_sent: int = 0,
    fcm_failed: int = 0,
    increment_attempt: bool = True,
    db_path: Path | None = None,
) -> OperationsAlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        if increment_attempt:
            conn.execute(
                """
                UPDATE operations_alerts
                SET delivery_status = ?,
                    delivery_attempts = delivery_attempts + 1,
                    ws_delivered_count = ws_delivered_count + ?,
                    fcm_sent_count = fcm_sent_count + ?,
                    fcm_failed_count = fcm_failed_count + ?,
                    last_delivery_attempt_at = ?
                WHERE alert_id = ?
                """,
                (delivery_status, ws_count, fcm_sent, fcm_failed, ts, alert_id),
            )
        else:
            conn.execute(
                "UPDATE operations_alerts SET delivery_status = ?, last_delivery_attempt_at = ? WHERE alert_id = ?",
                (delivery_status, ts, alert_id),
            )
        conn.commit()
        row = conn.execute("SELECT * FROM operations_alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_ops(row) if row is not None else None


def list_ops_alerts(
    severity: str | None = None,
    status: str | None = None,
    limit: int = 200,
    db_path: Path | None = None,
) -> list[OperationsAlertRecord]:
    clauses: list[str] = []
    params: list[Any] = []
    if severity:
        clauses.append("severity = ?")
        params.append(severity.upper())
    if status:
        clauses.append("status = ?")
        params.append(status.upper())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 500)))
    with _connect(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM operations_alerts {where} ORDER BY timestamp DESC LIMIT ?",
            params,
        ).fetchall()
        return [_row_to_ops(r) for r in rows]


def list_pending_ops_alerts(limit: int = 100, db_path: Path | None = None) -> list[OperationsAlertRecord]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM operations_alerts
            WHERE delivery_status IN ('PENDING', 'FAILED_RETRY_QUEUED') AND delivery_attempts < 10
            ORDER BY timestamp ASC LIMIT ?
            """,
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [_row_to_ops(r) for r in rows]


def acknowledge_ops_alert(alert_id: str, actor_id: str, db_path: Path | None = None) -> OperationsAlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE operations_alerts
            SET status = 'ACKNOWLEDGED',
                acknowledged_at = COALESCE(acknowledged_at, ?),
                acknowledged_by = COALESCE(acknowledged_by, ?)
            WHERE alert_id = ?
            """,
            (ts, actor_id, alert_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM operations_alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_ops(row) if row is not None else None


# ---------------------------------------------------------------------------
# System B: Community Subscriptions & Community Alerts CRUD
# ---------------------------------------------------------------------------

def _row_to_sub(row: sqlite3.Row) -> CommunitySubscriptionRecord:
    return CommunitySubscriptionRecord(
        subscription_id=row["subscription_id"],
        subscriber_label=row["subscriber_label"],
        locality_name=row["locality_name"],
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        radius_km=float(row["radius_km"]),
        language_pref=row["language_pref"],
        location_consent_granted=bool(row["location_consent_granted"]),
        delivery_channel=row["delivery_channel"],
        device_id=row["device_id"],
        active=bool(row["active"]),
        created_at=row["created_at"],
    )


def save_community_subscription(sub: CommunitySubscriptionRecord, db_path: Path | None = None) -> CommunitySubscriptionRecord:
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO community_subscriptions (
                subscription_id, subscriber_label, locality_name, latitude, longitude,
                radius_km, language_pref, location_consent_granted, delivery_channel,
                device_id, active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sub.subscription_id,
                sub.subscriber_label,
                sub.locality_name,
                sub.latitude,
                sub.longitude,
                sub.radius_km,
                sub.language_pref,
                1 if sub.location_consent_granted else 0,
                sub.delivery_channel,
                sub.device_id,
                1 if sub.active else 0,
                sub.created_at,
            ),
        )
        conn.commit()
    return sub


def list_community_subscriptions(active_only: bool = True, db_path: Path | None = None) -> list[CommunitySubscriptionRecord]:
    with _connect(db_path) as conn:
        sql = "SELECT * FROM community_subscriptions WHERE active = 1 ORDER BY created_at DESC" if active_only else "SELECT * FROM community_subscriptions ORDER BY created_at DESC"
        rows = conn.execute(sql).fetchall()
        return [_row_to_sub(r) for r in rows]


def deactivate_community_subscription(sub_id: str, db_path: Path | None = None) -> bool:
    with _connect(db_path) as conn:
        cur = conn.execute("UPDATE community_subscriptions SET active = 0 WHERE subscription_id = ?", (sub_id,))
        conn.commit()
        return cur.rowcount > 0


def _row_to_comm(row: sqlite3.Row) -> CommunityAlertRecord:
    matched = [MatchedSubscriptionInfo(**m) for m in json.loads(row["matched_subscriptions_json"])]
    return CommunityAlertRecord(
        alert_id=row["alert_id"],
        incident_id=row["incident_id"],
        state=row["state"],
        severity=row["severity"],
        location_name=row["location_name"],
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        impact_radius_km=float(row["impact_radius_km"]),
        source=row["source"],
        simulation_mode=bool(row["simulation_mode"]),
        is_ml_prediction_only=bool(row["is_ml_prediction_only"]),
        public_broadcast_enabled=bool(row["public_broadcast_enabled"]),
        title_en=row["title_en"],
        title_ta=row["title_ta"],
        message_en=row["message_en"],
        message_ta=row["message_ta"],
        affected_settlements=json.loads(row["affected_settlements_json"]),
        matched_subscriptions=matched,
        matched_count=int(row["matched_count"]),
        proposed_by=row["proposed_by"],
        proposed_at=row["proposed_at"],
        approved_by=row["approved_by"],
        approved_role=row["approved_role"],
        approved_at=row["approved_at"],
        approval_note=row["approval_note"],
        delivery_status=row["delivery_status"],
        delivery_attempts=int(row["delivery_attempts"]),
        ws_delivered_count=int(row["ws_delivered_count"]),
        fcm_sent_count=int(row["fcm_sent_count"]),
        fcm_failed_count=int(row["fcm_failed_count"]),
        last_delivery_attempt_at=row["last_delivery_attempt_at"],
    )


def insert_community_alert(rec: CommunityAlertRecord, db_path: Path | None = None) -> CommunityAlertRecord:
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO community_alerts (
                alert_id, incident_id, state, severity, location_name, latitude, longitude,
                impact_radius_km, source, simulation_mode, is_ml_prediction_only,
                public_broadcast_enabled, title_en, title_ta, message_en, message_ta,
                affected_settlements_json, matched_subscriptions_json, matched_count,
                proposed_by, proposed_at, approved_by, approved_role, approved_at,
                approval_note, delivery_status, delivery_attempts, ws_delivered_count,
                fcm_sent_count, fcm_failed_count, last_delivery_attempt_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec.alert_id,
                rec.incident_id,
                rec.state,
                rec.severity,
                rec.location_name,
                rec.latitude,
                rec.longitude,
                rec.impact_radius_km,
                rec.source,
                1 if rec.simulation_mode else 0,
                1 if rec.is_ml_prediction_only else 0,
                1 if rec.public_broadcast_enabled else 0,
                rec.title_en,
                rec.title_ta,
                rec.message_en,
                rec.message_ta,
                json.dumps(rec.affected_settlements),
                json.dumps([m.model_dump() for m in rec.matched_subscriptions]),
                rec.matched_count,
                rec.proposed_by,
                rec.proposed_at,
                rec.approved_by,
                rec.approved_role,
                rec.approved_at,
                rec.approval_note,
                rec.delivery_status,
                rec.delivery_attempts,
                rec.ws_delivered_count,
                rec.fcm_sent_count,
                rec.fcm_failed_count,
                rec.last_delivery_attempt_at,
            ),
        )
        conn.commit()
    return rec


def get_community_alert(alert_id: str, db_path: Path | None = None) -> CommunityAlertRecord | None:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM community_alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_comm(row) if row is not None else None


def list_community_alerts(state: str | None = None, limit: int = 200, db_path: Path | None = None) -> list[CommunityAlertRecord]:
    with _connect(db_path) as conn:
        if state:
            rows = conn.execute(
                "SELECT * FROM community_alerts WHERE state = ? ORDER BY proposed_at DESC LIMIT ?",
                (state.upper(), max(1, min(int(limit), 500))),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM community_alerts ORDER BY proposed_at DESC LIMIT ?",
                (max(1, min(int(limit), 500)),),
            ).fetchall()
        return [_row_to_comm(r) for r in rows]


def update_community_alert_approval(
    alert_id: str,
    new_state: str,
    approver_id: str,
    approver_role: str,
    note: str,
    public_broadcast_enabled: bool,
    db_path: Path | None = None,
) -> CommunityAlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE community_alerts
            SET state = ?, approved_by = ?, approved_role = ?, approved_at = ?,
                approval_note = ?, public_broadcast_enabled = ?
            WHERE alert_id = ?
            """,
            (new_state, approver_id, approver_role, ts, note, 1 if public_broadcast_enabled else 0, alert_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM community_alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_comm(row) if row is not None else None


def update_community_delivery(
    alert_id: str,
    new_state: str,
    delivery_status: DeliveryStatus,
    ws_count: int = 0,
    fcm_sent: int = 0,
    fcm_failed: int = 0,
    db_path: Path | None = None,
) -> CommunityAlertRecord | None:
    ts = utc_now_iso()
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE community_alerts
            SET state = ?,
                delivery_status = ?,
                delivery_attempts = delivery_attempts + 1,
                ws_delivered_count = ws_delivered_count + ?,
                fcm_sent_count = fcm_sent_count + ?,
                fcm_failed_count = fcm_failed_count + ?,
                last_delivery_attempt_at = ?
            WHERE alert_id = ?
            """,
            (new_state, delivery_status, ws_count, fcm_sent, fcm_failed, ts, alert_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM community_alerts WHERE alert_id = ?", (alert_id,)).fetchone()
        return _row_to_comm(row) if row is not None else None


def list_pending_community_alerts(limit: int = 100, db_path: Path | None = None) -> list[CommunityAlertRecord]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM community_alerts
            WHERE state IN ('APPROVED', 'DISPATCHED')
              AND delivery_status IN ('PENDING', 'FAILED_RETRY_QUEUED')
              AND delivery_attempts < 10
            ORDER BY proposed_at ASC LIMIT ?
            """,
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [_row_to_comm(r) for r in rows]


# ---------------------------------------------------------------------------
# Devices, Delivery Records & Audit Logs
# ---------------------------------------------------------------------------

def upsert_device_token(
    device_id: str,
    fcm_token: str | None,
    platform: str,
    audience: str,
    role_or_locality: str,
    language_pref: str,
    consent_granted: bool,
    db_path: Path | None = None,
) -> DeviceRecord:
    ts = utc_now_iso()
    clean_tok = fcm_token.strip() if fcm_token and fcm_token.strip() else None
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO device_tokens (
                device_id, fcm_token, platform, audience, role_or_locality,
                language_pref, consent_granted, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                device_id.strip(),
                clean_tok,
                platform,
                audience.upper(),
                role_or_locality.strip(),
                language_pref,
                1 if consent_granted else 0,
                ts,
            ),
        )
        conn.commit()
    return DeviceRecord(
        device_id=device_id.strip(),
        token_masked=mask_token(clean_tok),
        has_fcm_token=bool(clean_tok),
        platform=platform,  # type: ignore[arg-type]
        audience=audience.upper(),  # type: ignore[arg-type]
        role_or_locality=role_or_locality.strip(),
        language_pref=language_pref,
        consent_granted=consent_granted,
        updated_at=ts,
    )


def list_devices(audience: str | None = None, db_path: Path | None = None) -> list[DeviceRecord]:
    with _connect(db_path) as conn:
        if audience:
            rows = conn.execute(
                "SELECT * FROM device_tokens WHERE audience = ? ORDER BY updated_at DESC",
                (audience.upper(),),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM device_tokens ORDER BY updated_at DESC").fetchall()
        return [
            DeviceRecord(
                device_id=r["device_id"],
                token_masked=mask_token(r["fcm_token"]),
                has_fcm_token=bool(r["fcm_token"]),
                platform=r["platform"],
                audience=r["audience"],
                role_or_locality=r["role_or_locality"],
                language_pref=r["language_pref"],
                consent_granted=bool(r["consent_granted"]),
                updated_at=r["updated_at"],
            )
            for r in rows
        ]


def get_raw_fcm_tokens_for_audience(
    audience: str,
    device_ids: set[str] | None = None,
    db_path: Path | None = None,
) -> list[dict[str, str]]:
    """Server-internal helper ONLY; never expose raw FCM tokens in API responses."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT device_id, fcm_token, language_pref, role_or_locality FROM device_tokens WHERE audience = ? AND fcm_token IS NOT NULL AND consent_granted = 1",
            (audience.upper(),),
        ).fetchall()
        out: list[dict[str, str]] = []
        for r in rows:
            if device_ids is not None and r["device_id"] not in device_ids:
                continue
            out.append(
                {
                    "device_id": str(r["device_id"]),
                    "fcm_token": str(r["fcm_token"]),
                    "language_pref": str(r["language_pref"]),
                    "role_or_locality": str(r["role_or_locality"]),
                }
            )
        return out


def record_delivery(
    alert_id: str,
    incident_id: str,
    channel_scope: str,
    transport: str,
    recipient_ref: str,
    status: str,
    attempt_count: int,
    error_detail: str | None = None,
    db_path: Path | None = None,
) -> DeliveryRecord:
    rec = DeliveryRecord(
        delivery_id=f"DLV-{uuid4().hex[:10].upper()}",
        alert_id=alert_id,
        incident_id=incident_id,
        channel_scope=channel_scope,  # type: ignore[arg-type]
        transport=transport,  # type: ignore[arg-type]
        recipient_ref=recipient_ref,
        status=status,  # type: ignore[arg-type]
        attempt_count=attempt_count,
        error_detail=error_detail,
        attempted_at=utc_now_iso(),
    )
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO delivery_records (
                delivery_id, alert_id, incident_id, channel_scope, transport,
                recipient_ref, status, attempt_count, error_detail, attempted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec.delivery_id,
                rec.alert_id,
                rec.incident_id,
                rec.channel_scope,
                rec.transport,
                rec.recipient_ref,
                rec.status,
                rec.attempt_count,
                rec.error_detail,
                rec.attempted_at,
            ),
        )
        conn.commit()
    return rec


def list_deliveries(alert_id: str | None = None, limit: int = 200, db_path: Path | None = None) -> list[DeliveryRecord]:
    with _connect(db_path) as conn:
        if alert_id:
            rows = conn.execute(
                "SELECT * FROM delivery_records WHERE alert_id = ? ORDER BY attempted_at DESC LIMIT ?",
                (alert_id, max(1, min(int(limit), 500))),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM delivery_records ORDER BY attempted_at DESC LIMIT ?",
                (max(1, min(int(limit), 500)),),
            ).fetchall()
        return [DeliveryRecord(**dict(r)) for r in rows]


def append_audit_log(actor: str, actor_role: str, action: str, target_id: str, detail: str, db_path: Path | None = None) -> AuditLogEntry:
    entry = AuditLogEntry(
        audit_id=f"AUD-{uuid4().hex[:10].upper()}",
        actor=actor,
        actor_role=actor_role,
        action=action,
        target_id=target_id,
        detail=detail,
        created_at=utc_now_iso(),
    )
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (audit_id, actor, actor_role, action, target_id, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (entry.audit_id, entry.actor, entry.actor_role, entry.action, entry.target_id, entry.detail, entry.created_at),
        )
        conn.commit()
    return entry


def list_audit_logs(limit: int = 200, db_path: Path | None = None) -> list[AuditLogEntry]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [AuditLogEntry(**dict(r)) for r in rows]


SNAPSHOT_TABLES = (
    "alerts",
    "incidents",
    "operations_alerts",
    "community_subscriptions",
    "community_alerts",
    "device_tokens",
    "delivery_records",
    "audit_logs",
)


def export_db_snapshot(db_path: Path | None = None) -> dict[str, Any]:
    """Export all tables as a portable JSON snapshot for ephemeral PaaS backup/restore."""
    init_db(db_path)
    tables: dict[str, list[dict[str, Any]]] = {}
    with _connect(db_path) as conn:
        for tbl in SNAPSHOT_TABLES:
            rows = conn.execute(f"SELECT * FROM {tbl}").fetchall()
            tables[tbl] = [dict(r) for r in rows]
    return {
        "exported_at": utc_now_iso(),
        "schema_version": 1,
        "db_path": str(db_path or get_db_path()),
        "counts": {k: len(v) for k, v in tables.items()},
        "tables": tables,
    }


def import_db_snapshot(snapshot: dict[str, Any], db_path: Path | None = None) -> dict[str, int]:
    """Idempotently restore records from export_db_snapshot() using INSERT OR IGNORE."""
    init_db(db_path)
    tables = snapshot.get("tables") or {}
    restored: dict[str, int] = {}
    with _connect(db_path) as conn:
        for tbl in SNAPSHOT_TABLES:
            rows = tables.get(tbl) or []
            if not rows:
                restored[tbl] = 0
                continue
            cols = list(rows[0].keys())
            placeholders = ", ".join("?" for _ in cols)
            col_sql = ", ".join(cols)
            inserted = 0
            for row in rows:
                cur = conn.execute(
                    f"INSERT OR IGNORE INTO {tbl} ({col_sql}) VALUES ({placeholders})",
                    [row.get(c) for c in cols],
                )
                inserted += int(cur.rowcount or 0)
            restored[tbl] = inserted
        conn.commit()
    return restored
