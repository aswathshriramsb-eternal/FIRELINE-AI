# ALERT AUTHORISATION WORKFLOW

## Why Human Authorisation Exists

Wildfire ML forecasts and cellular automata simulations carry spatial uncertainty. Automatically distributing an unverified prediction to residents can trigger panic or dangerous evacuation behavior. System B therefore enforces a strict state machine in [services.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/services.py) and [security.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/security.py):

```
[Shared Incident Created]
          |
          v
POST /api/community/proposals  ---> State: PROPOSED (0 messages dispatched)
          |
          +--> POST .../reject  ---> State: REJECTED (logged in audit_logs, never sent)
          |
          +--> POST .../approve ---> Requires INCIDENT_MANAGER or AUTHORISED_DUTY_OFFICER
                     |
                     +--> If real_public_broadcast_requested=True AND
                     |    (simulation_mode OR is_ml_prediction_only OR gate disabled)
                     |    --> HTTP 403 Forbidden
                     |
                     v
               State: APPROVED -> DISPATCHED (WS /ws/community + matched FCM devices)
```

## Recorded Audit Metadata

Every approval or rejection records:
- `approved_by` (operator/officer identifier)
- `approved_role` (`INCIDENT_MANAGER` or `AUTHORISED_DUTY_OFFICER`)
- `approved_at` (UTC ISO-8601 timestamp)
- `approval_note`
- `public_broadcast_enabled` (boolean)
- Immutable entry in SQLite `audit_logs` (`COMMUNITY_ALERT_APPROVED` / `COMMUNITY_ALERT_REJECTED`).
