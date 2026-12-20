# NOTIFICATION TEST REPORT

## 1. Automated Backend & Integration Tests (`pytest`)

Command executed after final code edit:

```powershell
python -m pytest FIRELINE-ALERT/backend/tests/test_alert_backend.py FIRELINE-ALERT/backend/tests/test_dual_notifications.py backend/tests/test_phase5_intelligence.py backend/tests/test_dual_alert_integration.py -v
```

Result: **7 passed, 1 warning in 11.06s**

| Test Case | Scope Verified | Status |
|---|---|---|
| `test_duplicate_offline_queue_restart_and_ack` | Legacy offline queue, duplicate suppression, SQLite persistence across backend restart, WS replay (`QUEUED_ALERT`), live WS push, acknowledgement | **PASSED** |
| `test_api_key_auth_when_configured` | `FIRELINE_ALERT_API_KEY` enforcement (`401` missing/wrong key, `201` valid `X-API-Key`) | **PASSED** |
| `test_system_a_operations_isolation_dedup_retry_restart_and_ack` | System A incident + ops dispatch, `[DEMO / SIMULATION]` & Tamil banners, token masking, `/ws/operations` vs `/ws/community` isolation, duplicate `(incident_id, event_type)` suppression, mocked transient FCM failure -> retry queue recovery -> SQLite restart persistence -> acknowledgement -> audit log | **PASSED** |
| `test_system_b_community_geo_matching_authorisation_and_safety_gates` | Consent enforcement (`400` when `false`), Nilgiris geo-matching (`Lovedale` matched with distance & explanation; `Mettupalayam` excluded), ML-only proposal stays `PROPOSED` with `0` auto-sends, role block (`403` for `RESPONSE_TEAM`), public-broadcast block (`403`), authorised approval (`AUTHORISED_DUTY_OFFICER`) dispatching to `/ws/community` + matched community device token only, rejection flow (`REJECTED`) | **PASSED** |
| `test_role_token_security_controls` | Separate enforcement of `X-Device-Token`, `X-Ops-Token`, and `X-Approver-Token` (`401` when ops token tries to approve community warning) | **PASSED** |
| `test_phase5_intelligence_and_alert_emit` | Existing simulation intelligence endpoints & `/api/alert/emit` `[DEMO / SIMULATION]` payload compatibility | **PASSED** |
| `test_simulation_to_dual_notification_bridge` | End-to-end simulation step (`8005`) -> `/api/notifications/dispatch-simulation` -> shared incident (`8010`) + System A ops alert + unapproved System B `PROPOSED` alert | **PASSED** |

## 2. Frontend Build & Live Browser Verification

- **Production Bundle (`npm run build` in `frontend/`):** `tsc -b && vite build` exited `0` (`dist/assets/IncidentsView-C-KKKLMG.js 27.83 kB`).
- **Live Browser E2E Verification (`http://127.0.0.1:8005/`):**
  - Verified `Incidents` -> `System B · Community Geo-Alerts & Approval` (`8010 Connected`, `Public Broadcast Disabled (Demo Only)`, `WS /community Live`).
  - Subscribed `Ooty Demo Resident` (`Udhagamandalam`, `R=2.5 km`), emitted simulation incident `INC-SIM-S0-00846A`, verified `PROPOSED` alert `COM-E6EDE773B3` with matched subscriber explanation, approved as `duty-officer-nilgiris` (`AUTHORISED_DUTY_OFFICER`) -> `DISPATCHED`, acknowledged `OPS-C7F309D2C6` -> `ACKNOWLEDGED`, and verified Delivery Records + Audit Logs (`0` JS console errors).
  - Note: After the live browser QA identified a brief skeleton flicker while refreshing cards on Acknowledge, `DualNotificationConsole.tsx` was updated to keep existing cards visible during background refresh and `frontend` was rebuilt and re-verified with `pytest`.

## 3. Scope Not Executed on This Host (Honest Gaps)

- **Android Gradle Build & Device/Emulator Execution:** Android SDK (`ANDROID_HOME`) and `adb`/Gradle wrapper are not installed on this Windows host, so `FIRELINE-ALERT/android-app` Kotlin compilation, Room v2 runtime migration, `POST_NOTIFICATIONS` UI flow, and physical device `NotificationManager` rendering were verified by source inspection rather than APK execution.
- **Live Google FCM Delivery:** No `FIREBASE_SERVICE_ACCOUNT_JSON` or `google-services.json` is configured (zero-credential policy); server FCM HTTP v1 dispatch was tested via mocked `fcm_client.send_to_token` in `test_dual_notifications.py`.
