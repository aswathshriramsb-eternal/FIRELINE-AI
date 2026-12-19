"""Builds the unified, aligned, offline-ready Nilgiris (Ooty–Coonoor) 64x64 dataset bundle."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter

from backend.core.config import HORIZON_STEPS, ROOT_DIR
from backend.geospatial.coordinate_transform import GRID_SIZE, CoordinateSystem
from backend.geospatial.data_loader import RAW_NILGIRIS_DIR
from backend.geospatial.raster_processor import (
    reproject_dem_to_grid,
    reproject_worldcover_10m_to_utm,
)
from backend.geospatial.terrain_processor import compute_terrain_derivatives
from backend.geospatial.vegetation_processor import (
    ESA_WORLDCOVER_CLASSES,
    aggregate_worldcover_to_cell,
)

PROCESSED_NILGIRIS_DIR = ROOT_DIR / "data" / "processed" / "nilgiris"


def _process_open_meteo_weather(wx_json_path: Path, out_npz: Path) -> dict[str, Any]:
    raw = json.loads(wx_json_path.read_text(encoding="utf-8"))
    hourly = raw["hourly"]
    df = pd.DataFrame({
        "time": pd.to_datetime(hourly["time"]),
        "temp": hourly["temperature_2m"],
        "hum": hourly["relative_humidity_2m"],
        "speed": hourly["wind_speed_10m"],
        "dir_from": hourly["wind_direction_10m"],
    }).set_index("time").sort_index()

    # Meteorological "wind from" -> "blowing toward" bearing, interpolated via u/v vector components
    to_rad = np.deg2rad((df["dir_from"].values + 180.0) % 360.0)
    df["u"] = df["speed"].values * np.sin(to_rad)
    df["v"] = df["speed"].values * np.cos(to_rad)

    resampled = df[["u", "v", "temp", "hum"]].resample("10min").interpolate("time").ffill().bfill()
    resampled = resampled.iloc[: HORIZON_STEPS + 1]

    speed = np.hypot(resampled["u"].values, resampled["v"].values).astype(np.float32)
    to_deg = (np.degrees(np.arctan2(resampled["u"].values, resampled["v"].values)) % 360.0).astype(np.float32)
    temp = resampled["temp"].values.astype(np.float32)
    hum = np.clip(resampled["hum"].values, 5.0, 100.0).astype(np.float32)

    np.savez(out_npz, speed=speed, to_deg=to_deg, temp=temp, hum=hum)
    return {
        "source": "Open-Meteo (real operational NWP data for Ooty–Coonoor)",
        "start_time_ist": str(resampled.index[0]),
        "end_time_ist": str(resampled.index[-1]),
        "steps": int(len(speed)),
        "mean_temp_c": round(float(temp.mean()), 2),
        "mean_hum_pct": round(float(hum.mean()), 1),
        "mean_wind_ms": round(float(speed.mean()), 2),
    }


def build_nilgiris_processed_bundle(cs: CoordinateSystem) -> dict[str, Any]:
    PROCESSED_NILGIRIS_DIR.mkdir(parents=True, exist_ok=True)
    sa = cs.study_area

    dem_path = RAW_NILGIRIS_DIR / "copernicus_dem_glo30_ooty_coonoor.tif"
    wc_path = RAW_NILGIRIS_DIR / "esa_worldcover_10m_2021_ooty_coonoor.tif"
    wx_path = RAW_NILGIRIS_DIR / "open_meteo_ooty_coonoor.json"

    # 1. Real DEM -> 64x64 EPSG:32643 100 m grid
    elev_m, dem_valid = reproject_dem_to_grid(str(dem_path), sa)
    terr = compute_terrain_derivatives(elev_m)

    # 2. Real ESA WorldCover 10 m -> 640x640 -> aggregate 10x10 blocks into 64x64 cells
    wc_sub = reproject_worldcover_10m_to_utm(str(wc_path), sa)

    veg_type = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int64)
    veg_density = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    fuel_load = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    lc_code = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int16)
    asset = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int64)
    wc_valid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            block = wc_sub[r * 10 : (r + 1) * 10, c * 10 : (c + 1) * 10]
            agg = aggregate_worldcover_to_cell(block)
            lc_code[r, c] = int(agg["lc_code"])
            veg_type[r, c] = int(agg["veg_type"])
            veg_density[r, c] = float(agg["veg_density"])
            fuel_load[r, c] = float(agg["fuel_load"])
            asset[r, c] = int(agg["asset"])
            wc_valid[r, c] = float(agg["valid_frac"])

    # Overall per-cell data confidence (fraction of valid DEM + valid WorldCover sub-pixels)
    data_confidence = np.clip(0.5 * dem_valid + 0.5 * wc_valid, 0.0, 1.0).astype(np.float32)

    # 3. Real Open-Meteo weather -> 145 ten-minute steps
    wx_meta = _process_open_meteo_weather(wx_path, PROCESSED_NILGIRIS_DIR / "weather.npz")
    wx = np.load(PROCESSED_NILGIRIS_DIR / "weather.npz")

    # 4. Fuel moisture proxy (explicitly labelled estimated-proxy — NOT satellite-measured live moisture!)
    mean_rh = float(wx["hum"].mean())
    elev_norm = (elev_m - float(elev_m.min())) / max(1.0, float(elev_m.max() - elev_m.min()))
    # Higher humidity, denser shaded canopy, and cooler high elevation hold slightly higher fuel moisture
    moisture_proxy = np.clip(
        8.0 + 0.16 * mean_rh + 4.5 * veg_density + 3.0 * elev_norm,
        6.0,
        36.0,
    ).astype(np.float32)

    # 5. Geographic coordinates per cell
    lat_arr, lon_arr, utm_e_arr, utm_n_arr = cs.all_cell_centers_arrays()

    # 6. Proxy road proximity (use built-up distance as accessibility proxy until OSM road layer is added)
    from scipy.ndimage import distance_transform_edt
    if asset.any():
        dist_built_m = (distance_transform_edt(asset == 0) * 100.0).astype(np.float32)
    else:
        dist_built_m = np.full((GRID_SIZE, GRID_SIZE), 1500.0, dtype=np.float32)

    # 7. Save unified grid.npz matching VirtualForest schema + extra real geospatial layers
    aspect_rad = np.deg2rad(terr["aspect_deg"])
    np.savez(
        PROCESSED_NILGIRIS_DIR / "grid.npz",
        elevation=terr["elevation"],
        veg_type=veg_type,
        veg_density=veg_density,
        moisture=moisture_proxy,
        asset=asset,
        ignitions=np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32),  # No FIRMS key yet -> transparent heuristic risk!
        land_cover_code=lc_code,
        data_confidence=data_confidence,
        lat=lat_arr.astype(np.float32),
        lon=lon_arr.astype(np.float32),
        utm_e=utm_e_arr.astype(np.float32),
        utm_n=utm_n_arr.astype(np.float32),
        f_elevation=terr["elevation"],
        f_slope=terr["slope"],
        f_asp_sin=np.sin(aspect_rad).astype(np.float32),
        f_asp_cos=np.cos(aspect_rad).astype(np.float32),
        f_tpi=terr["tpi"],
        f_moisture=moisture_proxy,
        f_fuel_load=fuel_load,
        f_veg_type=veg_type.astype(np.float32),
        f_veg_density=veg_density,
        f_dist_road=dist_built_m,
        f_nbr_fuel=uniform_filter(fuel_load, 5).astype(np.float32),
        f_nbr_moisture=uniform_filter(moisture_proxy, 5).astype(np.float32),
        f_dryness=(1.0 - moisture_proxy / 40.0).astype(np.float32),
    )

    # 8. Transparent heuristic ignition & vulnerability proxy (explicitly NOT trained on historical FIRMS yet!)
    flam = veg_type > 0
    slope_n = np.clip(terr["slope"] / 25.0, 0.0, 1.0)
    dry_n = np.clip(1.0 - moisture_proxy / 35.0, 0.0, 1.0)
    near_built = np.exp(-dist_built_m / 900.0)
    ign_heur = np.where(
        flam,
        np.clip(0.30 * dry_n + 0.28 * fuel_load + 0.22 * slope_n + 0.20 * near_built, 0.0, 1.0),
        0.0,
    ).astype(np.float32)
    vuln_heur = np.where(
        flam,
        np.clip(0.45 * fuel_load + 0.30 * slope_n + 0.25 * (asset > 0).astype(np.float32), 0.0, 1.0),
        0.0,
    ).astype(np.float32)
    np.savez(PROCESSED_NILGIRIS_DIR / "risk_maps.npz", ignition_prob=ign_heur, vulnerability=vuln_heur)

    lc_summary = {
        ESA_WORLDCOVER_CLASSES.get(int(k), str(int(k))): int(c)
        for k, c in zip(*np.unique(lc_code, return_counts=True))
    }

    meta = {
        "dataset_id": "nilgiris_ooty_coonoor",
        "title": "Nilgiris (Ooty–Coonoor) Real-World Digital Twin",
        "study_area": sa.to_dict(),
        "data_provenance": {
            "elevation": "REAL — Copernicus DEM GLO-30 (ESA/Airbus, ~30 m)",
            "slope_aspect_tpi": "DERIVED — from real Copernicus DEM over 100 m EPSG:32643 grid",
            "land_cover_veg_density": "REAL — ESA WorldCover 2021 v200 (10 m, aggregated 100 sub-pixels/cell)",
            "weather": "REAL — Open-Meteo hourly NWP interpolated to 10-min steps",
            "fuel_load": "ASSUMED PROXY — normalized [0..1] from ESA WorldCover classes & cover fraction",
            "moisture": "ESTIMATED PROXY — from real Open-Meteo RH, canopy density & elevation (not satellite live moisture)",
            "ignition_history": "UNAVAILABLE (NASA FIRMS requires MAP_KEY) — using transparent heuristic risk scorer",
            "roads": "Built-up settlement proximity used as proxy until OpenStreetMap road vectors are added",
        },
        "weather_meta": wx_meta,
        "land_cover_breakdown": lc_summary,
        "elevation_range_m": [round(float(elev_m.min()), 1), round(float(elev_m.max()), 1)],
    }
    (PROCESSED_NILGIRIS_DIR / "nilgiris_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
