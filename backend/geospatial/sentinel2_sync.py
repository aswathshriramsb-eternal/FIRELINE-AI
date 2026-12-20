"""Zero-cost ESA Copernicus Data Space Ecosystem (CDSE) Sentinel-2 L2A OAuth fetcher.

Authenticates via OAuth2 client_credentials using server-side environment variables
(CDSE_CLIENT_ID, CDSE_CLIENT_SECRET) and fetches a 64x64 Sentinel-2 L2A band stack
(B04 Red, B08 NIR, B11 SWIR, SCL Scene Classification Layer) aligned to the active
Ooty-Coonoor / Nilgiris study area bounding box.

Outputs:
- data/raw/nilgiris/sentinel2_bands.npz (consumed directly by Model 06)
- data/raw/nilgiris/sentinel2_status.json (non-secret sync diagnostics)
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
import numpy as np
import rasterio
from rasterio.io import MemoryFile

from backend.core.config import GRID_SIZE, ROOT_DIR
from backend.predictive.model_06_vegetation import (
    apply_scl_cloud_mask,
    compute_ndmi,
    compute_ndvi,
)

CDSE_TOKEN_URL = (
    "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
)
CDSE_PROCESS_URL = "https://sh.dataspace.copernicus.eu/api/v1/process"

NILGIRIS_RAW_DIR = ROOT_DIR / "data" / "raw" / "nilgiris"
SENTINEL2_NPZ_PATH = NILGIRIS_RAW_DIR / "sentinel2_bands.npz"
SENTINEL2_STATUS_PATH = NILGIRIS_RAW_DIR / "sentinel2_status.json"

DEFAULT_BBOX = [76.7126, 11.3531, 76.7714, 11.4109]

EVALSCRIPT_S2_L2A = """//VERSION=3
function setup() {
  return {
    input: ["B04", "B08", "B11", "SCL"],
    output: {
      bands: 4,
      sampleType: "FLOAT32"
    }
  };
}

function evaluatePixel(sample) {
  return [sample.B04, sample.B08, sample.B11, sample.SCL];
}
"""


def cdse_credentials_configured() -> bool:
    return bool(
        os.environ.get("CDSE_CLIENT_ID", "").strip()
        and os.environ.get("CDSE_CLIENT_SECRET", "").strip()
    )


def get_sentinel2_status() -> dict[str, Any]:
    configured = cdse_credentials_configured()
    present = SENTINEL2_NPZ_PATH.exists()
    meta: dict[str, Any] = {}
    if SENTINEL2_STATUS_PATH.exists():
        try:
            meta = json.loads(SENTINEL2_STATUS_PATH.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    if present and not meta:
        try:
            s2 = np.load(SENTINEL2_NPZ_PATH)
            red = apply_scl_cloud_mask(s2["red"], s2["scl"])
            nir = apply_scl_cloud_mask(s2["nir"], s2["scl"])
            swir = apply_scl_cloud_mask(s2["swir"], s2["scl"])
            ndvi = compute_ndvi(red, nir)
            ndmi = compute_ndmi(nir, swir)
            valid = np.isfinite(ndvi) & np.isfinite(ndmi)
            meta = {
                "cloud_masked_pct": round(100.0 * (1.0 - float(valid.mean())), 1),
                "mean_ndvi": round(float(np.nanmean(ndvi)), 3) if valid.any() else None,
                "mean_ndmi": round(float(np.nanmean(ndmi)), 3) if valid.any() else None,
            }
        except Exception:
            pass
    return {
        "source": "ESA Copernicus Data Space (Sentinel-2 L2A)",
        "cdse_configured": configured,
        "local_scene_present": present,
        **meta,
    }


def sync_sentinel2_bands(
    bbox: list[float] | None = None,
    lookback_days: int = 45,
) -> dict[str, Any]:
    """Authenticate via CDSE OAuth2 client_credentials and cache 64x64 Sentinel-2 bands."""
    client_id = os.environ.get("CDSE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("CDSE_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        return {
            "synced": False,
            "cdse_configured": False,
            "error": "CDSE_CLIENT_ID and CDSE_CLIENT_SECRET are not configured in .env or server environment.",
        }

    use_bbox = bbox if (bbox and len(bbox) == 4) else DEFAULT_BBOX
    now_utc = datetime.now(timezone.utc)
    from_utc = now_utc - timedelta(days=max(7, min(int(lookback_days), 180)))
    time_from = from_utc.strftime("%Y-%m-%dT00:00:00Z")
    time_to = now_utc.strftime("%Y-%m-%dT23:59:59Z")

    def _redact(msg: str) -> str:
        return msg.replace(client_secret, "***").replace(client_id, "***")

    try:
        with httpx.Client(timeout=30.0) as client:
            tok_resp = client.post(
                CDSE_TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            if tok_resp.status_code != 200:
                return {
                    "synced": False,
                    "cdse_configured": True,
                    "error": _redact(
                        f"CDSE OAuth token request failed (HTTP {tok_resp.status_code}): {tok_resp.text[:220]}"
                    ),
                }
            access_token = str(tok_resp.json().get("access_token", "")).strip()
            if not access_token:
                return {
                    "synced": False,
                    "cdse_configured": True,
                    "error": "CDSE OAuth token response missing access_token.",
                }

            payload = {
                "input": {
                    "bounds": {
                        "bbox": [float(v) for v in use_bbox],
                        "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"},
                    },
                    "data": [
                        {
                            "type": "sentinel-2-l2a",
                            "dataFilter": {
                                "timeRange": {"from": time_from, "to": time_to},
                                "mosaickingOrder": "leastCC",
                                "maxCloudCoverage": 75,
                            },
                        }
                    ],
                },
                "output": {
                    "width": GRID_SIZE,
                    "height": GRID_SIZE,
                    "responses": [{"identifier": "default", "format": {"type": "image/tiff"}}],
                },
                "evalscript": EVALSCRIPT_S2_L2A,
            }

            proc_resp = client.post(
                CDSE_PROCESS_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                    "Accept": "image/tiff",
                },
            )
            if proc_resp.status_code != 200:
                return {
                    "synced": False,
                    "cdse_configured": True,
                    "error": _redact(
                        f"CDSE Process API failed (HTTP {proc_resp.status_code}): {proc_resp.text[:220]}"
                    ),
                }

        with MemoryFile(proc_resp.content) as memfile:
            with memfile.open() as ds:
                if ds.count < 4:
                    return {
                        "synced": False,
                        "cdse_configured": True,
                        "error": f"Expected 4 bands (B04, B08, B11, SCL), received {ds.count}.",
                    }
                red = ds.read(1).astype(np.float32)
                nir = ds.read(2).astype(np.float32)
                swir = ds.read(3).astype(np.float32)
                scl = np.rint(ds.read(4)).astype(np.int16)

        NILGIRIS_RAW_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(SENTINEL2_NPZ_PATH, red=red, nir=nir, swir=swir, scl=scl)

        red_m = apply_scl_cloud_mask(red, scl)
        nir_m = apply_scl_cloud_mask(nir, scl)
        swir_m = apply_scl_cloud_mask(swir, scl)
        ndvi = compute_ndvi(red_m, nir_m)
        ndmi = compute_ndmi(nir_m, swir_m)
        valid = np.isfinite(ndvi) & np.isfinite(ndmi)

        status_meta = {
            "synced_at_utc": now_utc.isoformat(),
            "bbox": [round(float(v), 5) for v in use_bbox],
            "time_range": {"from": time_from, "to": time_to},
            "cloud_masked_pct": round(100.0 * (1.0 - float(valid.mean())), 1),
            "mean_ndvi": round(float(np.nanmean(ndvi)), 3) if valid.any() else None,
            "mean_ndmi": round(float(np.nanmean(ndmi)), 3) if valid.any() else None,
        }
        SENTINEL2_STATUS_PATH.write_text(json.dumps(status_meta, indent=2), encoding="utf-8")
        return {
            "synced": True,
            "cdse_configured": True,
            "local_scene_present": True,
            **status_meta,
        }
    except Exception as exc:
        return {
            "synced": False,
            "cdse_configured": True,
            "error": _redact(str(exc)),
        }
