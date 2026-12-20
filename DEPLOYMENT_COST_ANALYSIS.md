# FIRELINE AI — Free-Tier Cost & Hosting Verification (`DEPLOYMENT_COST_ANALYSIS.md`)

**Verification Date:** 2026-12-20 *(verified against current provider documentation; zero billing enabled)*

| Service | Tier | Cost | Verified Monthly Limits & Terms | Sleep / Persistence / Restrictions |
|---|---|---|---|---|
| **Vercel** | Hobby | **$0/mo** | `100 GB` Fast Data Transfer, `10 GB` Origin Transfer, `1M` CDN requests, `100` deploys/day; pauses on overage instead of charging | Strictly **non-commercial** (personal / hackathon / educational use only) |
| **Render** | Free Web Service | **$0/mo** | `512 MB` RAM, `< 1` vCPU (`~0.1 CPU`), `750` shared instance hours/month per workspace | **Spins down after 15 min idle** (`~60s` cold start); **ephemeral local disk** (lost on sleep/redeploy) |
| **Render** | Free PostgreSQL | **$0/mo** | `1 GB` storage, `100` connections, max 1 free DB/workspace | **Expires 30 days after creation** (not durable long-term) |
| **Neon** | Free PostgreSQL | **$0/mo** | `1 GB` storage/project, `100 CU-hrs/mo`, `5 GB` egress | Compute auto-suspends after `5 min` idle (`no` 30-day DB deletion expiry) |
| **Firebase** | Spark (FCM) | **$0/mo** | **Unlimited** FCM upstream & downstream messages; no credit card required | FCM is a permanently no-cost Firebase product |
| **ESA Copernicus CDSE** | Free Account | **$0/mo** | Free OAuth2 (`client_credentials`) access within CDSE processing unit quotas | Rate-limited (`HTTP 429` handled with backoff) |
| **NASA FIRMS** | Free `MAP_KEY` | **$0/mo** | Free CSV hotspot API (`1–10` day window) with transaction rate limits | Public hotspot detections only |
| **Open-Meteo** | Free Non-Commercial | **$0/mo** | Free hourly NWP & Air Quality (`no API key`) | Non-commercial use terms; local cache prevents outage failures |

### Key Cost-Risk Mitigations
1. **Render 750-Hour Workspace Cap:** Running **two** Render Free services continuously exceeds `750` workspace hours/month after ~15.6 days (`2 × 24 × 16 = 768 hrs`). Deploy during active hackathon evaluation OR host on two separate free workspaces / single self-hosted Docker Compose host.
2. **Database Ephemerality:** Do **not** rely on Render Free local disk for permanent incident history; use `/api/admin/backup` snapshots, Docker volumes, or Neon Free PostgreSQL.
3. **Zero Paid Subscriptions Activated:** No credit card, Blaze billing, Render Starter (`$7+/mo`), or Vercel Pro (`$20/mo`) is used.
