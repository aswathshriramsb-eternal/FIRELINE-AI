"""Automated geospatial data quality & alignment validation for the Nilgiris 64x64 grid."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from backend.geospatial.coordinate_transform import GRID_SIZE, CoordinateSystem


def validate_nilgiris_dataset(
    cs: CoordinateSystem,
    grid_npz_path: Path,
    weather_npz_path: Path,
    report_out_path: Path,
) -> dict[str, Any]:
    g = np.load(grid_npz_path)
    w = np.load(weather_npz_path)

    expected = (GRID_SIZE, GRID_SIZE)
    checks: dict[str, Any] = {}
    issues: list[str] = []

    required_arrays = ["elevation", "veg_type", "veg_density", "moisture", "asset", "land_cover_code", "data_confidence"]
    for k in required_arrays:
        if k not in g:
            issues.append(f"Missing array '{k}' in grid.npz")
            checks[f"shape_{k}"] = False
            continue
        arr = g[k]
        ok_shape = arr.shape == expected
        ok_finite = bool(np.isfinite(arr).all())
        checks[f"shape_{k}"] = ok_shape
        checks[f"finite_{k}"] = ok_finite
        if not ok_shape:
            issues.append(f"Array '{k}' has shape {arr.shape}, expected {expected}")
        if not ok_finite:
            issues.append(f"Array '{k}' contains NaN/Inf values")

    elev = g["elevation"]
    # Sanity range for Nilgiris (Ooty–Coonoor sits ~1,500–2,650 m elevation!)
    elev_ok = bool(1000.0 <= float(elev.min()) <= float(elev.max()) <= 3000.0)
    checks["elevation_nilgiris_range_ok"] = elev_ok
    if not elev_ok:
        issues.append(f"Elevation range [{elev.min():.1f}, {elev.max():.1f}] m unusual for Ooty–Coonoor")

    roundtrip_err_m = cs.verify_roundtrip()
    checks["crs_roundtrip_under_1mm"] = roundtrip_err_m < 0.001

    checks["weather_steps_ok"] = int(len(w["speed"])) >= 144 and bool(np.isfinite(w["speed"]).all())
    checks["cell_count"] = int(elev.size)
    checks["total_cells_4096"] = int(elev.size) == 4096

    conf = g["data_confidence"]
    report = {
        "status": "PASS" if len(issues) == 0 else "WARN",
        "study_area": cs.study_area.to_dict(),
        "crs_roundtrip_max_error_m": round(roundtrip_err_m, 8),
        "total_cells": int(elev.size),
        "mean_data_confidence": round(float(conf.mean()), 4),
        "min_data_confidence": round(float(conf.min()), 4),
        "elevation_stats_m": {
            "min": round(float(elev.min()), 2),
            "mean": round(float(elev.mean()), 2),
            "max": round(float(elev.max()), 2),
        },
        "slope_stats_deg": {
            "min": round(float(g["f_slope"].min()), 2),
            "mean": round(float(g["f_slope"].mean()), 2),
            "max": round(float(g["f_slope"].max()), 2),
        },
        "vegetation_density_stats": {
            "min": round(float(g["veg_density"].min()), 3),
            "mean": round(float(g["veg_density"].mean()), 3),
            "max": round(float(g["veg_density"].max()), 3),
        },
        "asset_cells": int((g["asset"] > 0).sum()),
        "flammable_cells": int((g["veg_type"] > 0).sum()),
        "land_cover_counts": {
            str(int(k)): int(c)
            for k, c in zip(*np.unique(g["land_cover_code"], return_counts=True))
        },
        "weather_stats": {
            "steps": int(len(w["speed"])),
            "wind_speed_ms": [round(float(w["speed"].min()), 2), round(float(w["speed"].max()), 2)],
            "temp_c": [round(float(w["temp"].min()), 2), round(float(w["temp"].max()), 2)],
            "humidity_pct": [round(float(w["hum"].min()), 1), round(float(w["hum"].max()), 1)],
        },
        "checks": checks,
        "issues": issues,
    }

    report_out_path.parent.mkdir(parents=True, exist_ok=True)
    report_out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
