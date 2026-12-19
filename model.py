"""Predictive intelligence: (1) ignition-probability model validated with SPATIAL-BLOCK CV,
(2) propagation/vulnerability map from Monte-Carlo runs of the physics simulator (no suppression)."""
import json, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupKFold
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from config import N, CLEAN
from simulator import Env, Sim

def run(mc_runs=40, seed=0):
    g = dict(np.load(f"{CLEAN}/grid.npz")); w = dict(np.load(f"{CLEAN}/weather.npz"))
    names = [k[2:] for k in g if k.startswith("f_")]; X = np.stack([g["f_" + n].ravel() for n in names], 1)
    y = (g["ignitions"].ravel() > 0).astype(int); flam = g["veg_type"].ravel() > 0
    yy, xx = np.mgrid[0:N, 0:N]; grp = ((yy // 16) * 4 + xx // 16).ravel()       # 16 spatial blocks -> no spatial leakage
    mk = dict(hgb=lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, max_iter=200, l2_regularization=1., random_state=seed),
              logreg=lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)))
    rep = {"cv": "GroupKFold(4) over 16x16-cell spatial blocks", "positives": int(y[flam].sum()), "cells": int(flam.sum())}; imp = np.zeros(len(names))
    for nm, f in mk.items():
        auc, ap, br = [], [], []
        for tr, te in GroupKFold(4).split(X, y, grp):
            tr, te = tr[flam[tr]], te[flam[te]]; m = f().fit(X[tr], y[tr]); p = m.predict_proba(X[te])[:, 1]
            auc.append(roc_auc_score(y[te], p)); ap.append(average_precision_score(y[te], p)); br.append(brier_score_loss(y[te], p))
            if nm == "hgb": imp += permutation_importance(m, X[te], y[te], n_repeats=3, random_state=seed, scoring="roc_auc").importances_mean
        rep[nm] = dict(roc_auc=round(float(np.mean(auc)), 3), pr_auc=round(float(np.mean(ap)), 3), brier=round(float(np.mean(br)), 4))
    rep["base_rate_pr_auc"] = round(float(y[flam].mean()), 3)
    rep["feature_importance"] = {n: round(float(v), 4) for n, v in sorted(zip(names, imp / 4), key=lambda t: -t[1])}
    m = mk["hgb"]().fit(X[flam], y[flam]); ign = np.where(flam, m.predict_proba(X)[:, 1], 0).reshape(N, N)
    # propagation / vulnerability: how often each cell burns when ignitions ~ ignition_prob
    env = Env(g); rng = np.random.default_rng(seed); pr = (ign / ign.sum()).ravel(); freq = np.zeros((N, N))
    for k in range(mc_runs):
        cells = [divmod(int(i), N) for i in rng.choice(N * N, 2, p=pr)]; s = Sim(env, seed + k); s.ignite(cells)
        for t in range(144): s.step((w["speed"][t], w["to_deg"][t], w["temp"][t], w["hum"][t]))
        freq += (s.state > 0)
    vuln = freq / mc_runs; vuln = vuln / max(vuln.max(), 1e-9)
    np.savez(f"{CLEAN}/risk_maps.npz", ignition_prob=ign, vulnerability=vuln)
    json.dump(rep, open(f"{CLEAN}/model_report.json", "w"), indent=2); print(json.dumps(rep, indent=1)); return rep

if __name__ == "__main__": run()
