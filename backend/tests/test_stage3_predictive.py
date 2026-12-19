"""Stage 3 automated tests: Ignition Risk, Spread Forecaster, Vulnerable Regions & Evaluation Report."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.environment import EnvironmentTimeline
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.service import PredictiveAIService


def main() -> None:
    forest = VirtualForest.from_clean_grid()
    timeline = EnvironmentTimeline()
    service = PredictiveAIService(forest, timeline)

    sc = timeline.build_scenario("nominal")
    eng = FireSimulationEngine(forest.clone(), seed=7)
    eng.ignite([(18, 22), (34, 44)])
    wx = timeline.get_weather(sc, 0)
    for t in range(4):
        eng.step(timeline.get_weather(sc, t), record_history=False)

    # 1. Prediction payload & exclusion rules
    pred = service.predict(eng, wx, horizon_steps=12, num_rollouts=6)
    ign = np.array(pred["ignition_risk"]).reshape(64, 64)
    exc = np.array(pred["ignition_excluded"]).reshape(64, 64)
    exp = np.array(pred["forecast_exposure"]).reshape(64, 64)
    unc = np.array(pred["forecast_uncertainty"]).reshape(64, 64)

    assert ign.shape == (64, 64)
    assert exp.shape == (64, 64)
    assert unc.shape == (64, 64)
    assert np.all((ign >= 0.0) & (ign <= 1.0))
    assert np.all((exp >= 0.0) & (exp <= 1.0))
    assert np.all((unc >= 0.0) & (unc <= 1.0))
    # Verify burning & burned cells are strictly excluded from new ignition predictions
    non_unburned = eng.forest.fire_state != 0
    assert np.all(exc[non_unburned] == 1), "Active/burned cells must be excluded!"
    assert np.all(ign[non_unburned] == 0.0), "Excluded cells must have zero ignition score!"
    # Verify forecast exposure is strictly distinct from currently burning cells
    assert np.all(exp[eng.forest.fire_state == 1] == 0.0)
    print(f"[PASS] Module 1 & 2: Ignition & Forecast grids valid (compute={pred['compute_ms']} ms, active_model={pred['active_model']})")

    # 2. Vulnerable regions ranked & explained
    regions = pred["vulnerable_regions"]
    assert len(regions) > 0
    assert regions[0]["exposure_score"] >= regions[-1]["exposure_score"]
    assert all(r["explanation"] for r in regions)
    print(f"[PASS] Module 3: {len(regions)} vulnerable regions ranked (top={regions[0]['name']} score={regions[0]['exposure_score']})")

    # 3. Cell explanation
    unb_pts = np.argwhere((eng.forest.fire_state == 0) & eng.forest.flammable)
    cy, cx = int(unb_pts[0, 0]), int(unb_pts[0, 1])
    ex = service.explain_cell(eng, wx, cy, cx, horizon_steps=12)
    assert ex["is_prediction"] is True and len(ex["ignition_reason"]) > 5
    print(f"[PASS] Cell explanation ({cy},{cx}): {ex['ignition_reason']}")

    # 4. Full genuine evaluation report (spatial-block CV + hindcast across horizons 3/6/12/18)
    eval_rep = service.build_evaluation_report(forest, scenario_id="nominal")
    assert eval_rep["ignition_cv_report"]["ml_training_status"] == "trained"
    assert len(eval_rep["spread_hindcast_report"]["horizons"]) == 4
    print("\n=== STAGE 3 GENUINE EVALUATION REPORT ===")
    print(json.dumps(eval_rep["ignition_cv_report"]["models"], indent=2))
    print(json.dumps(eval_rep["spread_hindcast_report"]["horizons"], indent=2))
    print("\n[PASS] Stage 3 evaluation report written to outputs/stage3_predictive_eval.json")


if __name__ == "__main__":
    main()
