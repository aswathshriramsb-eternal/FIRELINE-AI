# DUAL NOTIFICATION ARCHITECTURE — FIRELINE AI & FIRELINE ALERT

## Overview

FIRELINE AI implements **two independent emergency notification pipelines** sharing a common SQLite incident store (`incidents`) while keeping recipients, permissions, workflows, WebSocket channels, and push targeting completely isolated:

- **System A — Internal Operations Alerts** (`OPERATIONS` channel): Immediate operational notification to Control Room Operators, Incident Managers, Response Teams, and Demonstration Firefighting Units.
- **System B — Geographically Targeted Community Alerts** (`COMMUNITY` channel): Opt-in locality warnings matched against predicted impact perimeters, gated behind a mandatory human authorisation workflow (`PROPOSED` → `APPROVED`/`REJECTED` → `DISPATCHED`) and explicit `[DEMO / SIMULATION]` tagging.

```
+-------------------------------+       +------------------------------------------+
|  FIRELINE AI (Port 8005)      |       |  FIRELINE-ALERT Hub (Port 8010)          |
|  - 64x64 Simulation & Models  | HTTP  |  - Shared Incident DB (incidents)        |
|  - dual_alerts_bridge.py      | ----> |  - System A: OperationsNotificationSvc   |
|  - /api/alert-hub/* proxy     |       |  - System B: CommunityNotificationSvc    |
+-------------------------------+       +-------+--------------------------+-------+
                                                |                          |
                          SYSTEM A (Immediate)  |                          | SYSTEM B (Human-Approved Only)
                                                v                          v
                                  +-------------+-----------+  +-----------+------------------+
                                  | WS /ws/operations       |  | WS /ws/community             |
                                  | WS /ws/alerts (legacy)  |  | Browser Notification API     |
                                  | FCM (OPERATIONS tokens) |  | FCM (Matched COMMUNITY devs) |
                                  +-------------+-----------+  +-----------+------------------+
                                                |                          |
                                                +------------+-------------+
                                                             v
                                              +--------------+---------------+
                                              | FIRELINE ALERT Android App   |
                                              | - Room DB v2 (deduplicated)  |
                                              | - NotificationManager + FCM  |
                                              +------------------------------+
```

## Module Map

- **Main Simulation Bridge:** [backend/core/dual_alerts_bridge.py](file:///d:/OneDrive/Documents/fireline/backend/core/dual_alerts_bridge.py), [backend/api/main.py](file:///d:/OneDrive/Documents/fireline/backend/api/main.py)
- **Notification Hub Backend:** [FIRELINE-ALERT/backend/app/main.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/main.py), [services.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/services.py), [database.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/database.py), [models.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/models.py), [ws_manager.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/ws_manager.py), [geo_matching.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/geo_matching.py), [fcm_service.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/fcm_service.py), [security.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/security.py)
- **Command Console UI:** [frontend/src/components/DualNotificationConsole.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/DualNotificationConsole.tsx), [IncidentsView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/IncidentsView.tsx)
- **Android Companion:** [FIRELINE-ALERT/android-app](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/android-app)
