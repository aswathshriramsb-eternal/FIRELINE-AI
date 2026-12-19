"""Tests for MODEL 08 — Fire Detection & Incident Verification AI."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.predictive.model_08_detection import (
    MODEL_08_EVAL_PATH,
    FireDetectionVerifier,
    RawHotspot,
    normalize_confidence,
    run_model_08_validation,
)


def test_verification_state_machine_never_auto_confirms_satellite() -> None:
    assert normalize_confidence("high") == 0.90
    assert normalize_confidence(65) == 0.65

    rep = run_model_08_validation()
    assert MODEL_08_EVAL_PATH.exists()
    assert rep["raw_ingested_after_dedup"] == 4
    assert rep["clustered_incidents"] == 3
    assert rep["auto_confirmed_count"] == 0
    assert "CORROBORATED_DETECTION" in rep["statuses"].values()
    assert "UNVERIFIED" in rep["statuses"].values()

    v = FireDetectionVerifier()
    v.ingest(RawHotspot("S1", "NASA_FIRMS_VIIRS", 11.38, 76.74, "2026-12-19T12:00:00+00:00", 0.95))
    inc = v.cluster_and_verify()[0]
    assert inc.verification_status == "POTENTIAL_DETECTION"
    assert v.set_authorised_status(inc.incident_id, "CONFIRMED_BY_AUTHORISED_SOURCE") is True
    assert v.cluster_and_verify()[0].verification_status == "CONFIRMED_BY_AUTHORISED_SOURCE"


def test_model_08_api_endpoints() -> None:
    with TestClient(app) as client:
        r_post = client.post(
            "/api/model08/ingest",
            json={
                "detection_id": "DEMO-TEST-1",
                "source": "DEMO_SIMULATION",
                "latitude": 11.382,
                "longitude": 76.742,
                "observed_at": "2026-12-19T12:00:00+00:00",
                "confidence": 0.85,
                "is_simulation": True,
            },
        )
        assert r_post.status_code == 200
        assert r_post.json()["accepted"] is True

        r_list = client.get("/api/model08/incidents")
        assert r_list.status_code == 200
        incs = r_list.json()["incidents"]
        assert len(incs) >= 1
        inc_id = incs[0]["incident_id"]

        r_ver = client.post(f"/api/model08/incidents/{inc_id}/verify", json={"status": "CONFIRMED_BY_AUTHORISED_SOURCE"})
        assert r_ver.status_code == 200

        r_ev = client.get("/api/model08/evaluation")
        assert r_ev.status_code == 200
