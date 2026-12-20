# SYSTEM A — INTERNAL OPERATIONS ALERT DOCUMENTATION

## Purpose & Target Recipients

System A notifies internal wildfire response personnel whenever the FIRELINE simulation or detection pipeline creates an incident or high-priority forecast event. Target roles (`OperationsRole`) are:
- `CONTROL_ROOM_OPERATOR`
- `INCIDENT_MANAGER`
- `RESPONSE_TEAM`
- `DEMO_FIRE_UNIT`
- `AUTHORISED_DUTY_OFFICER`

## Required Payload & Bilingual Support

Every operations alert stored in `operations_alerts` includes:
- `alert_id`, `incident_id`, `channel="OPERATIONS"`, `event_type`
- `severity` (`LOW` | `MODERATE` | `HIGH` | `CRITICAL`)
- `timestamp`, `location_name`, `latitude`, `longitude`, `affected_zone`
- `source`, `simulation_mode` (`[DEMO / SIMULATION]` banner enforced when true)
- `title_en`, `title_ta`, `message_en`, `message_ta`

## Delivery Pipeline

1. **Duplicate Prevention:** `operations_alerts` enforces `UNIQUE(incident_id, event_type)`. Repeated submissions for the same incident and event type return `duplicate: true` without resending.
2. **Real-Time WebSocket:** Broadcasts immediately to `WS /ws/operations` and mirrors to legacy `WS /ws/alerts`.
3. **Android Push (FCM HTTP v1):** Sends to registered `OPERATIONS` device tokens using `fireline_ops_critical` or `fireline_ops_standard` Android channels when `FIREBASE_SERVICE_ACCOUNT_JSON` is configured.
4. **Delivery Tracking & Retry Queue:** Every attempt writes a `delivery_records` row (`SENT`, `QUEUED_RETRY`, `FAILED_PERMANENT`, or `NOT_CONFIGURED`). Pending/transiently failed operations alerts are replayed via `POST /api/retry/process` or upon `WS /ws/operations` reconnect.
5. **Acknowledgement:** `POST /api/alerts/{alert_id}/acknowledge` records `acknowledged_by`, `acknowledged_at`, broadcasts `OPS_ALERT_UPDATED`, and writes an `audit_logs` entry.
