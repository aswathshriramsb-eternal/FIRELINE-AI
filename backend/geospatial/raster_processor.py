"""Raster reprojection, clipping, NoData masking, and 100 m grid alignment via rasterio."""
from __future__ import annotations

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt

from backend.geospatial.coordinate_transform import (
    CELL_SIZE_M,
    CRS_UTM43N,
    GRID_SIZE,
    StudyArea,
)


def reproject_dem_to_grid(dem_tif_path: str, study_area: StudyArea) -> tuple[np.ndarray, np.ndarray]:
    """Reproject real Copernicus DEM GLO-30 into exact 64x64 EPSG:32643 100 m grid.

    Returns (elevation_m [64x64], valid_fraction [64x64]).
    """
    dst_transform = from_origin(study_area.west_e, study_area.north_n, CELL_SIZE_M, CELL_SIZE_M)
    dst = np.full((GRID_SIZE, GRID_SIZE), np.nan, dtype=np.float32)

    with rasterio.open(dem_tif_path) as src:
        src_data = src.read(1).astype(np.float32)
        if src.nodata is not None:
            src_data[src_data == src.nodata] = np.nan
        reproject(
            source=src_data,
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=np.nan,
            dst_transform=dst_transform,
            dst_crs=CRS_UTM43N,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )

    valid_mask = np.isfinite(dst)
    valid_frac = valid_mask.astype(np.float32)

    if not valid_mask.all() and valid_mask.any():
        # Fill any rare NoData cell strictly from nearest valid real DEM pixel (and keep lower confidence!)
        idx = distance_transform_edt(~valid_mask, return_distances=False, return_indices=True)
        dst[~valid_mask] = dst[tuple(idx)][~valid_mask]

    return dst, valid_frac


def reproject_worldcover_10m_to_utm(wc_tif_path: str, study_area: StudyArea) -> np.ndarray:
    """Reproject ESA WorldCover 2021 10 m raster to exact 640x640 EPSG:32643 (10 m cells).

    Gives exactly 10x10 = 100 real 10 m land-cover pixels per 100 m x 100 m simulation cell!
    """
    sub_size = GRID_SIZE * 10  # 640 x 640
    sub_res = CELL_SIZE_M / 10.0  # 10.0 m
    dst_transform = from_origin(study_area.west_e, study_area.north_n, sub_res, sub_res)
    dst = np.zeros((sub_size, sub_size), dtype=np.uint8)

    with rasterio.open(wc_tif_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata if src.nodata is not None else 0,
            dst_transform=dst_transform,
            dst_crs=CRS_UTM43N,
            dst_nodata=0,
            resampling=Resampling.nearest,
        )

    return dst
