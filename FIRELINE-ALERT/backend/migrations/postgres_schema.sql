-- FIRELINE ALERT Dual Notification PostgreSQL Schema (Neon / Supabase compatible)
-- Mirrors SQLite tables in FIRELINE-ALERT/backend/app/database.py

CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    simulation_mode INTEGER NOT NULL,
    severity TEXT NOT NULL,
    location_name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    affected_zone TEXT NOT NULL,
    message TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    status TEXT NOT NULL,
    delivery_status TEXT NOT NULL DEFAULT 'PENDING',
    delivery_attempts INTEGER NOT NULL DEFAULT 0,
    last_delivery_attempt_at TEXT,
    acknowledged_at TEXT
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    source TEXT NOT NULL,
    simulation_mode INTEGER NOT NULL,
    is_verified_observation INTEGER NOT NULL,
    is_ml_prediction_only INTEGER NOT NULL,
    severity TEXT NOT NULL,
    location_name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    impact_radius_km DOUBLE PRECISION NOT NULL,
    impact_bbox_json TEXT,
    affected_zone TEXT NOT NULL,
    affected_settlements_json TEXT NOT NULL,
    summary TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS operations_alerts (
    alert_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    location_name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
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
);

CREATE TABLE IF NOT EXISTS community_subscriptions (
    subscription_id TEXT PRIMARY KEY,
    subscriber_label TEXT NOT NULL,
    locality_name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    radius_km DOUBLE PRECISION NOT NULL,
    language_pref TEXT NOT NULL,
    location_consent_granted INTEGER NOT NULL,
    delivery_channel TEXT NOT NULL,
    device_id TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS community_alerts (
    alert_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    state TEXT NOT NULL,
    severity TEXT NOT NULL,
    location_name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    impact_radius_km DOUBLE PRECISION NOT NULL,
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
);

CREATE TABLE IF NOT EXISTS device_tokens (
    device_id TEXT PRIMARY KEY,
    fcm_token TEXT,
    platform TEXT NOT NULL,
    audience TEXT NOT NULL,
    role_or_locality TEXT NOT NULL,
    language_pref TEXT NOT NULL,
    consent_granted INTEGER NOT NULL,
    updated_at TEXT NOT NULL
);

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
);

CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id TEXT PRIMARY KEY,
    actor TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    action TEXT NOT NULL,
    target_id TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_detected_at ON alerts(detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_ops_ts ON operations_alerts(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_comm_state ON community_alerts(state);
CREATE INDEX IF NOT EXISTS idx_delivery_alert ON delivery_records(alert_id);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_logs(created_at DESC);
