# GEO-TARGETED SUBSCRIPTION DOCUMENTATION

## Real Nilgiris Geographical Data

`geo_matching.py` loads 298 real OpenStreetMap localities from `data/processed/nilgiris_district/district_overview.json` via `GET /api/community/localities` (e.g., `Udhagamandalam`, `Lovedale`, `Coonoor`, `Ketti Valley`, `Yellanalli`, `Pykara`, `Kotagiri`, `Mettupalayam`). No synthetic settlements are fabricated.

## Matching Algorithm (`match_community_subscriptions`)

For a shared `IncidentRecord` with centroid `(latitude, longitude)`, `impact_radius_km`, optional `impact_bbox` derived from active + forecasted 64×64 simulation fire cells, and traceable `affected_settlements`:

1. Computes great-circle Haversine distance `d_km` from the incident centroid to each active community subscription centroid.
2. Evaluates three transparent intersection rules:
   - **Radial overlap:** `d_km <= incident.impact_radius_km + subscription.radius_km`
   - **Bounding-box intersection:** Clamps subscription center to `impact_bbox` and checks `distance <= subscription.radius_km`
   - **Settlement match:** Exact case-insensitive match between `subscription.locality_name` and `incident.affected_settlements`
3. Produces a human-readable `reason` string stored on the proposal (`matched_subscriptions`), explaining *why* each area was included.

## Privacy & Separation Controls

- **No Continuous GPS Tracking:** Subscriptions store only the user's chosen named locality/point and radius at opt-in time.
- **Explicit Consent Required:** Subscriptions with `location_consent_granted=False` are rejected (`HTTP 400`).
- **Channel Isolation:** Community subscriptions are stored in `community_subscriptions` and never mixed with operational roles in `operations_alerts` or `device_tokens(audience='OPERATIONS')`.
