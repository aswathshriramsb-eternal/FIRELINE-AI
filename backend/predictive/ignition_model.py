"""Module 1: Ignition Risk Prediction (spatial-block CV ML + transparent heuristic baseline).

Strictly separate from the fire propagation engine.
- Uses elevation, slope, vegetation_density, vegetation_type, fuel_load, moisture,
  temperature, humidity, wind_speed, wind_exposure (+ dist_road_m when available).
- Excludes non-flammable, burning, burned, and firebreak cells from new ignition predictions.
- Never fabricates accuracy metrics: evaluates with 4-fold GroupKFold over 16x16 spatial blocks.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold

from backend.core.config import DATA_CLEAN_DIR, GRID_SIZE, STATE_UNBURNED
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest

STATIC_FEATURES = [
    "elevation",
    "slope",
    "vegetation_density",
    "vegetation_type",
    "fuel_load",
    "moisture",
    "dist_road_m",
]

DYNAMIC_FEATURES = ["temperature", "humidity", "wind_speed", "wind_exposure"]


def categorize_risk(score: float, excluded: bool = False) -> str:
    if excluded:
        return "excluded"
    if score >= 0.75:
        return "critical"
    if score >= 0.50:
        return "high"
    if score >= 0.25:
        return "moderate"
    return "low"


def _heuristic_score(
    forest: VirtualForest,
    wx: WeatherPoint,
) -> np.ndarray:
    """Transparent physics-inspired baseline ignition risk scorer [0..1]."""
    slope_n = np.clip(forest.slope / 18.0, 0.0, 1.0)
    fuel_n = np.clip(forest.fuel_availability, 0.0, 1.0)
    dry_n = np.clip(1.0 - forest.moisture / 35.0, 0.0, 1.0)
    temp_n = np.clip((wx.temp_c - 15.0) / 28.0, 0.0, 1.0)
    hum_n = np.clip(1.0 - wx.humidity_pct / 90.0, 0.0, 1.0)
    wind_n = np.clip((wx.speed_ms * forest.wind_exposure) / 18.0, 0.0, 1.0)
    road_n = np.exp(-forest.dist_road_m / 900.0)
    raw = (
        0.24 * dry_n
        + 0.20 * fuel_n
        + 0.14 * slope_n
        + 0.14 * road_n
        + 0.10 * wind_n
        + 0.09 * temp_n
        + 0.09 * hum_n
    )
    return np.clip(raw, 0.0, 1.0).astype(np.float32)


class IgnitionRiskPredictor:
    """Trains/evaluates ML ignition models using spatial-block CV and scores live cells."""

    def __init__(self, grid_path: Path | str | None = None, seed: int = 0) -> None:
        self.seed = int(seed)
        g_path = Path(grid_path) if grid_path else DATA_CLEAN_DIR / "grid.npz"
        self.has_training_data = False
        self.model_hgb: HistGradientBoostingClassifier | None = None
        self.model_rf: RandomForestClassifier | None = None
        self.active_model_name = "Heuristic baseline (no labelled history found)"
        self.cv_report: dict[str, Any] = {}
        self.static_base_prob = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

        if g_path.exists():
            self._fit_from_grid_npz(g_path)

    def _build_static_X(
        self,
        elev: np.ndarray,
        slope: np.ndarray,
        veg_dens: np.ndarray,
        veg_type: np.ndarray,
        fuel_load: np.ndarray,
        moisture: np.ndarray,
        dist_road: np.ndarray,
    ) -> np.ndarray:
        return np.stack(
            [
                elev.ravel(),
                slope.ravel(),
                veg_dens.ravel(),
                veg_type.astype(np.float32).ravel(),
                fuel_load.ravel(),
                moisture.ravel(),
                dist_road.ravel(),
            ],
            axis=1,
        ).astype(np.float32)

    def _fit_from_grid_npz(self, g_path: Path) -> None:
        g = np.load(g_path)
        if "ignitions" not in g:
            return
        y = (g["ignitions"].ravel() > 0).astype(int)
        flam = g["veg_type"].ravel() > 0
        if int(y[flam].sum()) < 20:
            return

        self.has_training_data = True
        elev = g["elevation"]
        gy, gx = np.gradient(elev, 100.0)
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        veg_type = g["veg_type"]
        veg_dens = g["veg_density"]
        fuel_load = g["f_fuel_load"] if "f_fuel_load" in g else np.zeros_like(elev)
        moisture = g["moisture"]
        dist_road = g["f_dist_road"] if "f_dist_road" in g else np.zeros_like(elev)

        X = self._build_static_X(elev, slope, veg_dens, veg_type, fuel_load, moisture, dist_road)

        # 4-fold spatial-block GroupKFold (16x16 blocks -> eliminates spatial leakage)
        yy, xx = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
        groups = ((yy // 16) * 4 + (xx // 16)).ravel()
        gkf = GroupKFold(n_splits=4)

        models = {
            "hist_gradient_boosting": lambda: HistGradientBoostingClassifier(
                max_depth=3, learning_rate=0.05, max_iter=180, l2_regularization=1.0, random_state=self.seed
            ),
            "random_forest": lambda: RandomForestClassifier(
                n_estimators=160, max_depth=6, min_samples_leaf=8, random_state=self.seed, n_jobs=1
            ),
        }

        metrics: dict[str, Any] = {}
        imp_acc = np.zeros(len(STATIC_FEATURES), dtype=np.float64)
        base_rate = float(y[flam].mean())

        for name, factory in models.items():
            y_true_all: list[np.ndarray] = []
            y_prob_all: list[np.ndarray] = []
            for tr, te in gkf.split(X, y, groups):
                tr_f, te_f = tr[flam[tr]], te[flam[te]]
                clf = factory().fit(X[tr_f], y[tr_f])
                probs = clf.predict_proba(X[te_f])[:, 1]
                y_true_all.append(y[te_f])
                y_prob_all.append(probs)
                if name == "hist_gradient_boosting":
                    imp = permutation_importance(
                        clf, X[te_f], y[te_f], n_repeats=3, random_state=self.seed, scoring="roc_auc"
                    )
                    imp_acc += imp.importances_mean

            yt = np.concatenate(y_true_all)
            yp = np.concatenate(y_prob_all)
            # Use top-25% percentile threshold for balanced operational precision/recall reporting
            thr = float(np.quantile(yp, 0.75))
            yhat = (yp >= thr).astype(int)
            metrics[name] = {
                "roc_auc": round(float(roc_auc_score(yt, yp)), 3),
                "pr_auc": round(float(average_precision_score(yt, yp)), 3),
                "brier": round(float(brier_score_loss(yt, yp)), 4),
                "threshold_q75": round(thr, 3),
                "precision": round(float(precision_score(yt, yhat, zero_division=0)), 3),
                "recall": round(float(recall_score(yt, yhat, zero_division=0)), 3),
                "f1": round(float(f1_score(yt, yhat, zero_division=0)), 3),
            }

        # Also evaluate transparent heuristic baseline on the exact same spatial folds
        slope_n = np.clip(slope / 18.0, 0.0, 1.0)
        dry_n = np.clip(1.0 - moisture / 35.0, 0.0, 1.0)
        fuel_n = np.clip(fuel_load, 0.0, 1.0)
        road_n = np.exp(-dist_road / 900.0)
        heur_raw = np.clip(0.32 * dry_n + 0.25 * fuel_n + 0.20 * slope_n + 0.23 * road_n, 0.0, 1.0).ravel()
        yt_h = y[flam]
        yp_h = heur_raw[flam]
        thr_h = float(np.quantile(yp_h, 0.75))
        yhat_h = (yp_h >= thr_h).astype(int)
        metrics["heuristic_baseline"] = {
            "roc_auc": round(float(roc_auc_score(yt_h, yp_h)), 3),
            "pr_auc": round(float(average_precision_score(yt_h, yp_h)), 3),
            "brier": round(float(brier_score_loss(yt_h, yp_h)), 4),
            "threshold_q75": round(thr_h, 3),
            "precision": round(float(precision_score(yt_h, yhat_h, zero_division=0)), 3),
            "recall": round(float(recall_score(yt_h, yhat_h, zero_division=0)), 3),
            "f1": round(float(f1_score(yt_h, yhat_h, zero_division=0)), 3),
        }

        # Fit final models on all flammable cells for live scoring
        self.model_hgb = models["hist_gradient_boosting"]().fit(X[flam], y[flam])
        self.model_rf = models["random_forest"]().fit(X[flam], y[flam])
        # Pick best ROC-AUC model as active primary scorer (transparently logged)
        if metrics["random_forest"]["roc_auc"] > metrics["hist_gradient_boosting"]["roc_auc"]:
            self.active_model_name = "RandomForestClassifier (4-fold spatial-block CV)"
            probs_all = self.model_rf.predict_proba(X)[:, 1]
        else:
            self.active_model_name = "HistGradientBoostingClassifier (4-fold spatial-block CV)"
            probs_all = self.model_hgb.predict_proba(X)[:, 1]

        self.static_base_prob = np.where(flam, probs_all, 0.0).reshape(GRID_SIZE, GRID_SIZE).astype(np.float32)

        self.cv_report = {
            "validation_scheme": "4-fold GroupKFold over 16x16-cell spatial blocks (no spatial leakage)",
            "data_source": "synthetic-demo (data/raw/history.csv)",
            "ml_training_status": "trained",
            "active_model": self.active_model_name,
            "samples_flammable": int(flam.sum()),
            "positives": int(y[flam].sum()),
            "base_rate": round(base_rate, 3),
            "static_features": STATIC_FEATURES,
            "dynamic_weather_adjusters": DYNAMIC_FEATURES,
            "models": metrics,
            "feature_importance_hgb": {
                f: round(float(v), 4)
                for f, v in sorted(zip(STATIC_FEATURES, imp_acc / 4.0), key=lambda kv: -kv[1])
            },
            "limitations": [
                "Historical ignition labels in data/raw/history.csv are synthetic stand-in records.",
                "Weather conditions are not attached to historical ignition records, so temp/humidity/wind modulate the live relative risk score transparently rather than being fit from historical weather.",
                "Threshold q75 reports top-quartile alert performance; tune threshold to operational false-alarm tolerance.",
            ],
        }

    def predict(
        self,
        forest: VirtualForest,
        wx: WeatherPoint,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return (risk_score_64x64 [0..1], excluded_mask_64x64).

        Excludes non-flammable, burning, burned, and cleared firebreak cells.
        """
        eligible = (forest.fire_state == STATE_UNBURNED) & forest.flammable
        excluded = ~eligible

        if self.has_training_data and (self.model_hgb is not None or self.model_rf is not None):
            # Normalize spatial ML ignition probability to [0..1] relative risk
            p_max = float(self.static_base_prob.max()) or 1.0
            ml_rel = np.clip(self.static_base_prob / p_max, 0.0, 1.0)
            # Modulate transparently by live weather (moisture, temperature, humidity, wind exposure)
            temp_mod = float(np.clip(1.0 + 0.015 * (wx.temp_c - 25.0), 0.75, 1.35))
            hum_mod = float(np.clip(1.0 + 0.008 * (40.0 - wx.humidity_pct), 0.65, 1.35))
            wind_mod = np.clip(0.85 + 0.025 * wx.speed_ms * forest.wind_exposure, 0.85, 1.45)
            moist_mod = np.clip(1.0 - forest.moisture / 45.0, 0.15, 1.0)
            raw = ml_rel * 0.68 + 0.32 * (moist_mod * 0.55 + np.clip(forest.fuel_availability, 0, 1) * 0.45)
            score = np.clip(raw * temp_mod * hum_mod * (0.75 + 0.25 * wind_mod), 0.0, 1.0)
        else:
            score = _heuristic_score(forest, wx)

        score = np.where(eligible, score, 0.0).astype(np.float32)
        return score, excluded

    def explain_cell(self, forest: VirtualForest, wx: WeatherPoint, score: float, y: int, x: int) -> dict[str, Any]:
        """Generate a human-readable explanation for a cell's ignition risk classification."""
        fs = int(forest.fire_state[y, x])
        if not forest.flammable[y, x]:
            return {"category": "excluded", "reason": "Non-flammable terrain (water, barren rock, or cleared substrate)."}
        if fs == 1:
            return {"category": "excluded", "reason": "Currently burning — excluded from new ignition prediction."}
        if fs == 2:
            return {"category": "excluded", "reason": "Already burned — excluded from new ignition prediction."}
        if fs == 3:
            return {"category": "excluded", "reason": "Cleared firebreak — excluded from new ignition prediction."}

        drivers: list[str] = []
        if forest.moisture[y, x] < 14.0:
            drivers.append(f"very dry fuel ({forest.moisture[y, x]:.1f}% moisture)")
        elif forest.moisture[y, x] < 20.0:
            drivers.append(f"moderate dryness ({forest.moisture[y, x]:.1f}%)")
        if forest.fuel_availability[y, x] >= 0.65:
            drivers.append(f"high fuel load ({forest.fuel_availability[y, x]:.2f})")
        if forest.slope[y, x] >= 10.0:
            drivers.append(f"steep slope ({forest.slope[y, x]:.1f}°)")
        if forest.dist_road_m[y, x] <= 500.0:
            drivers.append(f"near road corridor ({forest.dist_road_m[y, x]:.0f} m)")
        if forest.wind_exposure[y, x] >= 1.1:
            drivers.append(f"exposed ridge/aspect ({forest.wind_exposure[y, x]:.2f}× wind)")
        if wx.temp_c >= 33.0:
            drivers.append(f"high ambient heat ({wx.temp_c:.1f}°C)")
        if wx.humidity_pct <= 35.0:
            drivers.append(f"low humidity ({wx.humidity_pct:.0f}% RH)")

        cat = categorize_risk(score, excluded=False)
        if not drivers:
            reason = f"{cat.title()} relative risk — moist/low-fuel sheltered conditions."
        else:
            reason = f"{cat.title()} risk driven by " + ", ".join(drivers[:3]) + "."
        return {"category": cat, "reason": reason, "drivers": drivers}
