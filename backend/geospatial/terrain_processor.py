"""Terrain analysis derived from real Copernicus DEM GLO-30 elevation data."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from backend.geospatial.coordinate_transform import CELL_SIZE_M


def compute_terrain_derivatives(elevation_m: np.ndarray) -> dict[str, np.ndarray]:
    """Compute slope (deg), aspect (deg from N), and Topographic Position Index (m)
    from a real 64x64 100 m elevation raster."""
    elev = np.asarray(elevation_m, dtype=np.float32)
    gy, gx = np.gradient(elev, float(CELL_SIZE_M))
    # Note: row index grows southward -> dy = -north
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    aspect_deg = (np.degrees(np.arctan2(-gx, gy)) % 360.0).astype(np.float32)
    tpi_m = (elev - gaussian_filter(elev, sigma=3.0)).astype(np.float32)
    return {
        "elevation": elev,
        "slope": slope_deg,
        "aspect_deg": aspect_deg,
        "tpi": tpi_m,
    }
