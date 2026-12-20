# FIRELINE AI — Deployment Test Report (`DEPLOYMENT_TEST_REPORT.md`)

**Test Date:** 2026-12-20  
**Environment Tested:** Local production ASGI servers (`http://127.0.0.1:8005` & `http://127.0.0.1:8010`) serving built `frontend/dist/`. *(Remote cloud Vercel/Render deployment has not been published yet pending approval.)*

## 1. Build & Automated Unit/Integration Suites
- **Frontend Production Build (`npm run build` / `tsc -b && vite build`):** Exited `0` in `19.82s` (`dist/` = `6.10 MB`).
- **Backend, Alert, CDSE & Persistence Suite (`pytest`):** **13 passed, 1 warning in 12.67s**:
  - `FIRELINE-ALERT/backend/tests/test_alert_backend.py`
  - `FIRELINE-ALERT/backend/tests/test_dual_notifications.py`
  - `backend/tests/test_phase5_intelligence.py`
  - `backend/tests/test_dual_alert_integration.py`
  - `backend/tests/test_sentinel2_sync.py`
  - `backend/tests/test_deployment_readiness.py` (CORS parsing, CDSE token caching reuse, SQLite backup export/restore).

## 2. Live Browser & Service Restart Persistence Verification
- **Browser (`http://127.0.0.1:8005/` at `1440×900`):**
  - `Overview`: `200 OK`, **0 console errors**, **0 page errors**, **0 HTTP 4xx/5xx errors**.
  - `Incidents → System A · Operations Alerts`: Confirmed **FIRELINE ALERT · Mobile Preview** renders `UI Mode: Virtual Preview` separately from `Physical Devices: WS:1 · FCM:0`, and `Acknowledge Operations Alert` updated `OPS-F1AE32738F` to `ACKNOWLEDGED` (`200 OK`).
  - `Data & Docs`: Confirmed `Copernicus Data Space (Sentinel-2 NDMI)` shows `Actual Source Data (Sentinel-2 L2A)`, `Cached (NDVI 0.74, NDMI 0.198)`, and `Sync Sentinel-2 (CDSE)`.
- **Service Restart Persistence:** Verified alert `OPS-6253D27044` (`ACKNOWLEDGED`) remained intact in SQLite after killing and restarting the `8010` `FIRELINE-ALERT` daemon.
