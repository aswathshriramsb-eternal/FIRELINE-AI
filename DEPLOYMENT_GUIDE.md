# FIRELINE AI — Step-by-Step Deployment Guide (`DEPLOYMENT_GUIDE.md`)

> **Important Approval Gate:** No remote cloud deployment, service creation, or public APK release has been executed automatically. Review and approve each target below before deploying.

---

## Option A — Self-Hosted Docker Compose (Recommended for Reliable SQLite Persistence & Zero Spin-Down)
Run both backends (with `frontend/dist` served single-origin on port `8005` and persistent Docker volume `alert_db_data:/data`):

```bash
cp .env.example .env
# Populate optional NASA_FIRMS_MAP_KEY, CDSE_CLIENT_ID, CDSE_CLIENT_SECRET in .env
cd frontend && npm run build && cd ..
docker compose up --build -d
```
- Web UI + Simulation API: `http://<host-or-tunnel>:8005/`
- Dual Alert Hub: `http://<host-or-tunnel>:8010/health`

---

## Option B — Split Cloud Deployment (Vercel Hobby + Render Free + Optional Neon Postgres)

### Step 1 · Deploy `fireline-alert-hub` (`8010`)
1. Import this GitHub repository into **Render** (Blueprint [render.yaml](file:///d:/OneDrive/Documents/fireline/render.yaml) or manual Python web service with `rootDir: FIRELINE-ALERT/backend`).
2. Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
3. Health Check: `/health`
4. Configure environment variables per [DEPLOYMENT_ENVIRONMENT_VARIABLES.md](file:///d:/OneDrive/Documents/fireline/DEPLOYMENT_ENVIRONMENT_VARIABLES.md).
5. *(Recommended if retaining history across Render restarts)* Provision a free **Neon PostgreSQL** database and load [postgres_schema.sql](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/migrations/postgres_schema.sql), or export snapshots via `GET /api/admin/backup` before redeploys.

### Step 2 · Deploy `fireline-ai-backend` (`8005`)
1. Create Render Python Web Service (`rootDir: .`, `pip install -r requirements.txt`).
2. Start Command: `uvicorn backend.api.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
3. Health Check: `/api/health`
4. Set `FIRELINE_ALERT_URL` and `FIRELINE_ALERT_PUBLIC_URL` to your `https://<fireline-alert-hub>` URL, plus server-only `NASA_FIRMS_MAP_KEY`, `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`.

### Step 3 · Deploy Frontend on **Vercel Hobby**
1. Import GitHub repo in Vercel with **Root Directory:** `frontend`, **Build Command:** `npm run build`, **Output Directory:** `dist`.
2. Set `VITE_API_BASE_URL=https://<fireline-ai-backend>` (no trailing slash).
3. Update `CORS_ORIGINS` on **both** Render services to your exact `https://<your-app>.vercel.app` URL and redeploy/refresh.

### Step 4 · Build & Configure Android App
Follow [ANDROID_DEPLOYMENT.md](file:///d:/OneDrive/Documents/fireline/ANDROID_DEPLOYMENT.md) and [APK_INSTALLATION_GUIDE.md](file:///d:/OneDrive/Documents/fireline/APK_INSTALLATION_GUIDE.md).
