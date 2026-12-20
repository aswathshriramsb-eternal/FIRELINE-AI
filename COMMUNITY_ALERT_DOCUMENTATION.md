# SYSTEM B — PUBLIC COMMUNITY ALERT DOCUMENTATION

## Scope & Boundary Disclaimer

System B provides a **geographically targeted community warning demonstration** and a clean architectural boundary for future authorised public-warning integrations.

- **Not a Government Cell-Broadcast Service:** Ordinary FCM and WebSocket notifications are **not** telecom Cell Broadcast (CB / CAP) channels and do not claim statutory emergency authority.
- **Public Broadcast Gate:** `public_warning_broadcast_enabled` stays `False` unless both `FIRELINE_PUBLIC_WARNING_AUTHORISED=true` and `FIRELINE_PUBLIC_AUTHORITY_TOKEN` are configured on the server **and** the underlying incident is a verified non-simulation observation (`is_verified_observation=True`, `is_ml_prediction_only=False`).
- **Demo Labelling:** Every simulation or ML-derived community message carries `[DEMO / SIMULATION]` in English and `[மாதிரி / ஒத்திகை]` in Tamil.

## Lifecycle

1. **Subscription:** Residents/testers opt in via `POST /api/community/subscriptions` with explicit consent (`location_consent_granted=True`), selecting a real Nilgiris locality (`GET /api/community/localities`), radius (`0.1–25 km`), language (`en`, `ta`, or `both`), and channel (`FCM`, `WEBSOCKET`, or `BROWSER`).
2. **Proposal Creation:** `POST /api/community/proposals` queries `incidents`, runs `match_community_subscriptions()`, and creates a `PROPOSED` record containing matched recipients and intersection explanations. **Nothing is sent at proposal time.**
3. **Human Authorisation:** Only `INCIDENT_MANAGER` or `AUTHORISED_DUTY_OFFICER` can call `POST /api/community/alerts/{alert_id}/approve` or `/reject`.
4. **Targeted Dispatch:** On approval, dispatches ONLY to `WS /ws/community` (for opted-in browser/WS clients) and `COMMUNITY` FCM device tokens linked to matched subscriptions. Never leaks to unsubscribed devices or operations-only channels.
