"""Dynamic 64x64 (100 m cell, 6.4 km x 6.4 km) Simulation Area Extractor.

Given any user-selected (center_lat, center_lon) inside the Nilgiris district:
- Snaps the 6.4 km x 6.4 km bounding box to EPSG:32643 (UTM Zone 43N) 100 m grid
- Reprojects real Copernicus DEM GLO-30 (from local district GeoTIFF) to exact 64x64
- Aggregates real ESA WorldCover 2021 (from local district GeoTIFF) to exact 64x64
- Computes slope, aspect, TPI, vegetation density, fuel load, and data confidence
- Fetches (or falls back offline to district weather) Open-Meteo hourly weather at (center_lat, center_lon)
- Saves to data/processed/nilgiris_selected/ so the existing Fireline simulation engine runs identically!
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt, uniform_filter

from backend.core.config import HORIZON_STEPS, ROOT_DIR
from backend.geospatial.coordinate_transform import (
    CELL_SIZE_M,
    CRS_UTM43N,
    GRID_SIZE,
    CoordinateSystem,
)
from backend.geospatial.data_loader import _fetch_open_meteo
from backend.geospatial.district_loader import DISTRICT_RAW_DIR
from backend.geospatial.grid_mapper import PROCESSED_NILGIRIS_DIR, _process_open_meteo_weather
from backend.geospatial.raster_processor import reproject_dem_to_grid
from backend.geospatial.terrain_processor import compute_terrain_derivatives
from backend.geospatial.vegetation_processor import (
    ESA_WORLDCOVER_CLASSES,
    aggregate_worldcover_to_cell,
)

SELECTED_PROC_DIR = ROOT_DIR / "data" / "processed" / "nilgiris_selected"


def extract_simulation_area(center_lat: float, center_lon: float) -> dict[str, Any]:
    """Extract a real 64x64 (100 m cell, 6.4x6.4 km) simulation grid centered at (center_lat, center_lon)."""
    dem_path = DISTRICT_RAW_DIR / "nilgiris_district_dem_30m.tif"
    wc_path = DISTRICT_RAW_DIR / "nilgiris_district_worldcover_10m.tif"
    if not dem_path.exists() or not wc_path.exists():
        raise FileNotFoundError("District rasters not found; run python -m backend.geospatial.district_loader")

    cs = CoordinateSystem(center_lat=center_lat, center_lon=center_lon)
    sa = cs.study_area

    SELECTED_PROC_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Real DEM -> 64x64 100 m UTM grid
    elev_m, dem_valid = reproject_dem_to_grid(str(dem_path), sa)
    terr = compute_terrain_derivatives(elev_m)

    # 2. Real WorldCover -> 320x320 (20 m sub-grid = 5x5 = 25 sub-pixels per 100 m cell)
    sub_n = GRID_SIZE * 5
    sub_res = CELL_SIZE_M / 5.0
    dst_tfm = from_origin(sa.west_e, sa.north_n, sub_res, sub_res)
    wc_sub = np.zeros((sub_n, sub_n), dtype=np.uint8)
    with rasterio.open(wc_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=wc_sub,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata if src.nodata is not None else 0,
            dst_transform=dst_tfm,
            dst_crs=CRS_UTM43N,
            dst_nodata=0,
            resampling=Resampling.nearest,
        )

    veg_type = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int64)
    veg_density = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    fuel_load = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    lc_code = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int16)
    asset = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int64)
    wc_valid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            block = wc_sub[r * 5 : (r + 1) * 5, c * 5 : (c + 1) * 5]
            agg = aggregate_worldcover_to_cell(block)
            lc_code[r, c] = int(agg["lc_code"])
            veg_type[r, c] = int(agg["veg_type"])
            veg_density[r, c] = float(agg["veg_density"])
            fuel_load[r, c] = float(agg["fuel_load"])
            asset[r, c] = int(agg["asset"])
            wc_valid[r, c] = float(agg["valid_frac"])

    data_confidence = np.clip(0.5 * dem_valid + 0.5 * wc_valid, 0.0, 1.0).astype(np.float32)

    # 3. Weather: fetch Open-Meteo for selected center, or fall back cleanly to offline cached weather
    wx_json = SELECTED_PROC_DIR / f"wx_{center_lat:.3f}_{center_lon:.3f}.json"
    wx_npz = SELECTED_PROC_DIR / "weather.npz"
    try:
        _fetch_open_meteo(sa, wx_json)
        wx_meta = _process_open_meteo_weather(wx_json, wx_npz)
    except Exception:
        # Offline fallback to cached Ooty-Coonoor weather
        fallback_wx = np.load(PROCESSED_NILGIRIS_DIR / "weather.npz")
        np.savez(wx_npz, **{k: fallback_wx[k] for k in fallback_wx.files})
        wx_meta = {"source": "Offline cached Open-Meteo (Nilgiris regional)"}

    wx = np.load(wx_npz)
    mean_rh = float(wx["hum"].mean())
    elev_norm = (elev_m - float(elev_m.min())) / max(1.0, float(elev_m.max() - elev_m.min()))
    moisture_proxy = np.clip(
        8.0 + 0.16 * mean_rh + 4.5 * veg_density + 3.0 * elev_norm,
        6.0,
        36.0,
    ).astype(np.float32)

    lat_arr, lon_arr, utm_e_arr, utm_n_arr = cs.all_cell_centers_arrays()
    if asset.any():
        dist_built_m = (distance_transform_edt(asset == 0) * 100.0).astype(np.float32)
    else:
        dist_built_m = np.full((GRID_SIZE, GRID_SIZE), 1500.0, dtype=np.float32)

    aspect_rad = np.deg2rad(terr["aspect_deg"])
    np.savez(
        SELECTED_PROC_DIR / "grid.npz",
        elevation=terr["elevation"],
        veg_type=veg_type,
        veg_density=veg_density,
        moisture=moisture_proxy,
        asset=asset,
        ignitions=np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32),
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
    np.savez(SELECTED_PROC_DIR / "risk_maps.npz", ignition_prob=ign_heur, vulnerability=vuln_heur)

    meta = {
        "dataset_id": "nilgiris_selected",
        "title": f"Selected Area ({center_lat:.4f}°N, {center_lon:.4f}°E)",
        "study_area": sa.to_dict(),
        "weather_meta": wx_meta,
        "elevation_range_m": [round(float(elev_m.min()), 1), round(float(elev_m.max()), 1)],
        "land_cover_breakdown": {
            ESA_WORLDCOVER_CLASSES.get(int(k), str(int(k))): int(c)
            for k, c in zip(*np.unique(lc_code, return_counts=True))
        },
    }
    (SELECTED_PROC_DIR / "nilgiris_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
