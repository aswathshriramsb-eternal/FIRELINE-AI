# FIRELINE AI — Deployment Architecture (`DEPLOYMENT_ARCHITECTURE.md`)

## 1. Split Production Topology

```
+-------------------------------------------------------------------+
|  Browser / Judge Client                                           |
|  Vercel Hobby SPA (https://<app>.vercel.app)                      |
|  - Vite React 19 + Three.js 3D Twin + Plotly Analytics            |
|  - Public VITE_API_BASE_URL -> Backend HTTPS origin               |
|  - Live Virtual Phone Preview (distinct from physical devices)    |
+--------------------------+-----------------------+----------------+
                           | HTTPS REST            | WSS /ws/community
                           v                       v
+----------------------------------+    +---------------------------+
|  Main Simulation & AI Backend    |    |  FIRELINE ALERT Hub       |
|  (Render / Docker · Port 8005)   |--->|  (Render / Docker · 8010) |
|  - FastAPI + 64x64 Engine        |    |  - System A Operations WS |
|  - Models 01–09, 11, 12          |    |  - System B Community WS  |
|  - Copernicus DEM + WorldCover   |    |  - Human Auth Gate        |
|  - Server-only CDSE & FIRMS sync |    |  - FCM HTTP v1 (optional) |
+----------------------------------+    +-------------+-------------+
                                                      |
                   +----------------------------------+-------------------+
                   | WSS / HTTPS REST & FCM Push                          | Persistent SQLite /
                   v                                                      v Neon PostgreSQL
+----------------------------------+    +-----------------------------------------+
|  FIRELINE ALERT Android App      |    |  Storage & Backup                       |
|  (Kotlin / Compose APK)          |    |  - Local Docker Volume /data (WAL DB)   |
|  - Room Offline Cache            |    |  - Or Neon Free PostgreSQL (1 GB)       |
|  - WS Foreground + FCM Push      |    |  - Snapshot /api/admin/backup & restore |
+----------------------------------+    +-----------------------------------------+
```

## 2. Offline / Ephemeral Resilience Boundary
- **Core Simulation & Terrain:** Fully self-contained inside the backend image (`data/processed/nilgiris/grid.npz`, `Copernicus DEM GLO-30`, `ESA WorldCover 2021`, cached `Open-Meteo` & `sentinel2_bands.npz`).
- **External API Loss:** If Copernicus CDSE, NASA FIRMS, or Open-Meteo are offline or throttled during judging, cached rasters and transparent VPD/heuristic fallbacks continue operating without blocking simulation steps.
