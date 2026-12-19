"""Baseline vs optimised on IDENTICAL initial conditions (same seeds, ignitions, weather). Writes outputs/results.* and viewer data."""
import json, os, sys, numpy as np
from scipy import stats
from config import N, CLEAN, OUT, T_MAX
from simulator import Env
from strategies import run_episode, FLEET, BASE

g = dict(np.load(f"{CLEAN}/grid.npz")); W = dict(np.load(f"{CLEAN}/weather.npz")); R = dict(np.load(f"{CLEAN}/risk_maps.npz"))
ENV = Env(g); VULN = R["vulnerability"]; IGN = R["ignition_prob"]

def stress(w):
    """Adaptability test: from t=25 the wind veers +70 deg, speeds up x1.5 and humidity drops 15 points (unforecast)."""
    w = {k: v.copy() for k, v in w.items()}; w["to_deg"][25:] = (w["to_deg"][25:] + 70) % 360; w["speed"][25:] *= 1.5; w["hum"][25:] -= 15; return w
SCEN = dict(nominal=W, stress=stress(W))

def ignitions(seed, n=3):
    rng = np.random.default_rng(1000 + seed); p = (IGN * ENV.flam).ravel(); p = p / p.sum(); cells = []
    while len(cells) < n:
        c = divmod(int(rng.choice(N * N, p=p)), N)
        if all(np.hypot(c[0] - a, c[1] - b) > 14 for a, b in cells): cells.append(c)
    return cells

def job(a):
    sc, strat, seed = a; return run_episode(ENV, SCEN[sc], ignitions(seed), strat, seed, VULN)

def summarise(rows):
    keys = ["burned_ha", "contain_steps", "charges_used", "travel_km", "assets_burned"]; out = {}
    for k in keys:
        b = np.array([r[0][k] for r in rows], float); o = np.array([r[1][k] for r in rows], float); d = b - o
        se = d.std(ddof=1) / np.sqrt(len(d)); ci = stats.t.interval(.95, len(d) - 1, d.mean(), se) if se > 0 else (d.mean(), d.mean())
        try: pv = float(stats.wilcoxon(b, o).pvalue)
        except ValueError: pv = 1.0
        out[k] = dict(baseline=round(b.mean(), 2), baseline_sd=round(b.std(ddof=1), 2), optimised=round(o.mean(), 2), optimised_sd=round(o.std(ddof=1), 2),
                      improvement_pct=round(100 * d.mean() / b.mean(), 1) if b.mean() else 0.0, diff_ci95=[round(ci[0], 2), round(ci[1], 2)], wilcoxon_p=round(pv, 4))
    out["containment_rate"] = dict(baseline=round(float(np.mean([r[0]["contained"] for r in rows])), 2), optimised=round(float(np.mean([r[1]["contained"] for r in rows])), 2))
    out["win_rate_burned"] = round(float(np.mean([r[1]["burned_ha"] < r[0]["burned_ha"] for r in rows])), 2); return out

def main(n=int(os.environ.get("SEEDS", 20))):
    os.makedirs(OUT, exist_ok=True); res = {}; viz = {}
    for sc in SCEN:
        rows = [(job((sc, "baseline", s)), job((sc, "optimised", s))) for s in range(n)]
        ab = [job((sc, "assign", s)) for s in range(n)]
        res[sc] = summarise(rows); res[sc]["ablation_assign_only"] = dict(burned_ha=round(float(np.mean([a["burned_ha"] for a in ab])), 1), contain_steps=round(float(np.mean([a["contain_steps"] for a in ab])), 1), containment_rate=round(float(np.mean([a["contained"] for a in ab])), 2)); res[sc]["seeds"] = n; res[sc]["per_seed"] = [dict(seed=s, baseline=b, optimised=o) for s, (b, o) in enumerate(rows)]
        d = [b["burned_ha"] - o["burned_ha"] for b, o in rows]; demo = int(np.argsort(d)[len(d) // 2])    # median-improvement seed for the viewer
        viz[sc] = dict(seed=demo, ignitions=ignitions(demo), wind=[[round(float(a), 1), round(float(b), 0)] for a, b in zip(SCEN[sc]["speed"], SCEN[sc]["to_deg"])])
        for st in ("baseline", "optimised"):
            m, fr, uf, hist = run_episode(ENV, SCEN[sc], ignitions(demo), st, demo, VULN, record=True); viz[sc][st] = dict(frames=fr, units=uf, burned=hist, metrics=m)
        print(sc, json.dumps({k: v for k, v in res[sc].items() if k != "per_seed"}))
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1, default=float)
    md = ["| Scenario | Metric | Baseline (mean±sd) | Optimised (mean±sd) | Improvement | 95% CI of diff | p (Wilcoxon) |", "|---|---|---|---|---|---|---|"]
    lab = dict(burned_ha="Burned area (ha)", contain_steps="Containment (10-min steps)", charges_used="Suppression charges used", travel_km="Unit travel (km)", assets_burned="Asset cells burned")
    for sc in res:
        for k, l in lab.items():
            r = res[sc][k]; md.append(f"| {sc} | {l} | {r['baseline']}±{r['baseline_sd']} | {r['optimised']}±{r['optimised_sd']} | {r['improvement_pct']}% | [{r['diff_ci95'][0]:.1f}, {r['diff_ci95'][1]:.1f}] | {r['wilcoxon_p']} |")
        a = res[sc]["ablation_assign_only"]; md.append(f"| {sc} | Ablation: de-conflicted greedy only (burned ha / steps / contained) | {a['burned_ha']} / {a['contain_steps']} / {a['containment_rate']} | | | | |")
        md.append(f"| {sc} | Containment rate / win rate | {res[sc]['containment_rate']['baseline']} | {res[sc]['containment_rate']['optimised']} | wins {res[sc]['win_rate_burned']} | | |")
    open(f"{OUT}/results.md", "w").write("\n".join(md) + "\n")
    cm = dict(n=N, elev=np.round(g["elevation"]).astype(int).ravel().tolist(), veg=g["veg_type"].ravel().tolist(), asset=g["asset"].ravel().tolist(),
              ign=np.round(IGN / IGN.max() * 255).astype(int).ravel().tolist(), vuln=np.round(VULN * 255).astype(int).ravel().tolist(),
              fleet=FLEET, base=list(BASE), scen=viz, summary={k: {kk: vv for kk, vv in v.items() if kk != "per_seed"} for k, v in res.items()})
    open(f"{OUT}/viz_data.js", "w").write("window.FIRELINE=" + json.dumps(cm, default=float) + ";"); print("\n".join(md))

if __name__ == "__main__": main()
