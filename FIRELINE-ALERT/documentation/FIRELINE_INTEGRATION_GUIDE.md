# FIRELINE AI <-> FIRELINE ALERT Integration Guide

This document describes the decoupled communication contract between the main **FIRELINE AI** wildfire digital twin platform and the standalone **FIRELINE ALERT** backend + Android application.

---

## 1. Architecture Overview

```text
FIRELINE AI Simulation / Alert Trigger
        │
        │  HTTP POST /api/alerts  (optional X-API-Key)
        ▼
FIRELINE ALERT Backend (FastAPI + SQLite, port 8010)
  ├── Persistent SQLite alert store & delivery queue
  ├── Duplicate prevention (alert_id / incident_id)
  └── WebSocket /ws/alerts  +  Retry / Reconnect catch-up
        │
        │  WS /ws/alerts  &  REST /api/alerts/*
        ▼
FIRELINE ALERT Android App (Kotlin + Compose + Room)
  ├── ForegroundService + OkHttp WebSocket client
  ├── Room offline alert cache
  └── Android NotificationManager (severity channels)
```

- **Decoupled by design**: FIRELINE ALERT runs as an independent service (`FIRELINE-ALERT/backend/`) and standalone Android APK (`FIRELINE-ALERT/android-app/`). FIRELINE AI continues to operate even if the alert backend or mobile devices are offline.

---

## 2. Starting the FIRELINE ALERT Backend

From `FIRELINE-ALERT/backend/`:

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8010
```

For non-demo deployments, set an API key environment variable before starting `uvicorn`:

```bash
export FIRELINE_ALERT_API_KEY="your-strong-secret-key"
```

When `FIRELINE_ALERT_API_KEY` is set, protected write endpoints (`POST /api/alerts`, `POST /api/alerts/queue/retry`, `POST /api/alerts/{alert_id}/acknowledge`) require the `X-API-Key` HTTP header.

---

## 3. Alert Ingestion Contract (`POST /api/alerts`)

FIRELINE AI (or an operator script) emits an alert to `http://<alert-backend-host>:8010/api/alerts`:

```json
{
  "incident_id": "INC-2026-0412",
  "source": "FIRELINE_AI_SIM",
  "simulation_mode": true,
  "severity": "CRITICAL",
  "location_name": "Coonoor Ridge Sector B",
  "latitude": 11.353,
  "longitude": 76.7959,
  "affected_zone": "Ooty-Coonoor Corridor (6.4 km Grid)",
  "message": "Simulated wildfire perimeter expansion detected near ridge vegetation.",
  "status": "ACTIVE"
}
```

### Field Notes
- `severity`: `"LOW" | "MODERATE" | "HIGH" | "CRITICAL"`
- `status`: `"ACTIVE" | "ACKNOWLEDGED" | "RESOLVED"`
- `simulation_mode`: Boolean flag. When `true`, the backend ensures `[DEMO / SIMULATION]` is prefixed in `message` if not already present.
- **Deduplication**: Duplicate `alert_id` or `incident_id` submissions return `"status": "duplicate_ignored"` and `"duplicate": true` without re-broadcasting.

---

## 4. Store-and-Forward & Acknowledgement Lifecycle

1. **Creation (`POST /api/alerts`)**:
   - Stored in SQLite with `delivery_status = "PENDING"`.
   - Immediately broadcast over `WS /ws/alerts` (`type: "NEW_ALERT"`).
   - If at least 1 WebSocket client receives it, `delivery_status` updates to `"DELIVERED"`.
2. **Offline / Disconnected Phone**:
   - Alerts remain in SQLite with `delivery_status = "PENDING"` (or `"FAILED_RETRY_QUEUED"` after a retry attempt with 0 clients).
   - Available via `GET /api/alerts/queue/pending` and re-dispatchable via `POST /api/alerts/queue/retry`.
3. **Reconnection Catch-Up (`WS /ws/alerts?since=<ISO-timestamp>`)**:
   - On WebSocket connect, pending queued alerts are flushed as `"QUEUED_ALERT"` and marked `"DELIVERED"`.
   - Any alerts newer than `since` are replayed as `"MISSED_ALERT"`.
4. **Acknowledgement (`POST /api/alerts/{alert_id}/acknowledge`)**:
   - Marks `status = "ACKNOWLEDGED"`, records `acknowledged_at`, and broadcasts `"ALERT_UPDATED"` to connected clients.

---

## 5. Health Check & Demo Trigger

- `GET /health`: Returns `status`, `service`, `ws_clients`, `pending_queue_count`, `auth_enabled`, and `timestamp`. Used by the Android app's **Test Connection** button.
- `POST /api/demo/trigger-alert`: Generates a `[DEMO / SIMULATION]` alert for local hackathon demonstrations.
