# FIRELINE AI — Security Audit Report

*(Canonical security audit; see also [SECURITY_AUDIT.md](file:///d:/OneDrive/Documents/fireline/SECURITY_AUDIT.md).)*

- **Secrets:** `0` committed secrets or hardcoded credentials.
- **Production Frontend Dependencies (`npm audit --omit=dev`):** `0` known vulnerabilities across `69` packages.
- **Database Safety (`FIRELINE-ALERT` SQLite):** Parameterised queries only; `UNIQUE(incident_id)` prevents replay/duplicate flooding.
- **Auth (`FIRELINE-ALERT`):** Optional `X-API-Key` (`hmac.compare_digest`) enforced when `FIRELINE_ALERT_API_KEY` is set (`401` tested).
- **Main Platform Auth:** Unauthenticated local command-centre API (`127.0.0.1:8005`); **do not expose directly to the public internet** without adding authentication and tightening `allow_origins=["*"]`.
