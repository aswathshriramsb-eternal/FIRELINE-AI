"""Reproducible end-to-end Nilgiris (Ooty–Coonoor) geospatial pipeline runner.

Usage:
    python -m backend.geospatial.run_pipeline
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.geospatial.coordinate_transform import CoordinateSystem
from backend.geospatial.data_loader import acquire_nilgiris_datasets
from backend.geospatial.grid_mapper import PROCESSED_NILGIRIS_DIR, build_nilgiris_processed_bundle
from backend.geospatial.validation import validate_nilgiris_dataset


def main() -> None:
    cs = CoordinateSystem()
    sa = cs.study_area
    print("=== NILGIRIS STUDY AREA (EPSG:32643 | 64x64 | 100 m cells | 6.4x6.4 km) ===")
    print(f"Center: {sa.center_lat:.4f}°N, {sa.center_lon:.4f}°E")
    print(f"WGS84 bounds: lat [{sa.south_lat:.5f}, {sa.north_lat:.5f}], lon [{sa.west_lon:.5f}, {sa.east_lon:.5f}]")

    print("\n[1/3] Acquiring real public Nilgiris datasets (Copernicus DEM 30m, ESA WorldCover 10m, Open-Meteo)...")
    inv = acquire_nilgiris_datasets(sa)
    for ds in inv["datasets"][:3]:
        print(f"  - {ds['name']}: {ds['download_status']} ({ds.get('local_info', {}).get('size_bytes', 0):,} bytes)")

    print("\n[2/3] Reprojecting, clipping, aligning, and aggregating to exact 64x64 100 m grid...")
    meta = build_nilgiris_processed_bundle(cs)
    print(f"  - Real elevation range: {meta['elevation_range_m'][0]} m – {meta['elevation_range_m'][1]} m")
    print(f"  - Real ESA WorldCover breakdown: {meta['land_cover_breakdown']}")

    print("\n[3/3] Running automated data quality & alignment validation...")
    report_path = ROOT / "data" / "reports" / "nilgiris_data_quality_report.json"
    rep = validate_nilgiris_dataset(
        cs,
        PROCESSED_NILGIRIS_DIR / "grid.npz",
        PROCESSED_NILGIRIS_DIR / "weather.npz",
        report_path,
    )
    print(json.dumps({
        "status": rep["status"],
        "total_cells": rep["total_cells"],
        "mean_data_confidence": rep["mean_data_confidence"],
        "elevation_stats_m": rep["elevation_stats_m"],
        "slope_stats_deg": rep["slope_stats_deg"],
        "crs_roundtrip_max_error_m": rep["crs_roundtrip_max_error_m"],
        "issues": rep["issues"],
    }, indent=2))
    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    main()
