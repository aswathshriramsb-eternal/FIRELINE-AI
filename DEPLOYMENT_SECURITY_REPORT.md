# FIRELINE AI — Deployment Security Report (`DEPLOYMENT_SECURITY_REPORT.md`)

## 1. Secret Management & Git Hygiene
- Verified `.gitignore` excludes `.env`, `.env.*` (except `!.env.example`), `*.db`, `*.sqlite*`, `*service-account*.json`, `*firebase-adminsdk*.json`, and `google-services.json`.
- Fixed accidental paste of CDSE OAuth values in `.env.example` prior to Git push (`405f8c9`); verified zero secret keys exist in any Git object (`Select-String` scan across tracked + untracked files).
- **Frontend Isolation:** [frontend/.env.example](file:///d:/OneDrive/Documents/fireline/frontend/.env.example) exposes **only** `VITE_API_BASE_URL` and `VITE_ALERT_WS_URL`. All API keys (`NASA_FIRMS_MAP_KEY`, `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`, `FIREBASE_SERVICE_ACCOUNT_JSON`) remain strictly server-side, and error responses automatically redact client secrets (`_redact`).

## 2. CORS, Proxy Headers & Authentication
- Both FastAPI apps parse `CORS_ORIGINS` (`*` default for offline/local LAN demos; restrict to exact `https://<vercel-app>.vercel.app` origin in staging/production).
- Docker and Render startup commands enable `--proxy-headers --forwarded-allow-ips='*'` so reverse-proxied TLS terminates cleanly (`https://` / `wss://`).
- Operational tokens (`FIRELINE_ALERT_API_KEY`, `FIRELINE_OPERATIONS_TOKEN`, `FIRELINE_APPROVER_TOKEN`, `FIRELINE_DEVICE_REG_TOKEN`) guard write/admin routes (`POST /api/incidents`, `POST /api/operations/alerts`, `POST /api/community/alerts/*/approve`, `GET /api/admin/backup`, `POST /api/admin/restore`) via constant-time `hmac.compare_digest`.

## 3. Public Warning & Simulation Safety Controls
- `FIRELINE_PUBLIC_WARNING_AUTHORISED` defaults to `false`; predicted ML outputs (`is_ml_prediction_only=true`) can never automatically trigger public warnings.
- Every simulation incident and dual alert carries `simulation_mode=true` and `[DEMO / SIMULATION]` labelling across backend records, web preview, and Android payloads.
