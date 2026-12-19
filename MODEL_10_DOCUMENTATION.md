# MODEL 10 — Communication Resilience & Alert Intelligence Documentation

**Backend:** `FIRELINE-ALERT/backend/app/{main.py, models.py, database.py, ws_manager.py}`  
**Android App:** `FIRELINE-ALERT/android-app/`  
**Test Suite:** `FIRELINE-ALERT/backend/tests/test_alert_backend.py`

---

## 1. Alert Architecture & Resilience Features
- **Unique Identifiers & Deduplication:** `alert_id` (`PRIMARY KEY`) + `incident_id` (`UNIQUE` in SQLite and Room), preventing duplicate delivery or duplicate Android notifications.
- **Simulation Labelling:** `simulation_mode = true` automatically ensures `[DEMO / SIMULATION]` visibility on alert messages.
- **Persistent Store-and-Forward Queue (`delivery_status`):**
  - `PENDING`: Stored in SQLite when no WebSocket client is currently connected.
  - `FAILED_RETRY_QUEUED`: Updated by `POST /api/alerts/queue/retry` (`delivery_attempts < 10`) when clients remain offline.
  - `DELIVERED`: Marked once broadcast to `>= 1` connected WebSocket client or replayed (`type: "QUEUED_ALERT"`) upon reconnection to `WS /ws/alerts`.
- **Acknowledgement Tracking:** `POST /api/alerts/{alert_id}/acknowledge` sets `status = 'ACKNOWLEDGED'`, records `acknowledged_at`, and broadcasts `ALERT_UPDATED`.
- **Security (`verify_api_key`):** Setting `FIRELINE_ALERT_API_KEY` enforces constant-time `X-API-Key` validation (`401 Unauthorized` on invalid/missing key) for non-demo deployments.

---

## 2. Communication & Offline Scope
- **Local Wi-Fi Demonstration:** Works without internet access over local LAN/Wi-Fi (`ws://<HOST_IP>:8010/ws/alerts` + Android `AlertForegroundService` + Room offline alert history).
- **Internet-Dependent Option:** FCM (Firebase Cloud Messaging) is not required for local Wi-Fi operation and remains an optional internet-dependent extension. Remote delivery is never claimed when all communication infrastructure is unavailable.

---

## 3. Verification Results
- `python -m pytest FIRELINE-ALERT/backend/tests/test_alert_backend.py -v`: **PASS** (`2 passed in 3.68s`) — verified duplicate suppression, disconnected-phone `PENDING` queueing, backend restart persistence, store-and-forward replay on WS reconnect, live WS delivery, acknowledgement timestamps, and `X-API-Key` authentication.
- **Android Device / Notification Permission Denial (`NOT TESTED` on host):** Android Studio / SDK / emulator are not installed on this workstation; Kotlin/Compose permission handling (`POST_NOTIFICATIONS` + `NotificationHelper.hasNotificationPermission()`) is implemented in `FIRELINE-ALERT/android-app/`.
