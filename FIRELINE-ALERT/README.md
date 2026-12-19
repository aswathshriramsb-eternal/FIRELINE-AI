# FIRELINE ALERT — Standalone Android Wildfire Early Warning Application

**FIRELINE ALERT** is an independent Android (Kotlin + Jetpack Compose + Material 3) mobile early-warning application and FastAPI + SQLite + WebSocket alert backend. It is a separate project from the **FIRELINE AI Wildfire Digital Twin** and receives wildfire alerts via a clean REST/WebSocket contract.

---

## Project Structure

```text
FIRELINE-ALERT/
├── android-app/              # Complete Android Studio project (Kotlin, Compose, M3, Room, OkHttp, Retrofit, osmdroid)
├── backend/                  # Standalone FastAPI + SQLite + WebSocket alert server
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── database.py
│   │   └── ws_manager.py
│   ├── tests/
│   │   └── test_alert_backend.py
│   └── requirements.txt
├── documentation/
│   ├── API_DOCUMENTATION.md
│   ├── INTEGRATION_GUIDE.md
│   ├── ANDROID_BUILD_AND_DEMO_GUIDE.md
│   └── TEST_REPORT.md
└── README.md
```

---

## Quick Start (Backend)

```powershell
cd FIRELINE-ALERT\backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8010
```

Verify health: `GET http://127.0.0.1:8010/health`

Run backend tests:
```powershell
python -m pytest FIRELINE-ALERT/backend/tests/test_alert_backend.py -v
```

---

## Key Capabilities

- **Real Android System Notifications:** Runtime `POST_NOTIFICATIONS` permission handling (Android 13+), priority channels (`fireline_critical_alerts`, `fireline_standard_alerts`), incident deep-linking on tap, and `incidentId`-keyed deduplication.
- **Local Wi-Fi Real-Time Delivery:** OkHttp WebSocket client with exponential backoff reconnection, `?since=` missed-alert catch-up, and an Android-compliant `AlertForegroundService` (`dataSync`) for reliable local-network demonstrations.
- **Offline Persistence:** Room database (`fireline_alert_room.db`) stores alert history, active incidents, and cached monitoring zones (`CachedMonitoringZones`) for offline viewing.
- **Demo Mode:** `POST /api/demo/trigger-alert` generates clearly labelled `[DEMO SIMULATION]` events and never sends real public emergency warnings.
