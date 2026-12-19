"""MODEL 01 — Fire Ignition Risk Prediction AI.

Implements:
- Spatial-block CV (4-fold GroupKFold over 16x16 blocks) + temporal generalisation check
- Fair comparison of LogisticRegression baseline, RandomForest, HistGradientBoosting, and Heuristic
- Probability calibration assessment (Brier score + 5-bin reliability curve)
- Permutation feature importance + per-cell local sensitivity explainability
- Offline Joblib artifact persistence & 64x64 risk raster inference with uncertainty & data quality flags

Note on label provenance:
  Labelled historical ignitions in `data/clean/grid.npz` / `data/raw/history.csv` are synthetic
  demonstration labels. Real Nilgiris ignition labels are not yet available locally, so when
  inferring on `data/processed/nilgiris/grid.npz`, `data_quality` explicitly flags
  `real_env_synthetic_label_transfer` and uncertainty is elevated accordingly.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from backend.core.config import (
    DATA_CLEAN_DIR,
    GRID_SIZE,
    OUTPUTS_DIR,
    ROOT_DIR,
    STATE_UNBURNED,
)
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest
from backend.predictive.ignition_model import STATIC_FEATURES, _heuristic_score, categorize_risk

MODEL_DIR = OUTPUTS_DIR / "models"
MODEL_01_VERSION = "1.1.0"
DEFAULT_ARTIFACT_PATH = MODEL_DIR / "model_01_ignition.joblib"
DEFAULT_EVAL_PATH = MODEL_DIR / "model_01_evaluation.json"
DEFAULT_RISK_MAP_PATH = MODEL_DIR / "model_01_risk_map.json"


def _parse_year(date_str: str) -> int | None:
    s = date_str.strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).year
        except ValueError:
            continue
    return None


def prepare_ignition_dataset(
    grid_path: Path | str | None = None,
    history_csv: Path | str | None = None,
) -> dict[str, Any]:
    """Load and align 64x64 environmental features, spatial block groups, and ignition labels."""
    g_path = Path(grid_path) if grid_path else DATA_CLEAN_DIR / "grid.npz"
    h_path = Path(history_csv) if history_csv else ROOT_DIR / "data" / "raw" / "history.csv"
    if not g_path.exists():
        raise FileNotFoundError(f"Training grid not found: {g_path}")

    g = np.load(g_path)
    elev = np.asarray(g["elevation"], dtype=np.float32)
    gy, gx = np.gradient(elev, 100.0)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    veg_type = np.asarray(g["veg_type"], dtype=np.float32)
    veg_dens = np.asarray(g["veg_density"], dtype=np.float32)
    fuel_load = np.asarray(g["f_fuel_load"], dtype=np.float32) if "f_fuel_load" in g else np.zeros_like(elev)
    moisture = np.asarray(g["moisture"], dtype=np.float32)
    dist_road = np.asarray(g["f_dist_road"], dtype=np.float32) if "f_dist_road" in g else np.zeros_like(elev)

    X = np.stack(
        [
            elev.ravel(),
            slope.ravel(),
            veg_dens.ravel(),
            veg_type.ravel(),
            fuel_load.ravel(),
            moisture.ravel(),
            dist_road.ravel(),
        ],
        axis=1,
    ).astype(np.float32)

    y = (np.asarray(g["ignitions"]).ravel() > 0).astype(int)
    flam = veg_type.ravel() > 0
    yy, xx = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
    groups = ((yy // 16) * 4 + (xx // 16)).ravel()

    # Temporal split masks from history.csv (<= 2020 train vs > 2020 test) when available
    y_train_temp = np.zeros(GRID_SIZE * GRID_SIZE, dtype=int)
    y_test_temp = np.zeros(GRID_SIZE * GRID_SIZE, dtype=int)
    has_temporal_split = False
    if h_path.exists():
        with h_path.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                yr = _parse_year(row.get("date", ""))
                try:
                    cx = int(row["x"])
                    cy = int(row["y"])
                except (KeyError, ValueError):
                    continue
                if 0 <= cx < GRID_SIZE and 0 <= cy < GRID_SIZE and yr is not None:
                    idx = cy * GRID_SIZE + cx
                    if yr <= 2020:
                        y_train_temp[idx] = 1
                    else:
                        y_test_temp[idx] = 1
        has_temporal_split = int(y_train_temp[flam].sum()) >= 15 and int(y_test_temp[flam].sum()) >= 15

    return {
        "X": X,
        "y": y,
        "flammable": flam,
        "groups": groups,
        "slope": slope,
        "fuel_load": fuel_load,
        "moisture": moisture,
        "dist_road": dist_road,
        "has_temporal_split": has_temporal_split,
        "y_train_temp": y_train_temp,
        "y_test_temp": y_test_temp,
    }


def _eval_binary(y_true: np.ndarray, y_prob: np.ndarray) -> dict[str, Any]:
    thr = float(np.quantile(y_prob, 0.75))
    y_hat = (y_prob >= thr).astype(int)
    prob_true, prob_pred = calibration_curve(y_true, np.clip(y_prob, 0.0, 1.0), n_bins=5, strategy="quantile")
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, np.clip(y_prob, 0.0, 1.0))), 4),
        "threshold_q75": round(thr, 4),
        "precision": round(float(precision_score(y_true, y_hat, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_hat, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_hat, zero_division=0)), 4),
        "calibration_bins": [
            {"mean_pred": round(float(p), 4), "frac_pos": round(float(t), 4)}
            for p, t in zip(prob_pred, prob_true)
        ],
    }


def train_and_evaluate_model_01(
    grid_path: Path | str | None = None,
    history_csv: Path | str | None = None,
    artifact_path: Path | str | None = None,
    eval_path: Path | str | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Train, compare, calibrate, explain, and persist Model 01."""
    ds = prepare_ignition_dataset(grid_path=grid_path, history_csv=history_csv)
    X, y, flam, groups = ds["X"], ds["y"], ds["flammable"], ds["groups"]
    gkf = GroupKFold(n_splits=4)

    factories = {
        "logistic_regression": lambda: Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=seed)),
            ]
        ),
        "random_forest": lambda: RandomForestClassifier(
            n_estimators=180, max_depth=6, min_samples_leaf=8, random_state=seed, n_jobs=1
        ),
        "hist_gradient_boosting": lambda: HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=180, l2_regularization=1.0, random_state=seed
        ),
    }

    cv_results: dict[str, Any] = {}
    perm_importances: dict[str, np.ndarray] = {k: np.zeros(len(STATIC_FEATURES), dtype=np.float64) for k in factories}

    for name, factory in factories.items():
        yt_all: list[np.ndarray] = []
        yp_all: list[np.ndarray] = []
        for tr, te in gkf.split(X, y, groups):
            tr_f, te_f = tr[flam[tr]], te[flam[te]]
            clf = factory().fit(X[tr_f], y[tr_f])
            probs = clf.predict_proba(X[te_f])[:, 1]
            yt_all.append(y[te_f])
            yp_all.append(probs)
            imp = permutation_importance(clf, X[te_f], y[te_f], n_repeats=3, random_state=seed, scoring="average_precision")
            perm_importances[name] += imp.importances_mean / 4.0

        cv_results[name] = _eval_binary(np.concatenate(yt_all), np.concatenate(yp_all))

    # Heuristic baseline on exact same flammable cells
    slope_n = np.clip(ds["slope"] / 18.0, 0.0, 1.0)
    dry_n = np.clip(1.0 - ds["moisture"] / 35.0, 0.0, 1.0)
    fuel_n = np.clip(ds["fuel_load"], 0.0, 1.0)
    road_n = np.exp(-ds["dist_road"] / 900.0)
    heur = np.clip(0.32 * dry_n + 0.25 * fuel_n + 0.20 * slope_n + 0.23 * road_n, 0.0, 1.0).ravel()
    cv_results["heuristic_baseline"] = _eval_binary(y[flam], heur[flam])

    # Select best ML model strictly by PR-AUC (with ROC-AUC tiebreak)
    ml_names = list(factories.keys())
    best_name = max(ml_names, key=lambda n: (cv_results[n]["pr_auc"], cv_results[n]["roc_auc"]))

    # Fit final models on all flammable cells (best model + secondary RF/HGB for ensemble uncertainty)
    fitted = {name: factory().fit(X[flam], y[flam]) for name, factory in factories.items()}

    # Temporal generalisation check (train <= 2020, test > 2020)
    temporal_eval: dict[str, Any] = {"available": bool(ds["has_temporal_split"])}
    if ds["has_temporal_split"]:
        clf_t = factories[best_name]().fit(X[flam], ds["y_train_temp"][flam])
        probs_t = clf_t.predict_proba(X[flam])[:, 1]
        temporal_eval["train_period"] = "<=2020"
        temporal_eval["test_period"] = ">2020"
        temporal_eval["test_positives"] = int(ds["y_test_temp"][flam].sum())
        temporal_eval["metrics"] = _eval_binary(ds["y_test_temp"][flam], probs_t)

    feat_imp_sorted = sorted(
        (
            {"feature": f, "mean_pr_auc_drop": round(float(v), 5)}
            for f, v in zip(STATIC_FEATURES, perm_importances[best_name])
        ),
        key=lambda d: d["mean_pr_auc_drop"],
        reverse=True,
    )

    eval_report = {
        "model_id": "MODEL_01_FIRE_IGNITION_RISK",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "label_provenance": "synthetic-demo (data/clean/grid.npz & data/raw/history.csv)",
        "real_world_accuracy_claimed": False,
        "validation_scheme": "4-fold GroupKFold over 16x16 spatial blocks (prevents spatial leakage)",
        "selection_criterion": "PR-AUC (average precision) with ROC-AUC tiebreak",
        "selected_model": best_name,
        "samples_flammable": int(flam.sum()),
        "positives": int(y[flam].sum()),
        "base_rate": round(float(y[flam].mean()), 4),
        "model_comparison": cv_results,
        "temporal_generalisation": temporal_eval,
        "feature_importance": feat_imp_sorted,
        "limitations": [
            "Training labels originate from synthetic history.csv rather than verified Nilgiris ignition records.",
            "Rainfall and live Sentinel-2 NDVI/NDMI are unavailable in the offline bundle; fuel moisture & vegetation density act as proxies.",
            "Risk scores represent relative ignition likelihood, not confirmed fires.",
        ],
    }

    art_p = Path(artifact_path) if artifact_path else DEFAULT_ARTIFACT_PATH
    ev_p = Path(eval_path) if eval_path else DEFAULT_EVAL_PATH
    art_p.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "selected_model_name": best_name,
            "selected_model": fitted[best_name],
            "ensemble_models": {"random_forest": fitted["random_forest"], "hist_gradient_boosting": fitted["hist_gradient_boosting"]},
            "features": STATIC_FEATURES,
            "feature_medians": np.median(X[flam], axis=0).astype(np.float32),
            "evaluation": eval_report,
        },
        art_p,
    )
    ev_p.write_text(json.dumps(eval_report, indent=2), encoding="utf-8")
    return eval_report


class Model01IgnitionService:
    """Offline inference service for Model 01 (64x64 ignition risk raster + local explanations)."""

    def __init__(self, artifact_path: Path | str | None = None) -> None:
        self.artifact_path = Path(artifact_path) if artifact_path else DEFAULT_ARTIFACT_PATH
        self.model_version = MODEL_01_VERSION
        self.artifact_loaded = False
        if not self.artifact_path.exists():
            train_and_evaluate_model_01(artifact_path=self.artifact_path)
        self.bundle: dict[str, Any] = joblib.load(self.artifact_path)
        required_keys = {"selected_model_name", "selected_model", "ensemble_models", "feature_medians", "evaluation"}
        if not required_keys.issubset(self.bundle.keys()):
            raise ValueError(f"Invalid Model 01 artefact schema in {self.artifact_path}")
        self.model_name: str = self.bundle["selected_model_name"]
        self.model = self.bundle["selected_model"]
        self.ensemble = self.bundle["ensemble_models"]
        self.medians: np.ndarray = np.asarray(self.bundle["feature_medians"], dtype=np.float32)
        self.evaluation: dict[str, Any] = self.bundle["evaluation"]
        self.artifact_loaded = True

    def predict_raster(
        self,
        forest: VirtualForest,
        wx: WeatherPoint,
        is_real_nilgiris: bool = True,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        if forest.elevation.shape != (GRID_SIZE, GRID_SIZE):
            raise ValueError(f"Expected {(GRID_SIZE, GRID_SIZE)} elevation grid, got {forest.elevation.shape}")
        if not all(np.isfinite([wx.temp_c, wx.humidity_pct, wx.speed_ms, wx.to_deg])):
            raise ValueError("WeatherPoint inputs must all be finite numeric values")
        if wx.humidity_pct < 0.0 or wx.humidity_pct > 100.0 or wx.speed_ms < 0.0:
            raise ValueError("WeatherPoint inputs out of physical bounds")

        X = np.stack(
            [
                forest.elevation.ravel(),
                forest.slope.ravel(),
                forest.vegetation_density.ravel(),
                forest.veg_type.astype(np.float32).ravel(),
                forest.base_fuel.ravel(),
                forest.moisture.ravel(),
                forest.dist_road_m.ravel(),
            ],
            axis=1,
        ).astype(np.float32)

        non_finite_mask = ~np.isfinite(X)
        sanitized_count = int(non_finite_mask.sum())
        if sanitized_count > 0:
            for col_i in range(X.shape[1]):
                bad = ~np.isfinite(X[:, col_i])
                if bad.any():
                    X[bad, col_i] = self.medians[col_i]

        ml_prob = self.model.predict_proba(X)[:, 1].reshape(GRID_SIZE, GRID_SIZE).astype(np.float32)
        rf_p = self.ensemble["random_forest"].predict_proba(X)[:, 1].reshape(GRID_SIZE, GRID_SIZE).astype(np.float32)
        hg_p = self.ensemble["hist_gradient_boosting"].predict_proba(X)[:, 1].reshape(GRID_SIZE, GRID_SIZE).astype(np.float32)
        epistemic_std = np.abs(rf_p - hg_p) * 0.5

        # Weather modulation (keeps prediction reactive to live Temperature, RH, Wind)
        heur = _heuristic_score(forest, wx)
        heur = np.where(np.isfinite(heur), heur, ml_prob).astype(np.float32)
        temp_mod = float(np.clip(1.0 + 0.015 * (wx.temp_c - 25.0), 0.75, 1.30))
        hum_mod = float(np.clip(1.0 + 0.008 * (40.0 - wx.humidity_pct), 0.70, 1.30))
        wind_mod = np.nan_to_num(np.clip(1.0 + 0.018 * (wx.speed_ms * forest.wind_exposure - 4.0), 0.85, 1.25), nan=1.0)

        unburned = forest.fire_state == STATE_UNBURNED
        eligible = forest.flammable & unburned
        blended = np.clip((0.68 * ml_prob + 0.32 * heur) * temp_mod * hum_mod * wind_mod, 0.0, 1.0)
        blended = np.nan_to_num(blended, nan=0.0)
        risk_grid = np.where(eligible, blended, 0.0).astype(np.float32)

        data_quality = "real_env_synthetic_label_transfer" if is_real_nilgiris else "synthetic_demo_env_and_labels"
        base_uncert = 0.25 if is_real_nilgiris else 0.08
        uncert_grid = np.clip(base_uncert + epistemic_std, 0.0, 1.0).astype(np.float32)
        ts = datetime.now(timezone.utc).isoformat()

        # Local perturbation explanations for top 5 highest-risk cells
        flat_idx = np.argsort(risk_grid.ravel())[::-1][:5]
        top_cells: list[dict[str, Any]] = []
        for idx in flat_idx:
            y_c, x_c = divmod(int(idx), GRID_SIZE)
            if risk_grid[y_c, x_c] <= 0.0:
                continue
            row_x = X[idx : idx + 1].copy()
            base_p = float(self.model.predict_proba(row_x)[0, 1])
            contribs: list[dict[str, Any]] = []
            for f_i, f_name in enumerate(STATIC_FEATURES):
                pert = row_x.copy()
                pert[0, f_i] = self.medians[f_i]
                delta = base_p - float(self.model.predict_proba(pert)[0, 1])
                contribs.append({"feature": f_name, "contribution": round(delta, 4)})
            contribs.sort(key=lambda d: abs(d["contribution"]), reverse=True)
            top_cells.append({
                "row": y_c,
                "col": x_c,
                "risk_score": round(float(risk_grid[y_c, x_c]), 4),
                "risk_category": categorize_risk(float(risk_grid[y_c, x_c])),
                "uncertainty": round(float(uncert_grid[y_c, x_c]), 4),
                "top_factors": contribs[:3],
            })

        cats = np.empty((GRID_SIZE, GRID_SIZE), dtype=object)
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                cats[r, c] = categorize_risk(float(risk_grid[r, c]), excluded=not bool(eligible[r, c]))

        result = {
            "model_id": "MODEL_01_FIRE_IGNITION_RISK",
            "model_version": self.model_version,
            "artifact_loaded": self.artifact_loaded,
            "sanitized_feature_count": sanitized_count,
            "selected_model": self.model_name,
            "is_prediction": True,
            "prediction_timestamp": ts,
            "data_quality": data_quality,
            "grid_shape": [GRID_SIZE, GRID_SIZE],
            "thresholds": {"low": "<0.25", "moderate": "0.25-0.49", "high": "0.50-0.74", "critical": ">=0.75"},
            "risk_scores": np.round(risk_grid, 4).tolist(),
            "risk_categories": cats.tolist(),
            "uncertainty_grid": np.round(uncert_grid, 4).tolist(),
            "top_high_risk_cells": top_cells,
            "feature_importance": self.evaluation["feature_importance"],
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result
