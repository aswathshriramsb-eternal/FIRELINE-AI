"""Shared configuration and constants for FIRELINE AI Digital Twin."""
import os
from pathlib import Path
import numpy as np

GRID_SIZE: int = 64                  # 64 x 64 grid
CELL_SIZE_M: int = 100               # 100 m cell resolution
AREA_KM: float = GRID_SIZE * CELL_SIZE_M / 1000.0   # 6.4 km x 6.4 km
CELL_AREA_HA: float = (CELL_SIZE_M * CELL_SIZE_M) / 10_000.0  # 1.0 ha per cell
CELL_AREA_KM2: float = (CELL_SIZE_M * CELL_SIZE_M) / 1_000_000.0  # 0.01 km^2 per cell
TOTAL_CELLS: int = GRID_SIZE * GRID_SIZE            # 4,096 cells

STEP_MINUTES: int = 10               # 10-minute simulation interval
HORIZON_STEPS: int = 144             # 144 steps = 24 hours

# Fire states
STATE_UNBURNED: int = 0
STATE_BURNING: int = 1
STATE_BURNED: int = 2
STATE_FIREBREAK: int = 3

STATE_NAMES = {
    STATE_UNBURNED: "unburned",
    STATE_BURNING: "burning",
    STATE_BURNED: "burned",
    STATE_FIREBREAK: "firebreak",
}

# Vegetation classes (matching existing data/raw/vegetation.json & pipeline.py)
VEG_NAMES = {
    0: "Non-flammable / Water / Rock",
    1: "Grassland",
    2: "Shrubland",
    3: "Mixed Forest",
    4: "Dense Forest",
    5: "Settlement / Asset",
}

# Base fuel flammability factor, nominal burn duration (steps), and max fuel load
VEG_FLAMMABILITY = np.array([0.0, 1.0, 0.8, 0.5, 0.4, 0.12], dtype=np.float32)
VEG_BURN_STEPS = np.array([0, 2, 4, 7, 10, 2], dtype=np.int16)
VEG_BASE_LOAD = np.array([0.0, 0.2, 0.5, 0.8, 1.0, 0.3], dtype=np.float32)

# Atmospheric lapse rate (standard dry/ambient approximation: -6.5 C per 1000 m)
TEMP_LAPSE_C_PER_M: float = 0.0065

# Default depot / command base coordinates (row=y, col=x)
BASE_DEPOT: tuple[int, int] = (58, 8)

# Project paths
ROOT_DIR: Path = Path(__file__).resolve().parents[2]
DATA_RAW_DIR: Path = ROOT_DIR / "data" / "raw"
DATA_CLEAN_DIR: Path = ROOT_DIR / "data" / "clean"
OUTPUTS_DIR: Path = ROOT_DIR / "outputs"


def load_env_file(env_path: Path) -> None:
    """Load KEY=VALUE lines from a local .env file without overriding deployed host env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


load_env_file(ROOT_DIR / ".env")
load_env_file(ROOT_DIR / ".env.local")
