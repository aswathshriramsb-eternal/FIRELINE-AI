# FIRELINE AI — Security Audit

**Audit Date:** 2026-12-19  
**Scope:** Main FIRELINE AI platform (`backend/`, `frontend/`) and standalone `FIRELINE-ALERT/`.

## 1. Secrets & Credentials
- **Source Code Scan:** Zero hardcoded API keys, tokens, or passwords found in any `.py`, `.ts`, `.tsx`, or `.html` file.
- **Environment Variables:** Only `SEEDS`, `FIRELINE_ALERT_DB`, `FIRELINE_ALERT_URL`, `NASA_FIRMS_MAP_KEY`, and optional `FIRELINE_ALERT_API_KEY` (validated via `hmac.compare_digest`).

## 2. Dependency Vulnerabilities
- **Frontend (`npm audit --omit=dev --json`):** `0` vulnerabilities (`0` critical, `0` high, `0` moderate, `0` low) across `69` production dependencies.

## 3. Input Validation, SQL, XSS & CORS
- **Input Validation:** FastAPI Pydantic models validate coordinates (`latitude` `[-90, 90]`, `longitude` `[-180, 180]`), grid indices (`0..63`), and non-empty strings (`422` on invalid input).
- **SQL Injection:** `FIRELINE-ALERT` uses parameterised `sqlite3` `?` placeholders exclusively (`database.py`).
- **XSS:** React JSX escapes all rendered strings by default; no `dangerouslySetInnerHTML` usage in `frontend/src/`.
- **SPA / API 404 Handling (Fixed):** Unknown `/api/*` paths now return HTTP `404` instead of falling through to `index.html`.
- **CORS (`allow_origins=["*"]`):** Configured in both `backend/api/main.py` and `FIRELINE-ALERT/backend/app/main.py`. Acceptable for local offline/LAN hackathon demonstrations, **must be restricted to explicit origin allowlists** before public deployment.
