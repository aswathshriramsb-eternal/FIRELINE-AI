# FIRELINE AI — API Test Report

## 1. Automated Backend Test Suites
Command: `python -m pytest backend/tests FIRELINE-ALERT/backend/tests -q`  
Result: **24 passed, 1 warning in 11.92s**
- `backend/tests` (22 tests): **PASS**
- `FIRELINE-ALERT/backend/tests` (2 tests: `test_duplicate_offline_queue_restart_and_ack`, `test_api_key_auth_when_configured`): **PASS**

## 2. Live Browser API Verification (`http://127.0.0.1:8005/`)
- **37 tracked network/API requests** across all 8 views: **0 failed requests** (all HTTP 200).
- Verified live calls include `/api/state?include_static=true`, `/api/step`, `/api/predict?horizon=12&rollouts=6`, `/api/predict/evaluate?scenario_id=nominal`, `/api/models/08/incidents`, `/api/health`, `/api/models/{num}/evaluation` (`11 / 11`), and `/api/district/overview`.
- **Classification:** **PASS**.
