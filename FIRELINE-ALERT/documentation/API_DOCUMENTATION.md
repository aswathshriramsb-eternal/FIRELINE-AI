# FIRELINE ALERT — Backend API Documentation

Base URL (local): `http://<HOST_IP>:8010`  
WebSocket URL: `ws://<HOST_IP>:8010/ws/alerts`

---

## 1. Endpoints

### `GET /health`
Returns service health and active WebSocket client count.

### `POST /api/alerts`
Validates, persists (SQLite), deduplicates by `incident_id` / `alert_id`, and broadcasts new alerts over `WS /ws/alerts`.

**Request JSON:**
```json
{
  "incident_id": "INC-NILGIRI-2026-001",
  "source": "FIRELINE_AI_SIM",
  "simulation_mode": true,
  "severity": "CRITICAL",
  "location_name": "Doddabetta Ridge",
  "latitude": 11.4009,
  "longitude": 76.7359,
  "affected_zone": "Ooty–Coonoor Sector A-12",
  "message": "Simulated wildfire spread approaching road corridor.",
  "status": "ACTIVE"
}
```

- **New alert:** HTTP `201`, `{"status": "created", "duplicate": false, "alert": {...}}`
- **Duplicate `incident_id`:** HTTP `201`, `{"status": "duplicate_ignored", "duplicate": true, "alert": {...}}` (no duplicate WebSocket broadcast).

### `GET /api/alerts`
Query parameters: `severity` (`LOW|MODERATE|HIGH|CRITICAL`), `status` (`ACTIVE|ACKNOWLEDGED|RESOLVED`), `since` (ISO-8601 timestamp), `limit` (`1..1000`).

### `GET /api/alerts/{alert_id}`
Returns a single alert or `404`.

### `POST /api/alerts/{alert_id}/acknowledge`
Marks an alert as `ACKNOWLEDGED` in SQLite and broadcasts `{"type": "ALERT_UPDATED", "alert": {...}}`.

### `POST /api/demo/trigger-alert`
Triggers a `[DEMO SIMULATION]` alert with configurable `location_name`, `severity`, `latitude`, `longitude`, `affected_zone`, and `message`.

### `WS /ws/alerts?since=<iso_timestamp>`
- On connect with `since`, immediately replays missed alerts (`type: "MISSED_ALERT"`).
- Broadcasts live events (`type: "NEW_ALERT"`, `type: "ALERT_UPDATED"`).
- Supports `"ping"` text frames returning `{"type": "PONG", "timestamp": "..."}`.
