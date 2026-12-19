# FIRELINE AI — Consolidated Test Results

**Test Date:** 2026-12-19

| Suite / Check | Result | Scope & Evidence |
|---|---|---|
| **Pytest Suite (Models 01–12, Phase 5, FIRELINE ALERT)** | **PASS (24/24 in 14.17s)** | Run after final code edits (`test_phase5_intelligence.py`, `test_model_01`..`12`, `test_alert_backend.py`). |
| **Unknown `/api/*` 404 Check** | **PASS** | `GET /api/nonexistent_route` returned HTTP `404` after fix. |
| **Stage 1, Stage 3 & Twin Legacy Suites** | **PASS** | `test_stage1_env_grid.py`, `test_stage3_predictive.py`, `test_twin.py` all passed. |
| **Step 7, 8 & 9 Integration/QA/Acceptance** | **PASS** | Step 7 (`13/13`), Step 8 (`6/6`), Step 9 (`15/15`). |
| **Physics Realism Validation (`validate_fire_physics.py`)** | **PASS (Gates A–F)** | Gates A–D, F `PASS`; Gate E `PASS_WITH_CA_CEILING_NOTED` (`10.0 m/min` CA ceiling). |
| **Frontend Production Build (`tsc -b && vite build`)** | **PASS** | Clean build in `26.10s` after responsive & a11y fixes. |
| **Frontend Security Audit (`npm audit --omit=dev`)** | **PASS (0 vulns)** | `0` vulnerabilities across `69` prod packages. |
| **Live Browser QA (`http://127.0.0.1:8005/`)** | **PASS (with 1 open P2)** | All 6 tabs, Simulation controls, Compare, Analytics, and 44 HTTP `200` requests verified; 1 open P2 (`Select Simulation Area` click). |
| **Android APK Build & Device Run (`FIRELINE-ALERT`)** | **BLOCKED / NOT TESTED** | Android SDK (`ANDROID_HOME`) and emulator not installed on host. |
