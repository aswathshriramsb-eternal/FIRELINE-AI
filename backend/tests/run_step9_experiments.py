"""Phase 3 & 4: Run reproducible Nilgiris Baseline vs Optimised experiments & save real results."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.compare import compare_batch, compare_single_seed
from backend.core.config import OUTPUTS_DIR
from backend.core.environment import EnvironmentTimeline, WeatherOverrides
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel
from backend.geospatial.grid_mapper import PROCESSED_NILGIRIS_DIR


def main() -> None:
    demo_cfg = json.loads((ROOT / "data" / "scenarios" / "ooty_coonoor_demo.json").read_text(encoding="utf-8"))
    grid_p = PROCESSED_NILGIRIS_DIR / "grid.npz"
    wx_p = PROCESSED_NILGIRIS_DIR / "weather.npz"
    risk_p = PROCESSED_NILGIRIS_DIR / "risk_maps.npz"

    forest = VirtualForest.from_clean_grid(grid_p)
    timeline = EnvironmentTimeline(wx_p)
    risk = FireRiskModel(risk_path=risk_p, report_path=PROCESSED_NILGIRIS_DIR / "no_ml_report.json")

    ov_raw = demo_cfg["weather_overrides"]
    ov = WeatherOverrides(
        wind_speed_ms=ov_raw["wind_speed_ms"],
        wind_to_deg=ov_raw["wind_to_deg"],
        temp_c=ov_raw["temp_c"],
        humidity_pct=ov_raw["humidity_pct"],
        moisture_offset_pct=ov_raw["moisture_offset_pct"],
    )
    ign = [(int(r), int(c)) for r, c in demo_cfg["simulation"]["ignitions"]]
    # Ensure selected ignition cells are flammable on real WorldCover
    ign = [(r, c) for r, c in ign if forest.flammable[r, c]]
    seed = int(demo_cfg["simulation"]["seed"])

    # 1. Single-seed dry afternoon demo comparison
    demo_cmp = compare_single_seed(
        base_forest=forest,
        timeline=timeline,
        risk_model=risk,
        scenario_id=demo_cfg["simulation"]["base_scenario_id"],
        seed=seed,
        ignitions=ign,
        overrides=ov,
    )

    # 2. Multi-seed Nilgiris nominal & wind_shift (10 seeds each)
    batch_nominal = compare_batch(forest, timeline, risk, scenario_id="nominal", num_seeds=10)
    batch_wind_shift = compare_batch(forest, timeline, risk, scenario_id="wind_shift", num_seeds=10)

    out = {
        "demo_scenario": demo_cfg,
        "demo_single_seed": {
            "seed": demo_cmp["seed"],
            "ignitions": demo_cmp["ignitions"],
            "baseline": {k: v for k, v in demo_cmp["strategies"]["baseline"].items() if not k.startswith("series_")},
            "assign_only": {k: v for k, v in demo_cmp["strategies"]["assign_only"].items() if not k.startswith("series_")},
            "optimised": {k: v for k, v in demo_cmp["strategies"]["optimised"].items() if not k.startswith("series_")},
            "delta": demo_cmp["delta"],
        },
        "batch_nominal_10seeds": batch_nominal["summary"],
        "batch_wind_shift_10seeds": batch_wind_shift["summary"],
    }
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUTS_DIR / "step9_experiment_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out["demo_single_seed"], indent=2))
    print("\nNominal 10-seed summary:", json.dumps(out["batch_nominal_10seeds"], indent=2))
    print("\nWind-shift 10-seed summary:", json.dumps(out["batch_wind_shift_10seeds"], indent=2))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
