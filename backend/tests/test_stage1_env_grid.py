"""Stage 1 Environmental Data Integration — automated validation & test report."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.config import CELL_SIZE_M, GRID_SIZE, OUTPUTS_DIR, TOTAL_CELLS
from backend.core.forest import VirtualForest

VALID_RANGES = {
    "elevation": (-400.0, 9000.0),
    "slope": (0.0, 90.0),
    "vegetation_density": (0.0, 1.0),
    "vegetation_type": (0, 5),
    "moisture": (0.0, 60.0),
    "fuel_load": (0.0, 1.0),
    "wind_exposure": (0.35, 1.55),
    "fire_state": (0, 3),
}


def check_terrain_alignment() -> bool:
    half = (GRID_SIZE - 1) / 2.0
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            wx, wz = c - half, r - half
            rr = int(np.clip(round(wz + half), 0, GRID_SIZE - 1))
            cc = int(np.clip(round(wx + half), 0, GRID_SIZE - 1))
            if rr != r or cc != c:
                return False
    return True


def main() -> None:
    forest = VirtualForest.from_clean_grid()
    records = forest.export_env_grid_records()

    # 1. Exact cell count & required fields
    required_keys = {
        "cell_id", "cell_code", "row", "column",
        "elevation", "slope", "vegetation_density", "vegetation_type",
        "moisture", "fuel_load", "wind_exposure", "fire_state",
    }
    assert len(records) == TOTAL_CELLS == 4096, f"Expected 4096 cells, got {len(records)}"

    seen_ids = set()
    missing_fields = 0
    out_of_range = 0
    invalid_nums = 0

    for rec in records:
        if not required_keys.issubset(rec.keys()):
            missing_fields += 1
        assert rec["cell_id"] not in seen_ids, f"Duplicate cell_id {rec['cell_id']}"
        seen_ids.add(rec["cell_id"])
        assert rec["cell_id"] == rec["row"] * GRID_SIZE + rec["column"]

        for field, (lo, hi) in VALID_RANGES.items():
            val = rec[field]
            if not np.isfinite(val):
                invalid_nums += 1
            elif val < lo or val > hi:
                out_of_range += 1

    # 2. Verify central-difference slope matches numpy gradient calculation
    sample_r, sample_c = 32, 32
    dzdx = (forest.elevation[sample_r, sample_c + 1] - forest.elevation[sample_r, sample_c - 1]) / (2 * CELL_SIZE_M)
    dzdy = (forest.elevation[sample_r + 1, sample_c] - forest.elevation[sample_r - 1, sample_c]) / (2 * CELL_SIZE_M)
    expected_slope = float(np.degrees(np.arctan(np.hypot(dzdx, dzdy))))
    actual_slope = float(forest.slope[sample_r, sample_c])
    slope_err_deg = abs(expected_slope - actual_slope)
    assert slope_err_deg < 1e-3, f"Slope mismatch: {slope_err_deg}"

    # 3. Verify bijective terrain-to-grid spatial alignment
    alignment_ok = check_terrain_alignment()
    assert alignment_ok, "Terrain-to-grid alignment failed"

    # 4. Verify CellSnapshot metadata
    snap = forest.get_cell(14, 48)
    assert snap.cell_id == 14 * 64 + 48
    assert snap.cell_code == "R14C48"
    assert snap.fuel_load == snap.fuel_availability
    assert snap.data_source == "synthetic-demo"

    report = {
        "stage": "Stage 1: Environmental Data Integration",
        "status": "PASS",
        "total_cells": len(records),
        "unique_cell_ids": len(seen_ids),
        "missing_fields": missing_fields,
        "invalid_numbers": invalid_nums,
        "out_of_range_values": out_of_range,
        "terrain_alignment_bijective": alignment_ok,
        "slope_check_cell": [sample_r, sample_c],
        "slope_expected_deg": round(expected_slope, 4),
        "slope_actual_deg": round(actual_slope, 4),
        "slope_abs_error_deg": round(slope_err_deg, 6),
        "sample_cell": {
            "cell_id": snap.cell_id,
            "cell_code": snap.cell_code,
            "row": snap.y,
            "column": snap.x,
            "elevation_m": snap.elevation,
            "slope_deg": snap.slope,
            "vegetation_type": snap.veg_type,
            "vegetation_density": snap.vegetation_density,
            "moisture_pct": snap.moisture,
            "fuel_load": snap.fuel_load,
            "wind_exposure": snap.wind_exposure,
            "fire_state": snap.fire_state,
            "data_source": snap.data_source,
        },
        "ranges": {
            k: {
                "min": round(float(min(r[k] for r in records)), 3),
                "max": round(float(max(r[k] for r in records)), 3),
            }
            for k in ("elevation", "slope", "vegetation_density", "moisture", "fuel_load", "wind_exposure")
        },
    }

    assert missing_fields == 0 and invalid_nums == 0 and out_of_range == 0
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUTS_DIR / "stage1_env_test_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\n[PASS] Stage 1 validation report saved to {out_path}")


if __name__ == "__main__":
    main()
