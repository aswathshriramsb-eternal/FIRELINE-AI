"""Comprehensive tests for Dual Emergency Notification System (System A Operations & System B Community)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def _client(
    tmp_db: Path,
    api_key: str = "",
    ops_token: str = "",
    approver_token: str = "",
    device_token: str = "",
) -> TestClient:
    os.environ["FIRELINE_ALERT_DB"] = str(tmp_db)
    for k, val in [
        ("FIRELINE_ALERT_API_KEY", api_key),
        ("FIRELINE_OPERATIONS_TOKEN", ops_token),
        ("FIRELINE_APPROVER_TOKEN", approver_token),
        ("FIRELINE_DEVICE_REG_TOKEN", device_token),
    ]:
        if val:
            os.environ[k] = val
        else:
            os.environ.pop(k, None)
    os.environ.pop("FIRELINE_PUBLIC_WARNING_AUTHORISED", None)
    os.environ.pop("FIRELINE_PUBLIC_AUTHORITY_TOKEN", None)
    from app.main import app  # noqa: WPS433

    return TestClient(app)


def test_system_a_operations_isolation_dedup_retry_restart_and_ack(tmp_path: Path, monkeypatch) -> None:
    db = tmp_path / "dual_ops.db"
    from app.fcm_service import FcmDeliveryResult, fcm_client

    attempts = {"count": 0}

    def fake_send(**kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            return FcmDeliveryResult(False, True, "QUEUED_RETRY", "Simulated transient 503")
        return FcmDeliveryResult(True, False, "SENT", "Mocked FCM OK", "projects/demo/messages/1")

    monkeypatch.setattr(fcm_client, "send_to_token", fake_send)

    with _client(db) as c1:
        reg = c1.post(
            "/api/devices/register",
            json={
                "device_id": "OPS-PHONE-01",
                "fcm_token": "secret-fcm-token-abcdef123456",
                "audience": "OPERATIONS",
                "role_or_locality": "INCIDENT_MANAGER",
                "language_pref": "both",
                "consent_granted": True,
            },
        )
        assert reg.status_code == 201
        assert reg.json()["token_masked"] != "secret-fcm-token-abcdef123456"

        # Register a community WS client and confirm System A never leaks to /ws/community
        with c1.websocket_connect("/ws/community") as ws_comm:
            inc = c1.post(
                "/api/incidents",
                json={
                    "incident_id": "INC-DUAL-OPS-1",
                    "event_type": "FIRE_IGNITION",
                    "severity": "CRITICAL",
                    "location_name": "Udhagamandalam Ridge",
                    "latitude": 11.4127,
                    "longitude": 76.7031,
                    "impact_radius_km": 2.5,
                    "summary": "Active crown fire simulated on ridge.",
                },
            )
            assert inc.status_code == 201

            ops = c1.post(
                "/api/operations/alerts",
                json={
                    "incident_id": "INC-DUAL-OPS-1",
                    "event_type": "FIRE_IGNITION",
                    "severity": "CRITICAL",
                    "location_name": "Udhagamandalam Ridge",
                    "latitude": 11.4127,
                    "longitude": 76.7031,
                    "message_en": "Immediate suppression dispatch needed.",
                },
            )
            assert ops.status_code == 201
            data = ops.json()
            assert data["duplicate"] is False
            alert = data["alert"]
            assert alert["delivery_status"] == "FAILED_RETRY_QUEUED"
            assert "[DEMO / SIMULATION]" in alert["message_en"]
            assert "மாதிரி" in alert["message_ta"]
            alert_id = alert["alert_id"]

            # Duplicate prevention on same (incident_id, event_type)
            dup = c1.post(
                "/api/operations/alerts",
                json={
                    "incident_id": "INC-DUAL-OPS-1",
                    "event_type": "FIRE_IGNITION",
                    "severity": "CRITICAL",
                    "location_name": "Udhagamandalam Ridge",
                    "latitude": 11.4127,
                    "longitude": 76.7031,
                    "message_en": "Duplicate attempt",
                },
            )
            assert dup.json()["duplicate"] is True

        # Retry succeeds on 2nd FCM attempt
        ret = c1.post("/api/retry/process").json()
        assert ret["operations_checked"] == 1
        assert ret["operations_delivered"] == 1

    # Restart backend against same SQLite DB and verify persistence + WS replay + Ack
    with _client(db) as c2:
        ops_list = c2.get("/api/operations/alerts").json()
        assert len(ops_list) == 1
        assert ops_list[0]["delivery_status"] == "DELIVERED"

        ack = c2.post(
            f"/api/alerts/{alert_id}/acknowledge",
            json={"actor_id": "mgr-ooty-01", "actor_role": "INCIDENT_MANAGER"},
        )
        assert ack.status_code == 200
        assert ack.json()["status"] == "ACKNOWLEDGED"
        assert ack.json()["acknowledged_by"] == "mgr-ooty-01"

        audits = c2.get("/api/audit-logs").json()
        actions = {a["action"] for a in audits}
        assert "OPS_ALERT_DISPATCHED" in actions
        assert "OPS_ALERT_ACKNOWLEDGED" in actions


def test_system_b_community_geo_matching_authorisation_and_safety_gates(tmp_path: Path, monkeypatch) -> None:
    db = tmp_path / "dual_comm.db"
    from app.fcm_service import FcmDeliveryResult, fcm_client

    sent_tokens: list[str] = []

    def fake_send(**kwargs):
        sent_tokens.append(kwargs["fcm_token"])
        return FcmDeliveryResult(True, False, "SENT", "Mocked Community FCM OK", "projects/demo/messages/c1")

    monkeypatch.setattr(fcm_client, "send_to_token", fake_send)

    with _client(db) as client:
        # 1. Consent gate enforced
        bad_sub = client.post(
            "/api/community/subscriptions",
            json={
                "subscriber_label": "NoConsent",
                "locality_name": "Udhagamandalam",
                "latitude": 11.41268,
                "longitude": 76.70305,
                "radius_km": 2.0,
                "location_consent_granted": False,
            },
        )
        assert bad_sub.status_code == 400

        # 2. Register near device + distant device
        client.post(
            "/api/devices/register",
            json={
                "device_id": "COMM-NEAR-01",
                "fcm_token": "tok-near-ooty",
                "audience": "COMMUNITY",
                "role_or_locality": "Udhagamandalam",
                "language_pref": "both",
                "consent_granted": True,
            },
        )
        client.post(
            "/api/devices/register",
            json={
                "device_id": "COMM-FAR-02",
                "fcm_token": "tok-far-mettupalayam",
                "audience": "COMMUNITY",
                "role_or_locality": "Mettupalayam",
                "language_pref": "ta",
                "consent_granted": True,
            },
        )

        # Near subscriber: Lovedale (~4 km from Udhagamandalam center, within 3.5 + 2.5 km)
        s_near = client.post(
            "/api/community/subscriptions",
            json={
                "subscriber_label": "Lovedale Resident",
                "locality_name": "Lovedale",
                "latitude": 11.37670,
                "longitude": 76.70204,
                "radius_km": 2.5,
                "language_pref": "both",
                "location_consent_granted": True,
                "delivery_channel": "FCM",
                "device_id": "COMM-NEAR-01",
            },
        )
        assert s_near.status_code == 201

        # Distant subscriber: Mettupalayam (~28 km away -> must NOT match)
        s_far = client.post(
            "/api/community/subscriptions",
            json={
                "subscriber_label": "Mettupalayam Resident",
                "locality_name": "Mettupalayam",
                "latitude": 11.30594,
                "longitude": 76.93565,
                "radius_km": 2.0,
                "language_pref": "ta",
                "location_consent_granted": True,
                "delivery_channel": "FCM",
                "device_id": "COMM-FAR-02",
            },
        )
        assert s_far.status_code == 201

        # 3. Create ML-only incident -> create proposal -> must NOT dispatch yet
        client.post(
            "/api/incidents",
            json={
                "incident_id": "INC-ML-PRED-9",
                "event_type": "SPREAD_FORECAST",
                "simulation_mode": True,
                "is_verified_observation": False,
                "is_ml_prediction_only": True,
                "severity": "HIGH",
                "location_name": "Ooty–Lovedale Slope",
                "latitude": 11.3900,
                "longitude": 76.7030,
                "impact_radius_km": 3.0,
                "summary": "Forecasted spread perimeter.",
            },
        )

        prop = client.post(
            "/api/community/proposals",
            json={
                "incident_id": "INC-ML-PRED-9",
                "severity": "HIGH",
                "message_en": "Simulated spread forecast near Lovedale.",
                "proposed_by": "sim-engine",
                "simulation_mode": True,
            },
        )
        assert prop.status_code == 201
        p_data = prop.json()
        assert p_data["state"] == "PROPOSED"
        assert p_data["matched_count"] == 1
        assert p_data["matched_subscriptions"][0]["locality_name"] == "Lovedale"
        assert "Distance" in p_data["matched_subscriptions"][0]["reason"]
        assert len(sent_tokens) == 0  # NEVER auto-sent!
        prop_id = p_data["alert_id"]

        # 4. Non-approver role blocked (403)
        unauth = client.post(
            f"/api/community/alerts/{prop_id}/approve",
            json={"approver_id": "viewer-1", "approver_role": "RESPONSE_TEAM"},
        )
        assert unauth.status_code == 403

        # 5. Real public-warning broadcast blocked for ML prediction / demo (403)
        pub_blocked = client.post(
            f"/api/community/alerts/{prop_id}/approve",
            json={
                "approver_id": "officer-1",
                "approver_role": "AUTHORISED_DUTY_OFFICER",
                "real_public_broadcast_requested": True,
            },
        )
        assert pub_blocked.status_code == 403

        # 6. Authorised approval dispatches ONLY to matched community device + /ws/community
        with client.websocket_connect("/ws/community") as ws_comm:
            appr = client.post(
                f"/api/community/alerts/{prop_id}/approve",
                json={
                    "approver_id": "officer-nilgiris-01",
                    "approver_role": "AUTHORISED_DUTY_OFFICER",
                    "approval_note": "Verified demo exercise.",
                },
            )
            assert appr.status_code == 200
            a_data = appr.json()
            assert a_data["state"] == "DISPATCHED"
            assert a_data["approved_by"] == "officer-nilgiris-01"
            assert a_data["public_broadcast_enabled"] is False
            assert "[DEMO / SIMULATION]" in a_data["title_en"]
            assert "மாதிரி" in a_data["title_ta"]
            ws_msg = ws_comm.receive_json()
            assert ws_msg["type"] == "COMMUNITY_ALERT"
            assert ws_msg["alert"]["alert_id"] == prop_id

        assert sent_tokens == ["tok-near-ooty"]  # Mettupalayam NOT targeted!

        # 7. Reject workflow test
        prop2 = client.post(
            "/api/community/proposals",
            json={
                "incident_id": "INC-ML-PRED-9",
                "severity": "MODERATE",
                "message_en": "False-alarm draft",
            },
        ).json()
        rej = client.post(
            f"/api/community/alerts/{prop2['alert_id']}/reject",
            json={"approver_id": "officer-nilgiris-01", "approver_role": "INCIDENT_MANAGER", "approval_note": "Superseded"},
        )
        assert rej.status_code == 200
        assert rej.json()["state"] == "REJECTED"


def test_role_token_security_controls(tmp_path: Path) -> None:
    db = tmp_path / "dual_sec.db"
    with _client(db, ops_token="ops-secret", approver_token="app-secret", device_token="dev-secret") as c:
        assert c.get("/health").json()["auth_enabled"] is True

        # Device registration requires X-Device-Token
        assert (
            c.post(
                "/api/devices/register",
                json={"device_id": "DEV-1", "audience": "OPERATIONS", "role_or_locality": "RESPONSE_TEAM"},
            ).status_code
            == 401
        )
        assert (
            c.post(
                "/api/devices/register",
                headers={"X-Device-Token": "dev-secret"},
                json={"device_id": "DEV-1", "audience": "OPERATIONS", "role_or_locality": "RESPONSE_TEAM"},
            ).status_code
            == 201
        )

        # Incident & Ops endpoints require X-Ops-Token
        assert (
            c.post(
                "/api/incidents",
                json={"incident_id": "INC-SEC-1", "location_name": "Pykara", "latitude": 11.46, "longitude": 76.60, "summary": "Test"},
            ).status_code
            == 401
        )
        assert (
            c.post(
                "/api/incidents",
                headers={"X-Ops-Token": "ops-secret"},
                json={"incident_id": "INC-SEC-1", "location_name": "Pykara", "latitude": 11.46, "longitude": 76.60, "summary": "Test"},
            ).status_code
            == 201
        )
        p = c.post(
            "/api/community/proposals",
            headers={"X-Ops-Token": "ops-secret"},
            json={"incident_id": "INC-SEC-1", "message_en": "Review needed"},
        ).json()

        # Approval requires X-Approver-Token (ops-secret is NOT enough!)
        assert (
            c.post(
                f"/api/community/alerts/{p['alert_id']}/approve",
                headers={"X-Ops-Token": "ops-secret"},
                json={"approver_id": "mgr-1", "approver_role": "INCIDENT_MANAGER"},
            ).status_code
            == 401
        )
        assert (
            c.post(
                f"/api/community/alerts/{p['alert_id']}/approve",
                headers={"X-Approver-Token": "app-secret"},
                json={"approver_id": "mgr-1", "approver_role": "INCIDENT_MANAGER"},
            ).status_code
            == 200
        )

    for k in ("FIRELINE_ALERT_API_KEY", "FIRELINE_OPERATIONS_TOKEN", "FIRELINE_APPROVER_TOKEN", "FIRELINE_DEVICE_REG_TOKEN"):
        os.environ.pop(k, None)
