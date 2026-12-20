# FIRELINE AI — End-to-End Flow Test Report (`END_TO_END_TEST_REPORT.md`)

| Workflow Step | Test Executed | Observed Result |
|---|---|---|
| **1. Production Frontend Serve** | `GET http://127.0.0.1:8005/` & Chromium `1440×900` | **PASS** — SPA loaded, 0 console/page/4xx-5xx errors |
| **2. Simulation Progression** | `POST /api/step` (`steps=1`) | **PASS** — `step=1`, `51.7 ms` |
| **3. Satellite Sync (CDSE + FIRMS)** | Live OAuth2 token exchange + TIFF parse + NASA CSV sync | **PASS** — `ndvi=0.74, ndmi=0.198, token_cached=True`; FIRMS `count=0` |
| **4. Live WS Operations Alert Flow** | Connected `ws://127.0.0.1:8010/ws/operations`, triggered `POST /api/notifications/dispatch-simulation` | **PASS** — Received `OPS-A9A4DC035D` live over WebSocket |
| **5. Alert Acknowledgement** | `POST /api/alert-hub/api/alerts/OPS-A9A4DC035D/acknowledge` & browser click on `OPS-F1AE32738F` | **PASS** — Both returned `status=ACKNOWLEDGED` |
| **6. Virtual vs Physical Separation** | Inspected `FIRELINE ALERT · Mobile Preview` card | **PASS** — Distinct `UI Mode: Virtual Preview` and `Physical Devices: WS:1 · FCM:0` |
| **7. Restart Persistence** | Terminated `8010`, restarted daemon, queried `/api/operations/alerts` | **PASS** — `OPS-6253D27044` preserved with `status=ACKNOWLEDGED` |
| **8. Not Tested on This Host** | Remote Vercel/Render HTTPS deploy, Docker build, physical Android APK + FCM push | **PENDING** — No Docker/Android SDK/Firebase credentials or cloud approval yet |
