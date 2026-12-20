# FIRELINE AI — Deployment Environment Variables Matrix (`DEPLOYMENT_ENVIRONMENT_VARIABLES.md`)

Reference templates:
- Local: [.env.example](file:///d:/OneDrive/Documents/fireline/.env.example) & [frontend/.env.example](file:///d:/OneDrive/Documents/fireline/frontend/.env.example)
- Staging: [.env.staging.example](file:///d:/OneDrive/Documents/fireline/.env.staging.example)
- Production: [.env.production.example](file:///d:/OneDrive/Documents/fireline/.env.production.example)

| Variable | Service | Sensitivity | Local Default | Production Example |
|---|---|---|---|---|
| `VITE_API_BASE_URL` | Vercel Frontend | Public (bundled) | `""` (empty) | `https://fireline-ai-backend.onrender.com` |
| `VITE_ALERT_WS_URL` | Vercel Frontend | Public (optional) | `""` | `wss://fireline-alert-hub.onrender.com/ws/community` |
| `CORS_ORIGINS` | Backends (8005 & 8010) | Config | `*` | `https://fireline-ai.vercel.app` |
| `NASA_FIRMS_MAP_KEY` | Main Backend (8005) | **Secret** | `.env` | Server env secret |
| `CDSE_CLIENT_ID` | Main Backend (8005) | **Secret** | `.env` | Server env secret |
| `CDSE_CLIENT_SECRET` | Main Backend (8005) | **Secret** | `.env` | Server env secret |
| `CDSE_TOKEN_URL` | Main Backend (8005) | Config | CDSE OIDC URL | CDSE OIDC URL |
| `CDSE_PROCESS_URL` | Main Backend (8005) | Config | CDSE Process URL | CDSE Process URL |
| `FIRELINE_ALERT_URL` | Main Backend (8005) | Config | `http://127.0.0.1:8010` | `https://fireline-alert-hub.onrender.com` |
| `FIRELINE_ALERT_PUBLIC_URL` | Main Backend (8005) | Public URL | `http://127.0.0.1:8010` | `https://fireline-alert-hub.onrender.com` |
| `FIRELINE_ALERT_DB` | Alert Hub (8010) | Config | local `.db` | `/data/fireline_alerts.db` (persistent volume) |
| `FIRELINE_ALERT_API_KEY` | Both Backends | **Secret** | `""` (demo) | Strong random token |
| `FIRELINE_OPERATIONS_TOKEN` | Both Backends | **Secret** | `""` (demo) | Strong random token |
| `FIRELINE_APPROVER_TOKEN` | Alert Hub (8010) | **Secret** | `""` (demo) | Strong random token |
| `FIRELINE_DEVICE_REG_TOKEN` | Alert Hub (8010) | **Secret** | `""` (demo) | Strong random token |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Alert Hub (8010) | **Secret** | `""` | JSON path or inline service-account JSON |
| `FIRELINE_PUBLIC_WARNING_AUTHORISED` | Alert Hub (8010) | Safety Lock | `false` | `false` (unless legally authorised) |
| `FIRELINE_PUBLIC_AUTHORITY_TOKEN` | Alert Hub (8010) | **Secret** | `""` | Empty unless authorised |
