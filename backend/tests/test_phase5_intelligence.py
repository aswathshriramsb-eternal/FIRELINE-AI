"""Tests for Phase 5 & Phase 9 intelligence and FIRELINE ALERT emitter endpoints."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app


def test_phase5_intelligence_and_alert_emit(monkeypatch) -> None:
    monkeypatch.delenv("FIRELINE_ALERT_URL", raising=False)
    with TestClient(app) as client:
        # Advance 3 steps so burning cells exist for smoke estimate
        client.post("/api/step", json={"steps": 3})

        sat = client.get("/api/intelligence/satellite")
        assert sat.status_code == 200
        assert sat.json()["is_satellite_observation"] is True
        assert sat.json()["source"] == "NASA FIRMS"

        smoke = client.get("/api/intelligence/smoke")
        assert smoke.status_code == 200
        s_data = smoke.json()
        assert s_data["is_estimate"] is True
        assert len(s_data["concentration_grid"]) == 64

        water = client.get("/api/intelligence/water?limit=5")
        assert water.status_code == 200
        w_data = water.json()
        assert w_data["total_mapped_features"] > 0
        assert len(w_data["nearest_water_bodies"]) == 5

        evac = client.get("/api/intelligence/evacuation?limit=4")
        assert evac.status_code == 200
        e_data = evac.json()
        assert e_data["is_planning_estimate"] is True
        assert len(e_data["nearby_settlements"]) == 4

        fb = client.post(
            "/api/intelligence/firebreak",
            json={"fb_y": 32, "fb_x": 36, "vertical": True, "half": 6, "steps": 15},
        )
        assert fb.status_code == 200
        fb_data = fb.json()
        assert fb_data["firebreak_cells_cleared"] > 0
        assert fb_data["firebreak_burned_ha"] <= fb_data["baseline_burned_ha"]

        mc = client.post("/api/intelligence/monte-carlo", json={"n_runs": 4, "steps": 10, "base_seed": 77})
        assert mc.status_code == 200
        mc_data = mc.json()
        assert mc_data["n_runs"] == 4
        assert mc_data["p10_burned_ha"] <= mc_data["p90_burned_ha"]

        emit = client.post(
            "/api/alert/emit",
            json={"severity": "HIGH", "location_name": "Ooty–Coonoor", "message": "Test perimeter alert"},
        )
        assert emit.status_code == 200
        em_data = emit.json()
        assert em_data["delivered"] is False  # no target_url configured
        assert em_data["payload"]["simulation_mode"] is True
        assert "[DEMO / SIMULATION]" in em_data["payload"]["message"]
