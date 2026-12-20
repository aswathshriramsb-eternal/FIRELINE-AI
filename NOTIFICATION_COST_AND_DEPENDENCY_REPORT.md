# NOTIFICATION COST AND DEPENDENCY REPORT

## Cost Classification (Strict Zero-Cost Policy)

| Component | Purpose | Cost / Quota Tier | Offline Support |
|---|---|---|---|
| **FastAPI + Uvicorn + SQLite** | Shared incident DB, dual APIs, WS channels, retry queue | Free & open source (MIT / BSD / Public Domain) | **Yes** (100% offline/LAN) |
| **WebSockets (`ws://...`)** | Real-time foreground/LAN push for Android & Web | Free & open source | **Yes** (local Wi-Fi / LAN) |
| **Browser `Notification` API** | Opt-in browser popup on `/ws/community` | Free (browser built-in) | **Yes** on localhost / LAN |
| **Firebase Cloud Messaging (FCM HTTP v1)** | Background/terminated Android push over internet | **Free Spark Plan** (no per-message fee; subject to Google Firebase project ToS & rate limits; requires user's own Firebase project + `google-services.json` + server service-account JSON) | **No** (requires internet & Google Play Services) |
| **Python `cryptography` + `httpx`** | Server-side OAuth2 RS256 JWT minting for FCM HTTP v1 | Free & open source (Apache-2.0 / BSD) | N/A |
| **OpenStreetMap Nilgiris Gazetteer (`district_overview.json`)** | Real settlement coordinates for geo-matching | Free (ODbL, cached locally) | **Yes** (cached locally) |
| **Paid SMS / Telecom Cell Broadcast** | **Not integrated** | N/A | N/A |

## Honest Network & Delivery Limitations

- **WebSocket** works offline over local Wi-Fi / LAN, **but** Android OS battery optimization (Doze mode) can suspend background WebSockets when the app is terminated.
- **FCM** solves terminated/background Android delivery **over the internet**, and requires the operator to supply their own free Firebase project credentials (`FIREBASE_SERVICE_ACCOUNT_JSON` on server + `google-services.json` in `FIRELINE-ALERT/android-app/app/`). Without those credentials, the server reports `FCM_NOT_CONFIGURED` and falls back to WebSocket + Room sync without fabricating push delivery.
- Neither ordinary FCM nor WebSockets constitute an official government telecom Cell Broadcast warning channel.
