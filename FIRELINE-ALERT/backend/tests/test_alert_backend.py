"""Automated Model 10 resilience, store-and-forward, restart, auth & WS tests for FIRELINE ALERT."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def _client(tmp_db: Path, api_key: str = "") -> TestClient:
    os.environ["FIRELINE_ALERT_DB"] = str(tmp_db)
    if api_key:
        os.environ["FIRELINE_ALERT_API_KEY"] = api_key
    else:
        os.environ.pop("FIRELINE_ALERT_API_KEY", None)
    from app.main import app  # noqa: WPS433

    return TestClient(app)


def test_duplicate_offline_queue_restart_and_ack(tmp_path: Path) -> None:
    db = tmp_path / "resilience_alerts.db"
    # Phase 1: Phone disconnected -> alert queued as PENDING; duplicate ignored
    with _client(db) as c1:
        h = c1.get("/health").json()
        assert h["status"] == "ok" and h["auth_enabled"] is False

        payload = {
            "incident_id": "INC-MODEL10-001",
            "source": "FIRELINE_AI_SIM",
            "simulation_mode": True,
            "severity": "CRITICAL",
            "location_name": "Doddabetta Ridge",
            "latitude": 11.4009,
            "longitude": 76.7359,
            "affected_zone": "Sector A-12",
            "message": "Crown fire spread detected.",
        }
        r1 = c1.post("/api/alerts", json=payload)
        assert r1.status_code == 201
        d1 = r1.json()
        assert d1["duplicate"] is False
        assert d1["alert"]["delivery_status"] == "PENDING"
        assert "[DEMO / SIMULATION]" in d1["alert"]["message"]
        alert_id = d1["alert"]["alert_id"]

        # Duplicate alert prevented
        r2 = c1.post("/api/alerts", json=payload)
        assert r2.json()["duplicate"] is True

        # Retry while still disconnected -> FAILED_RETRY_QUEUED
        ret = c1.post("/api/alerts/queue/retry").json()
        assert ret["checked"] == 1 and ret["requeued"] == 1

    # Phase 2: Simulate backend restart (new TestClient pointing to same SQLite DB)
    with _client(db) as c2:
        pending = c2.get("/api/alerts/queue/pending").json()
        assert len(pending) == 1
        assert pending[0]["alert_id"] == alert_id
        assert pending[0]["delivery_attempts"] == 1

        # Phone reconnects -> store-and-forward delivers queued alert and marks DELIVERED
        with c2.websocket_connect("/ws/alerts") as ws:
            q_msg = ws.receive_json()
            assert q_msg["type"] == "QUEUED_ALERT"
            assert q_msg["alert"]["alert_id"] == alert_id

            # Live demo trigger while connected -> immediate DELIVERED
            live = c2.post(
                "/api/demo/trigger-alert",
                json={"location_name": "Coonoor Valley", "severity": "HIGH", "message": "Live WS test."},
            ).json()
            assert live["alert"]["delivery_status"] == "DELIVERED"
            pushed = ws.receive_json()
            assert pushed["type"] == "NEW_ALERT"

        # Acknowledge persisted
        ack = c2.post(f"/api/alerts/{alert_id}/acknowledge").json()
        assert ack["status"] == "ACKNOWLEDGED"
        assert ack["acknowledged_at"] is not None
        assert ack["delivery_status"] == "DELIVERED"


def test_api_key_auth_when_configured(tmp_path: Path) -> None:
    db = tmp_path / "auth_alerts.db"
    with _client(db, api_key="test-secret-key") as client:
        assert client.get("/health").json()["auth_enabled"] is True
        body = {
            "incident_id": "INC-AUTH-1",
            "severity": "HIGH",
            "location_name": "Ooty",
            "latitude": 11.4,
            "longitude": 76.7,
            "message": "Auth test",
        }
        assert client.post("/api/alerts", json=body).status_code == 401
        assert client.post("/api/alerts", json=body, headers={"X-API-Key": "wrong"}).status_code == 401
        assert client.post("/api/alerts", json=body, headers={"X-API-Key": "test-secret-key"}).status_code == 201
    os.environ.pop("FIRELINE_ALERT_API_KEY", None)
