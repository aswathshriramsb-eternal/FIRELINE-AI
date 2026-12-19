"""Real public geospatial dataset loader for the Ooty–Coonoor, Nilgiris study area.

Acquires ONLY the study-area bounding box (plus a safety margin for clean UTM reprojection)
using Cloud-Optimized GeoTIFF (COG) HTTP range requests via rasterio/GDAL — no credentials needed:
1. Copernicus DEM GLO-30 (30 m official ESA/Airbus DSM GeoTIFF via AWS Open Data)
2. ESA WorldCover 2021 v200 (10 m official ESA Land-Cover GeoTIFF via AWS Open Data)
3. Open-Meteo real-time / forecast hourly weather for Ooty–Coonoor (11.382°N, 76.742°E)

Also writes a transparent dataset inventory recording sources requiring registration/API keys.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import rasterio
from rasterio.windows import from_bounds

from backend.core.config import ROOT_DIR
from backend.geospatial.coordinate_transform import StudyArea

RAW_NILGIRIS_DIR = ROOT_DIR / "data" / "raw" / "nilgiris"
META_DIR = ROOT_DIR / "data" / "metadata"

COPERNICUS_DEM_URL = (
    "https://copernicus-dem-30m.s3.amazonaws.com/"
    "Copernicus_DSM_COG_10_N11_00_E076_00_DEM/"
    "Copernicus_DSM_COG_10_N11_00_E076_00_DEM.tif"
)
ESA_WORLDCOVER_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/"
    "v200/2021/map/ESA_WorldCover_10m_2021_v200_N09E075_Map.tif"
)


def _fetch_cog_clip(url: str, dest: Path, study_area: StudyArea, pad_deg: float = 0.015) -> dict[str, Any]:
    """Read only the buffered study-area window from a remote COG and save locally as GeoTIFF."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        with rasterio.open(dest) as src:
            return {
                "status": "cached_local",
                "path": str(dest.relative_to(ROOT_DIR)).replace("\\", "/"),
                "size_bytes": dest.stat().st_size,
                "shape": [src.height, src.width],
                "crs": str(src.crs),
                "res": [round(float(r), 6) for r in src.res],
            }

    west = study_area.west_lon - pad_deg
    south = study_area.south_lat - pad_deg
    east = study_area.east_lon + pad_deg
    north = study_area.north_lat + pad_deg

    env_opts = {
        "GDAL_DISABLE_READDIR_ON_SCANNED_DIR": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
        "VSI_CACHE": "TRUE",
    }
    with rasterio.Env(**env_opts):
        with rasterio.open(f"/vsicurl/{url}") as src:
            win = from_bounds(west, south, east, north, src.transform).round_offsets().round_lengths()
            data = src.read(1, window=win)
            transform = src.window_transform(win)
            meta = src.meta.copy()
            meta.update({
                "driver": "GTiff",
                "height": int(data.shape[0]),
                "width": int(data.shape[1]),
                "transform": transform,
                "compress": "deflate",
            })
            with rasterio.open(dest, "w", **meta) as dst:
                dst.write(data, 1)

    return {
        "status": "downloaded",
        "path": str(dest.relative_to(ROOT_DIR)).replace("\\", "/"),
        "size_bytes": dest.stat().st_size,
        "shape": [int(data.shape[0]), int(data.shape[1])],
        "crs": str(meta["crs"]),
        "res": [round(float(abs(transform.a)), 6), round(float(abs(transform.e)), 6)],
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def _fetch_open_meteo(study_area: StudyArea, dest: Path) -> dict[str, Any]:
    """Fetch 48 hours of hourly meteorological data (temp, RH, wind speed/dir) for Ooty–Coonoor."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={study_area.center_lat:.4f}&longitude={study_area.center_lon:.4f}"
        f"&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m"
        f"&wind_speed_unit=ms&forecast_days=2&timezone=Asia%2FKolkata"
    )
    if dest.exists() and dest.stat().st_size > 200:
        return {
            "status": "cached_local",
            "path": str(dest.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": dest.stat().st_size,
            "url": url,
        }

    req = urllib.request.Request(url, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    dest.write_bytes(raw)
    parsed = json.loads(raw.decode("utf-8"))
    return {
        "status": "downloaded",
        "path": str(dest.relative_to(ROOT_DIR)).replace("\\", "/"),
        "size_bytes": len(raw),
        "url": url,
        "hourly_points": len(parsed.get("hourly", {}).get("time", [])),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def acquire_nilgiris_datasets(study_area: StudyArea) -> dict[str, Any]:
    """Download/cache all publicly accessible no-auth Nilgiris datasets and save inventory JSON."""
    RAW_NILGIRIS_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    dem_info = _fetch_cog_clip(COPERNICUS_DEM_URL, RAW_NILGIRIS_DIR / "copernicus_dem_glo30_ooty_coonoor.tif", study_area)
    wc_info = _fetch_cog_clip(ESA_WORLDCOVER_URL, RAW_NILGIRIS_DIR / "esa_worldcover_10m_2021_ooty_coonoor.tif", study_area)
    wx_info = _fetch_open_meteo(study_area, RAW_NILGIRIS_DIR / "open_meteo_ooty_coonoor.json")

    inventory = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "study_area": study_area.name,
        "region": study_area.region,
        "datasets": [
            {
                "name": "Copernicus DEM GLO-30 (DSM)",
                "source": "ESA / Airbus via AWS Open Data (Copernicus DEM mirror)",
                "url": COPERNICUS_DEM_URL,
                "format": "Cloud-Optimized GeoTIFF (clipped locally)",
                "resolution": "1 arc-second (~30 m)",
                "observation_period": "2011–2015 (TanDEM-X / WorldDEM baseline, Release 2023)",
                "crs": "EPSG:4326 (reprojected to EPSG:32643)",
                "coverage": "N11° E076° tile clipped to Ooty–Coonoor 6.4×6.4 km + margin",
                "license": "Copernicus DEM Licence (free, open, attribution required)",
                "download_status": dem_info["status"],
                "local_info": dem_info,
                "intended_use": "Real 3D terrain mesh, elevation, slope, aspect, TPI, wind exposure",
            },
            {
                "name": "ESA WorldCover 2021 v200",
                "source": "European Space Agency via AWS Open Data",
                "url": ESA_WORLDCOVER_URL,
                "format": "Cloud-Optimized GeoTIFF (clipped locally)",
                "resolution": "10 m",
                "observation_period": "2021 annual composite",
                "crs": "EPSG:4326 (aggregated to EPSG:32643 100 m cells)",
                "coverage": "N09° E075° 3×3° tile clipped to Ooty–Coonoor 6.4×6.4 km + margin",
                "license": "CC BY 4.0",
                "download_status": wc_info["status"],
                "local_info": wc_info,
                "intended_use": "Land cover, fractional vegetation density, built-up assets, documented fuel-load proxy",
            },
            {
                "name": "Open-Meteo Hourly Weather (Ooty–Coonoor)",
                "source": "Open-Meteo (ECMWF / GFS NWP blend)",
                "url": wx_info["url"],
                "format": "JSON (hourly, interpolated to 10-min simulation steps)",
                "resolution": "Point forecast / NWP ~9–11 km grid at 11.382°N, 76.742°E",
                "observation_period": "48-hour operational window from acquisition date",
                "crs": "EPSG:4326",
                "coverage": "Ooty–Coonoor study area center",
                "license": "CC BY 4.0 (Open-Meteo free non-commercial API)",
                "download_status": wx_info["status"],
                "local_info": wx_info,
                "intended_use": "Real ambient temperature, relative humidity, wind speed & wind direction",
            },
            {
                "name": "USGS EarthExplorer (SRTM / Landsat)",
                "source": "USGS",
                "url": "https://earthexplorer.usgs.gov/",
                "format": "GeoTIFF",
                "resolution": "30 m",
                "observation_period": "Archive / ongoing",
                "crs": "EPSG:4326",
                "coverage": "Global",
                "download_status": "not_downloaded_auth_required",
                "note": "Requires free USGS Earthdata account; Copernicus DEM GLO-30 (30 m) already provides equal/newer open coverage.",
                "intended_use": "Alternative DEM / multispectral validation reference",
            },
            {
                "name": "Copernicus Data Space Ecosystem (Sentinel-2)",
                "source": "ESA CDSE",
                "url": "https://dataspace.copernicus.eu/",
                "format": "SAFE / GeoTIFF",
                "resolution": "10–20 m",
                "observation_period": "Ongoing",
                "crs": "UTM 43N",
                "coverage": "Global",
                "download_status": "not_downloaded_auth_required",
                "note": "Requires free CDSE registration & OAuth token for NDVI/NDMI live scenes.",
                "intended_use": "Future live NDVI / NDMI vegetation moisture upgrade",
            },
            {
                "name": "NASA FIRMS Active Fire / Historical Archive",
                "source": "NASA EOSDIS",
                "url": "https://firms.modaps.eosdis.nasa.gov/",
                "format": "CSV / GeoJSON",
                "resolution": "375 m (VIIRS) / 1 km (MODIS)",
                "observation_period": "2000–present",
                "crs": "EPSG:4326",
                "coverage": "Global",
                "download_status": "not_downloaded_api_key_required",
                "note": "Requires free FIRMS MAP_KEY registration to download historical fire detections for Nilgiris.",
                "intended_use": "Real historical wildfire ignition labels for retraining ML ignition model",
            },
            {
                "name": "Tamil Nadu Forest Fire Control Centre & TN Forest Dept",
                "source": "Government of Tamil Nadu",
                "url": "https://tnforestfire.com/",
                "format": "Web portal / reports",
                "resolution": "Beat / division / district level",
                "observation_period": "Seasonal",
                "crs": "N/A",
                "coverage": "Tamil Nadu (incl. Nilgiris)",
                "download_status": "reference_portal_manual_access",
                "note": "No open unauthenticated bulk GeoJSON/CSV API; reference portal (also https://www.forests.tn.gov.in/).",
                "intended_use": "Regional wildfire reference statistics & fire-season context",
            },
        ],
    }

    (META_DIR / "dataset_inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    (META_DIR / "study_area.json").write_text(json.dumps(study_area.to_dict(), indent=2), encoding="utf-8")
    return inventory
