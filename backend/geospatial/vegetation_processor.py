"""Real ESA WorldCover 2021 (10 m) -> 64x64 (100 m) vegetation & land-cover aggregation.

Explicitly documents assumptions:
- ESA WorldCover provides satellite-derived land-cover classes (10 m), NOT tree species or live fuel moisture.
- Vegetation density is computed directly from the real fraction of vegetated 10 m pixels inside each 100 m cell.
- Fuel-load index is a documented normalized proxy [0..1] derived from land-cover class weights & cover fraction.
"""
from __future__ import annotations

import numpy as np

# Official ESA WorldCover 2021 v200 class definitions
ESA_WORLDCOVER_CLASSES: dict[int, str] = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}

# Mapping from ESA WorldCover class -> Fireline CA veg_type (0..5)
ESA_TO_FIRELINE_VEG: dict[int, int] = {
    10: 4,   # Tree cover -> Dense Forest (or Mixed Forest if partial canopy)
    20: 2,   # Shrubland -> Shrubland
    30: 1,   # Grassland -> Grassland
    40: 1,   # Cropland / tea plantations -> Grassland/light-fuel equivalent
    50: 5,   # Built-up -> Settlement / Asset
    60: 0,   # Bare / sparse -> Non-flammable
    70: 0,   # Snow/ice -> Non-flammable
    80: 0,   # Water -> Non-flammable
    90: 1,   # Wetland -> Light/damp grass
    95: 3,   # Mangroves -> Mixed
    100: 1,  # Moss/lichen -> Light grass
}

# Documented assumed relative fuel-load weight [0..1] per Fireline vegetation class
FUEL_LOAD_WEIGHT = np.array([0.0, 0.28, 0.52, 0.78, 0.96, 0.30], dtype=np.float32)


def aggregate_worldcover_to_cell(sub_pixels: np.ndarray) -> dict[str, float | int | str]:
    """Aggregate all 10 m ESA WorldCover pixels falling inside one 100 m x 100 m cell."""
    valid = sub_pixels[sub_pixels > 0]
    total_count = max(1, int(sub_pixels.size))
    valid_frac = float(valid.size) / float(total_count)

    if valid.size == 0:
        return {
            "lc_code": 0,
            "lc_name": "No data",
            "veg_type": 0,
            "veg_density": 0.0,
            "fuel_load": 0.0,
            "asset": 0,
            "valid_frac": 0.0,
        }

    vals, counts = np.unique(valid, return_counts=True)
    dominant = int(vals[int(np.argmax(counts))])
    lc_name = ESA_WORLDCOVER_CLASSES.get(dominant, f"Class {dominant}")

    # Real fractional cover inside the 100 m cell
    tree_frac = float((valid == 10).sum()) / float(valid.size)
    shrub_frac = float((valid == 20).sum()) / float(valid.size)
    grass_crop_frac = float(np.isin(valid, [30, 40, 90, 100]).sum()) / float(valid.size)
    built_frac = float((valid == 50).sum()) / float(valid.size)

    veg_density = float(np.clip(tree_frac + 0.75 * shrub_frac + 0.45 * grass_crop_frac, 0.0, 1.0))

    # Map dominant class cleanly, separating Dense Forest (>=60% tree) from Mixed Forest (25-60% tree)
    if built_frac >= 0.25:
        veg_type = 5
    elif tree_frac >= 0.60:
        veg_type = 4
    elif tree_frac >= 0.25:
        veg_type = 3
    else:
        veg_type = ESA_TO_FIRELINE_VEG.get(dominant, 0)

    asset = 1 if (built_frac >= 0.25 or dominant == 50) else 0
    fuel_load = float(np.clip(FUEL_LOAD_WEIGHT[veg_type] * max(0.25 if veg_type > 0 else 0.0, veg_density), 0.0, 1.0))

    return {
        "lc_code": dominant,
        "lc_name": lc_name,
        "veg_type": int(veg_type),
        "veg_density": round(veg_density, 3),
        "fuel_load": round(fuel_load, 3),
        "asset": asset,
        "valid_frac": round(valid_frac, 3),
    }
