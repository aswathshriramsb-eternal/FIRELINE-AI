"""Stage 2: Environmental data integration, weather scenarios, and live What-If overrides."""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import DATA_CLEAN_DIR, HORIZON_STEPS


@dataclass(frozen=True)
class WeatherPoint:
    """Atmospheric conditions for a single 10-minute step."""
    speed_ms: float
    to_deg: float          # direction wind blows TOWARD (0=N, 90=E, 180=S, 270=W)
    temp_c: float
    humidity_pct: float
    moisture_offset_pct: float = 0.0

    def to_tuple(self) -> tuple[float, float, float, float]:
        return (self.speed_ms, self.to_deg, self.temp_c, self.humidity_pct)

    def to_dict(self) -> dict[str, float]:
        return {k: round(float(v), 2) for k, v in asdict(self).items()}


@dataclass
class WeatherOverrides:
    """Live What-If atmospheric parameter overrides."""
    wind_speed_ms: float | None = None
    wind_to_deg: float | None = None
    temp_c: float | None = None
    humidity_pct: float | None = None
    moisture_offset_pct: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "wind_speed_ms": self.wind_speed_ms,
            "wind_to_deg": self.wind_to_deg,
            "temp_c": self.temp_c,
            "humidity_pct": self.humidity_pct,
            "moisture_offset_pct": self.moisture_offset_pct,
        }


SCENARIO_META: dict[str, dict[str, str]] = {
    "nominal": {
        "id": "nominal",
        "name": "Dataset Weather",
        "description": "Cleaned 10-min resampled meteorological series (24 h horizon).",
    },
    "wind_shift": {
        "id": "wind_shift",
        "name": "Wind-Shift Stress Test",
        "description": "From T+4h10m (step 25), wind veers +70°, strengthens ×1.5, humidity drops 15 pts.",
    },
    "heatwave": {
        "id": "heatwave",
        "name": "Extreme Heatwave",
        "description": "+8 °C ambient temperature, −15% relative humidity, ×1.25 wind speed throughout.",
    },
    "calm_humid": {
        "id": "calm_humid",
        "name": "Humid & Calm Window",
        "description": "×0.55 wind speed, +15% humidity, −4 °C temperature (favorable containment window).",
    },
}


class EnvironmentTimeline:
    """Manages meteorological time series and What-If scenario overrides."""

    def __init__(self, weather_path: Path | str | None = None) -> None:
        path = Path(weather_path) if weather_path else DATA_CLEAN_DIR / "weather.npz"
        if not path.exists():
            raise FileNotFoundError(f"Clean weather file not found: {path}")
        raw = np.load(path)
        self.base_series: dict[str, np.ndarray] = {
            "speed": np.asarray(raw["speed"], dtype=np.float32),
            "to_deg": np.asarray(raw["to_deg"], dtype=np.float32),
            "temp": np.asarray(raw["temp"], dtype=np.float32),
            "hum": np.asarray(raw["hum"], dtype=np.float32),
        }
        self.length = int(len(self.base_series["speed"]))

    def build_scenario(self, scenario_id: str = "nominal") -> dict[str, np.ndarray]:
        """Return a fresh weather dict for the chosen scenario."""
        w = {k: v.copy() for k, v in self.base_series.items()}
        if scenario_id == "wind_shift":
            w["to_deg"][25:] = (w["to_deg"][25:] + 70.0) % 360.0
            w["speed"][25:] = w["speed"][25:] * 1.5
            w["hum"][25:] = np.clip(w["hum"][25:] - 15.0, 5.0, 100.0)
        elif scenario_id == "heatwave":
            w["temp"] = w["temp"] + 8.0
            w["hum"] = np.clip(w["hum"] - 15.0, 5.0, 100.0)
            w["speed"] = w["speed"] * 1.25
        elif scenario_id == "calm_humid":
            w["speed"] = w["speed"] * 0.55
            w["hum"] = np.clip(w["hum"] + 15.0, 5.0, 100.0)
            w["temp"] = w["temp"] - 4.0
        elif scenario_id != "nominal":
            raise ValueError(f"Unknown scenario '{scenario_id}'. Valid: {list(SCENARIO_META)}")
        return w

    def get_weather(
        self,
        scenario_data: dict[str, np.ndarray],
        step: int,
        overrides: WeatherOverrides | None = None,
    ) -> WeatherPoint:
        """Fetch weather at `step`, applying any active What-If parameter overrides."""
        idx = int(np.clip(step, 0, min(self.length - 1, HORIZON_STEPS)))
        sp = float(scenario_data["speed"][idx])
        wd = float(scenario_data["to_deg"][idx])
        tc = float(scenario_data["temp"][idx])
        hm = float(scenario_data["hum"][idx])
        mo = 0.0
        if overrides is not None:
            if overrides.wind_speed_ms is not None:
                sp = float(np.clip(overrides.wind_speed_ms, 0.0, 35.0))
            if overrides.wind_to_deg is not None:
                wd = float(overrides.wind_to_deg % 360.0)
            if overrides.temp_c is not None:
                tc = float(np.clip(overrides.temp_c, 0.0, 55.0))
            if overrides.humidity_pct is not None:
                hm = float(np.clip(overrides.humidity_pct, 5.0, 100.0))
            mo = float(np.clip(overrides.moisture_offset_pct, -20.0, 25.0))
        return WeatherPoint(speed_ms=sp, to_deg=wd, temp_c=tc, humidity_pct=hm, moisture_offset_pct=mo)

    @staticmethod
    def list_scenarios() -> list[dict[str, str]]:
        return list(SCENARIO_META.values())

    @staticmethod
    def load_cleaning_report(path: Path | str | None = None) -> dict[str, Any]:
        p = Path(path) if path else DATA_CLEAN_DIR / "cleaning_report.json"
        if not p.exists():
            return {}
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
