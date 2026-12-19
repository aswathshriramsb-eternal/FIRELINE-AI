# FIRELINE AI -> FIRELINE ALERT Integration Guide

The integration contract is completely decoupled from the FIRELINE AI codebase. Any external simulation or monitoring process can publish alerts to `POST http://<ALERT_SERVER_IP>:8010/api/alerts` without hardcoding a laptop IP address (configure via environment variable, e.g. `FIRELINE_ALERT_URL`).

---

## Example Python Integration Snippet

```python
import os
import urllib.request
import json

ALERT_SERVER = os.environ.get("FIRELINE_ALERT_URL", "http://127.0.0.1:8010")

payload = {
    "incident_id": "FIRELINE-STEP-012-CELL-32-38",
    "source": "FIRELINE_AI_SIM",
    "simulation_mode": True,
    "severity": "HIGH",
    "location_name": "Coonoor Ridge (Cell 32, 38)",
    "latitude": 11.3820,
    "longitude": 76.7420,
    "affected_zone": "Ooty–Coonoor 6.4 km Grid",
    "message": "[SIMULATION] Active fire perimeter reached 42 ha; high spread risk.",
    "status": "ACTIVE",
}

req = urllib.request.Request(
    f"{ALERT_SERVER}/api/alerts",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=5) as resp:
    print(resp.read().decode("utf-8"))
```
