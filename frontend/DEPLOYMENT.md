# FIRELINE AI — Frontend Deployment Guide (Vercel Hobby)

## 1. Platform & Terms Summary
- **Recommended Tier:** Vercel Hobby (`$0/month`, strictly **non-commercial** personal/hackathon/educational projects).
- **Verified Limits:** 100 GB/month Fast Data Transfer, 10 GB/month Fast Origin Transfer, 1,000,000 CDN requests/month, max 100 deployments/day. Overages pause the project until the next billing cycle rather than auto-billing.

## 2. Project Configuration in Vercel
- **Root Directory:** `frontend`
- **Framework Preset:** `Vite`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured via [vercel.json](file:///d:/OneDrive/Documents/fireline/frontend/vercel.json) so all deep routes rewrite cleanly to `/index.html`.

## 3. Environment Variables (Vercel Project Settings)
Set **public** build-time variables only (see [frontend/.env.example](file:///d:/OneDrive/Documents/fireline/frontend/.env.example)):
- `VITE_API_BASE_URL`: Public HTTPS URL of your deployed FastAPI simulation backend (e.g. `https://fireline-ai-backend.onrender.com`, no trailing slash).
- `VITE_ALERT_WS_URL` *(optional)*: Direct `wss://.../ws/community` endpoint if you want browser alerts connected directly to a separate Notification Hub URL instead of `public_hub_url` from `/api/notifications/status`.

> **Never** configure `NASA_FIRMS_MAP_KEY`, `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`, `FIREBASE_SERVICE_ACCOUNT_JSON`, or notification tokens in Vercel (`VITE_*` vars are embedded in client JS).

## 4. Verification Checklist After Deploy
1. Open the Vercel HTTPS URL and confirm `Overview` loads live state from `VITE_API_BASE_URL/api/state`.
2. Verify `CORS_ORIGINS` on the backend includes your exact `https://<your-project>.vercel.app` origin.
3. Confirm `DevTools → Network` shows `200 OK` on `/api/health`, `/api/predict`, and `wss://` upgrade on `/ws/community` when System B live WS is active.
