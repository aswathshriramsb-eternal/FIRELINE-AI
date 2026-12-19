"""Stage: Nilgiris Real-World Geospatial Coordinate Transformations.

Defines the exact 6.4 km x 6.4 km Ooty–Coonoor study area in WGS 84 / UTM Zone 43N (EPSG:32643)
with exact 100 m x 100 m cells (64 x 64 = 4,096 cells), and provides bijective conversions
between (row, col), UTM metres (EPSG:32643), WGS 84 (lat, lon EPSG:4326), and 3D world XZ.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from pyproj import Transformer

GRID_SIZE = 64
CELL_SIZE_M = 100.0
AREA_M = GRID_SIZE * CELL_SIZE_M  # 6,400 m x 6,400 m

CRS_WGS84 = "EPSG:4326"
CRS_UTM43N = "EPSG:32643"

# Study area center: Ooty–Coonoor forest & ghat corridor (Doddabetta ridge -> Ketti Valley -> Coonoor slopes)
STUDY_CENTER_LAT = 11.3820
STUDY_CENTER_LON = 76.7420


@dataclass(frozen=True)
class StudyArea:
    name: str
    region: str
    crs_metric: str
    crs_geo: str
    center_lat: float
    center_lon: float
    west_e: float
    east_e: float
    south_n: float
    north_n: float
    west_lon: float
    east_lon: float
    south_lat: float
    north_lat: float
    grid_size: int = GRID_SIZE
    cell_size_m: float = CELL_SIZE_M

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "region": self.region,
            "rationale": (
                "Positioned along the Ooty–Coonoor corridor in the Nilgiris, capturing steep ghat/ridge relief "
                "(Doddabetta/Ketti slopes), mixed shola/montane forest, grassland/shrubland, tea/cropland edges, "
                "and built-up settlements inside a single 6.4 km x 6.4 km (64x64, 100 m cell) metric grid."
            ),
            "crs_metric": self.crs_metric,
            "crs_geo": self.crs_geo,
            "grid_size": self.grid_size,
            "cell_size_m": self.cell_size_m,
            "total_cells": self.grid_size * self.grid_size,
            "area_km": [6.4, 6.4],
            "area_km2": 40.96,
            "center_latlon": [round(self.center_lat, 6), round(self.center_lon, 6)],
            "utm_bounds": {
                "west": round(self.west_e, 1),
                "east": round(self.east_e, 1),
                "south": round(self.south_n, 1),
                "north": round(self.north_n, 1),
            },
            "wgs84_bounds": {
                "west_lon": round(self.west_lon, 6),
                "east_lon": round(self.east_lon, 6),
                "south_lat": round(self.south_lat, 6),
                "north_lat": round(self.north_lat, 6),
            },
        }


class CoordinateSystem:
    """Bijective transformer for the Ooty–Coonoor 64x64 simulation grid."""

    def __init__(self, center_lat: float = STUDY_CENTER_LAT, center_lon: float = STUDY_CENTER_LON) -> None:
        self.to_utm = Transformer.from_crs(CRS_WGS84, CRS_UTM43N, always_xy=True)
        self.to_geo = Transformer.from_crs(CRS_UTM43N, CRS_WGS84, always_xy=True)

        cx_e, cy_n = self.to_utm.transform(center_lon, center_lat)
        # Snap grid origin cleanly to nearest 100 m UTM multiple for exact raster alignment
        west_e = round((cx_e - AREA_M / 2.0) / CELL_SIZE_M) * CELL_SIZE_M
        north_n = round((cy_n + AREA_M / 2.0) / CELL_SIZE_M) * CELL_SIZE_M
        east_e = west_e + AREA_M
        south_n = north_n - AREA_M

        corners_lonlat = [
            self.to_geo.transform(west_e, north_n),
            self.to_geo.transform(east_e, north_n),
            self.to_geo.transform(west_e, south_n),
            self.to_geo.transform(east_e, south_n),
        ]
        lons = [p[0] for p in corners_lonlat]
        lats = [p[1] for p in corners_lonlat]

        self.study_area = StudyArea(
            name="Ooty–Coonoor Forest & Ghat Corridor",
            region="Nilgiris District, Tamil Nadu, India",
            crs_metric=CRS_UTM43N,
            crs_geo=CRS_WGS84,
            center_lat=center_lat,
            center_lon=center_lon,
            west_e=west_e,
            east_e=east_e,
            south_n=south_n,
            north_n=north_n,
            west_lon=min(lons),
            east_lon=max(lons),
            south_lat=min(lats),
            north_lat=max(lats),
        )

    def cell_center_utm(self, row: int, col: int) -> tuple[float, float]:
        """Return (easting_m, northing_m) for the center of cell (row, col); row=0 is north."""
        e = self.study_area.west_e + (col + 0.5) * CELL_SIZE_M
        n = self.study_area.north_n - (row + 0.5) * CELL_SIZE_M
        return e, n

    def cell_center_latlon(self, row: int, col: int) -> tuple[float, float]:
        """Return (lat, lon) in EPSG:4326 for the center of cell (row, col)."""
        e, n = self.cell_center_utm(row, col)
        lon, lat = self.to_geo.transform(e, n)
        return float(lat), float(lon)

    def all_cell_centers_arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Return 64x64 arrays: (lat, lon, utm_e, utm_n)."""
        rows, cols = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
        utm_e = self.study_area.west_e + (cols + 0.5) * CELL_SIZE_M
        utm_n = self.study_area.north_n - (rows + 0.5) * CELL_SIZE_M
        lon, lat = self.to_geo.transform(utm_e, utm_n)
        return (
            np.asarray(lat, dtype=np.float64),
            np.asarray(lon, dtype=np.float64),
            np.asarray(utm_e, dtype=np.float64),
            np.asarray(utm_n, dtype=np.float64),
        )

    def utm_to_cell(self, easting: float, northing: float) -> tuple[int, int]:
        col = int(np.clip(np.floor((easting - self.study_area.west_e) / CELL_SIZE_M), 0, GRID_SIZE - 1))
        row = int(np.clip(np.floor((self.study_area.north_n - northing) / CELL_SIZE_M), 0, GRID_SIZE - 1))
        return row, col

    def verify_roundtrip(self) -> float:
        """Return maximum round-trip transform error in metres across all 4,096 cells."""
        lat, lon, e0, n0 = self.all_cell_centers_arrays()
        e1, n1 = self.to_utm.transform(lon, lat)
        return float(np.max(np.hypot(e1 - e0, n1 - n0)))
