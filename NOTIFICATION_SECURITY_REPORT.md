# NOTIFICATION SECURITY REPORT

## Controls Implemented & Verified

1. **Credential Hygiene (`fcm_service.py`, `security.py`):**
   - FCM service-account credentials (`FIREBASE_SERVICE_ACCOUNT_JSON` or `GOOGLE_APPLICATION_CREDENTIALS`) are read **only** on the Python server; never embedded in React/Vite frontend assets or committed to Git (`.env`, `.env.*`, `*.key`, `*.pem` are gitignored).
   - `GET /api/devices` masks every stored FCM token (`mask_token()`), never returning raw push tokens over HTTP.
2. **Endpoint Authentication & RBAC (`security.py`):**
   - Optional server-side tokens (`FIRELINE_OPERATIONS_TOKEN`, `FIRELINE_APPROVER_TOKEN`, `FIRELINE_DEVICE_REG_TOKEN`, `FIRELINE_ALERT_API_KEY`) validated via constant-time `hmac.compare_digest`.
   - Operational tokens alone (`X-Ops-Token`) cannot approve System B community warnings when `FIRELINE_APPROVER_TOKEN` is configured (`HTTP 401`).
   - Non-approver roles (`RESPONSE_TEAM`, `CONTROL_ROOM_OPERATOR`, `DEMO_FIRE_UNIT`) are rejected (`HTTP 403`) on `/api/community/alerts/{id}/approve` and `/reject`.
3. **Unverified ML & Public Warning Safety Gate:**
   - `real_public_broadcast_requested=True` is blocked (`HTTP 403`) whenever `simulation_mode=True`, `is_ml_prediction_only=True`, `is_verified_observation=False`, or server authority flags are absent.
4. **Input Validation & Location Privacy:**
   - Pydantic v2 validates coordinates (`lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`), bounded radii (`0.1–25 km`), non-blank strings, and enum roles/severities.
   - Community subscriptions require explicit `location_consent_granted=True` (`HTTP 400` otherwise) and store only opt-in locality/radius rather than continuous GPS telemetry.
5. **Audit Trail (`audit_logs` table):**
   - Logs incident creation, operations alert dispatch, acknowledgement actor/timestamp, device registration, community subscription, proposal creation, and community approval/rejection.
