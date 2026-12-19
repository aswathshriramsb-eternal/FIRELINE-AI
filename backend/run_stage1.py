"""Stage 1 runner: instantiate, verify, and visualize the 64x64 Virtual Forest."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

# Ensure project root is importable when run as a script
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.config import DATA_CLEAN_DIR, OUTPUTS_DIR
from backend.core.forest import VirtualForest


def main() -> None:
    forest = VirtualForest.from_clean_grid()

    # Apply initial t=0 atmospheric conditions from cleaned weather dataset
    wx = np.load(DATA_CLEAN_DIR / "weather.npz")
    forest.apply_environment(
        temp_c=float(wx["temp"][0]),
        humidity_pct=float(wx["hum"][0]),
        wind_speed_ms=float(wx["speed"][0]),
        wind_to_deg=float(wx["to_deg"][0]),
    )

    summary = forest.summary()
    invalid_total = sum(summary["invalid_values"].values())
    assert summary["total_cells"] == 4096, f"Expected 4096 cells, got {summary['total_cells']}"
    assert invalid_total == 0, f"Found invalid values in forest layers: {summary['invalid_values']}"

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    snap_path = OUTPUTS_DIR / "virtual_forest_stage1.json"
    with open(snap_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    preview_path = forest.render_preview_png(OUTPUTS_DIR / "virtual_forest_preview.png")

    sample_cells = [
        forest.get_cell(14, 48),  # settlement asset
        forest.get_cell(32, 32),  # center forest cell
        forest.get_cell(58, 8),   # depot cell
    ]

    print("=== FIRELINE AI — STAGE 1: VIRTUAL FOREST VERIFIED ===")
    print(json.dumps(summary, indent=2))
    print("\n=== SAMPLE CELLS ===")
    for c in sample_cells:
        print(f"({c.y:2d}, {c.x:2d}) {c.veg_name:<28} elev={c.elevation:6.1f}m slope={c.slope:4.1f}° "
              f"dens={c.vegetation_density:.2f} fuel={c.fuel_availability:.2f} moist={c.moisture:4.1f}% "
              f"temp={c.temperature:4.1f}°C w_exp={c.wind_exposure:.2f} state={c.fire_state_name} int={c.fire_intensity:.2f}")
    print(f"\nSaved summary: {snap_path}")
    print(f"Saved preview: {preview_path}")


if __name__ == "__main__":
    main()
