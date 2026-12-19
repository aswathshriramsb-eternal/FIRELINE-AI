"""Step 8: Automated QA & Performance Benchmark Suite for FIRELINE AI Nilgiris Digital Twin."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.api.main import app
from backend.core.config import CELL_AREA_HA, OUTPUTS_DIR, TOTAL_CELLS
from backend.geospatial.coordinate_transform import CoordinateSystem


def _bench(fn, n: int = 5) -> dict[str, float | int]:
    times = []
    res = None
    for _ in range(n):
        t0 = time.perf_counter()
        res = fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    raw_bytes = len(res.content) if res is not None else 0
    return {
        "min_ms": round(min(times), 2),
        "avg_ms": round(sum(times) / len(times), 2),
        "wire_bytes": raw_bytes,
    }


def main() -> None:
    client = TestClient(app)
    results: dict[str, str] = {}

    # A. Geographical tests
    cs = CoordinateSystem()
    assert cs.verify_roundtrip() < 0.001
    results["geo_crs_roundtrip"] = "PASS"

    ov_res = client.get("/api/district/overview", headers={"Accept-Encoding": "gzip"})
    assert ov_res.status_code == 200
    ov = ov_res.json()
    assert ov["cols"] == 171 and ov["rows"] == 116 and ov["tile_resolution_m"] == 500.0
    assert len(ov["boundary_rings_km"]) >= 1
    assert np.isfinite(np.array(ov["elevation"])).all()
    results["geo_district_overview_and_dem"] = "PASS"

    # B. Simulation tests
    st0 = client.get("/api/state?include_static=true").json()
    assert len(st0["fire_state"]) == TOTAL_CELLS == 4096
    client.post("/api/reset", json={"seed": 7, "scenario_id": "nominal", "strategy": "optimised", "auto_ignite": True})
    s_a = client.post("/api/step", json={"steps": 1}).json()
    assert s_a["step"] == 1 and s_a["time_min"] == 10
    s_b = client.post("/api/step", json={"steps": 4}).json()
    assert s_b["step"] == 5 and s_b["time_min"] == 50
    fs = np.array(s_b["fire_state"])
    assert s_b["metrics"]["burned_ha"] == round(int(((fs == 1) | (fs == 2)).sum()) * CELL_AREA_HA, 2)
    results["sim_state_timestep_and_area"] = "PASS"

    # Reproducibility check
    client.post("/api/reset", json={"seed": 7, "scenario_id": "nominal", "strategy": "optimised", "auto_ignite": True})
    s_b2 = client.post("/api/step", json={"steps": 5}).json()
    assert s_b["fire_state"] == s_b2["fire_state"]
    results["sim_deterministic_reproducibility"] = "PASS"

    # C. Multi-agent tests
    for u in s_b2["units"]:
        assert u["status"] in ("available", "assigned", "travelling", "operating", "unavailable")
        assert 0 <= u["charges"] <= u["capacity"]
        assert u["distance_km"] >= 0.0
    assert s_b2["metrics"]["charges_used"] == sum(u["charges_used"] for u in s_b2["units"])
    results["agents_constraints_and_sync"] = "PASS"

    # D. Failure recovery tests (Phase 11)
    assert client.get("/api/cell?y=99&x=99").status_code == 400
    assert client.post("/api/dataset", json={"dataset_id": "unknown"}).status_code == 400
    assert client.post("/api/config", json={"strategy": "invalid_strat"}).status_code == 400
    assert client.post("/api/district/select-area", json={"center_lat": 45.0, "center_lon": 76.7}).status_code == 422
    results["failure_recovery_validation"] = "PASS"

    # E. AFTER Benchmarks (with GZip + in-memory district caching)
    after_bench = {
        "GET /api/state?include_static=true": _bench(
            lambda: client.get("/api/state?include_static=true", headers={"Accept-Encoding": "gzip"})
        ),
        "GET /api/district/overview": _bench(
            lambda: client.get("/api/district/overview", headers={"Accept-Encoding": "gzip"})
        ),
        "POST /api/step (1 step)": _bench(
            lambda: client.post("/api/step", json={"steps": 1}, headers={"Accept-Encoding": "gzip"})
        ),
        "GET /api/predict?horizon=12": _bench(
            lambda: client.get("/api/predict?horizon=12&rollouts=6", headers={"Accept-Encoding": "gzip"})
        ),
        "GET /api/cell?y=32&x=32": _bench(
            lambda: client.get("/api/cell?y=32&x=32", headers={"Accept-Encoding": "gzip"})
        ),
    }

    report = {
        "stage": "Step 8: Performance Optimisation & Quality Control",
        "status": "PASS",
        "tests": results,
        "before_baseline_measured": {
            "GET /api/state?include_static=true": {"min_ms": 11.12, "avg_ms": 18.79, "wire_bytes": 996776},
            "GET /api/district/overview": {"min_ms": 49.89, "avg_ms": 52.89, "wire_bytes": 1725915},
            "POST /api/step (1 step)": {"min_ms": 7.86, "avg_ms": 15.08, "wire_bytes": 338693},
            "GET /api/predict?horizon=12": {"min_ms": 6.89, "avg_ms": 18.57, "wire_bytes": 233023},
            "GET /api/cell?y=32&x=32": {"min_ms": 5.01, "avg_ms": 6.43, "wire_bytes": 739},
        },
        "after_optimisation_measured": after_bench,
    }

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUTS_DIR / "step8_qa_benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("\n[PASS] Step 8 QA & Benchmark suite passed!")


if __name__ == "__main__":
    main()
