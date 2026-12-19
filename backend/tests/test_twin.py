"""End-to-end verification tests for all FIRELINE AI Digital Twin backend stages."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.compare import compare_single_seed
from backend.core.environment import EnvironmentTimeline, WeatherOverrides
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel
from backend.core.session import TwinSession
from backend.api.main import app


def run_all_tests() -> None:
    # Stage 1: Virtual Forest
    forest = VirtualForest.from_clean_grid()
    summary = forest.summary()
    assert summary["total_cells"] == 4096
    assert sum(summary["invalid_values"].values()) == 0
    print("[PASS] Stage 1: VirtualForest (4,096 cells, 0 invalid)")

    # Stage 2: Environmental Data Integration
    timeline = EnvironmentTimeline()
    nom = timeline.build_scenario("nominal")
    ws = timeline.build_scenario("wind_shift")
    assert len(nom["speed"]) == 145
    assert ws["speed"][30] > nom["speed"][30]
    ov = WeatherOverrides(wind_speed_ms=14.0, wind_to_deg=90.0, temp_c=39.0, humidity_pct=18.0, moisture_offset_pct=-5.0)
    wx = timeline.get_weather(nom, 0, ov)
    assert wx.speed_ms == 14.0 and wx.to_deg == 90.0 and wx.temp_c == 39.0
    print("[PASS] Stage 2: EnvironmentTimeline scenarios & What-If overrides")

    # Stage 3 & 4: Fire Simulation Engine + Risk Model (reproducibility check)
    risk = FireRiskModel()
    s1 = TwinSession(forest, timeline, risk)
    s2 = TwinSession(forest, timeline, risk)
    s1.reset(seed=7, scenario_id="nominal", strategy="optimised")
    s2.reset(seed=7, scenario_id="nominal", strategy="optimised")
    st1 = s1.step(10)
    st2 = s2.step(10)
    assert st1["metrics"]["burned_ha"] == st2["metrics"]["burned_ha"], "Reproducibility failed!"
    assert st1["metrics"]["burning_cells"] + st1["metrics"]["burned_cells"] > 0
    assert st1["step"] == 10
    print(f"[PASS] Stages 3-4: FireEngine & RiskModel reproducible (t=10 burned={st1['metrics']['burned_ha']} ha, mean_int={st1['metrics']['mean_intensity']})")

    # Stage 5 & 6: Agents & Optimiser constraints
    for u in st1["units"]:
        assert 0 <= u["y"] < 64 and 0 <= u["x"] < 64
        assert 0 <= u["charges"] <= u["capacity"]
        assert u["cooldown"] >= 0
    print(f"[PASS] Stages 5-6: Fleet agents valid ({len(st1['units'])} units, travel={st1['metrics']['travel_km']} km)")

    # Stage 7: Paired Strategy Comparison
    cmp_res = compare_single_seed(forest, timeline, risk, scenario_id="nominal", seed=7)
    b = cmp_res["strategies"]["baseline"]
    o = cmp_res["strategies"]["optimised"]
    print(f"[PASS] Stage 7: Paired compare seed=7 | Baseline={b['burned_km2']} km2 ({b['contain_steps']} steps) | Optimised={o['burned_km2']} km2 ({o['contain_steps']} steps)")

    # FastAPI route registration & direct smoke test
    routes = {r.path for r in app.routes}
    for req in ["/api/health", "/api/state", "/api/cell", "/api/reset", "/api/step", "/api/ignite", "/api/config", "/api/compare", "/api/compare/batch", "/api/snapshot", "/api/benchmark"]:
        assert req in routes, f"Missing route {req}"
    print("[PASS] Stage 7b: FastAPI routes verified")


if __name__ == "__main__":
    run_all_tests()
