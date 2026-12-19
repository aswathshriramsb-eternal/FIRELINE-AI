"""Creates deliberately MESSY synthetic raw data (csv + json) shaped like the Fireline spec.
Replace data/raw/* with the official files and adapt column names in pipeline.py."""
import json, os, numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter, distance_transform_edt
from config import N, RAW

def field(rng, s):
    a = gaussian_filter(rng.normal(size=(N, N)), s, mode="reflect")
    return (a - a.min()) / (a.max() - a.min())

def main(seed=42):
    rng = np.random.default_rng(seed); os.makedirs(RAW, exist_ok=True)
    elev = 650 + 420 * field(rng, 9) + 90 * field(rng, 3)
    v = field(rng, 5); veg = np.select([v < .22, v < .48, v < .78], [1, 2, 3], 4)
    dens = 0.3 + 0.7 * field(rng, 4); moist = 6 + 22 * field(rng, 6)
    veg[elev < np.percentile(elev, 6)] = 0; veg[elev > np.percentile(elev, 98)] = 0
    asset = np.zeros((N, N), int)
    for cy, cx in [(14, 48), (46, 40), (30, 14)]:
        veg[cy-1:cy+2, cx-1:cx+2] = 5; asset[cy-1:cy+2, cx-1:cx+2] = 1
    road = np.zeros((N, N), bool)
    for x in range(N): road[int(32 + 10 * np.sin(x / 10)), x] = True
    droad = distance_transform_edt(~road) * 100
    gy, gx = np.gradient(elev, 100); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    # --- history (ground truth ignition process) ---
    logit = -3.6 + 3.0 * ((40 - moist) / 40 - .6) + .9 * (veg == 1) + .5 * (veg == 2) + 1.6 * np.exp(-droad / 700) + .04 * slope
    p = np.where(veg > 0, 1 / (1 + np.exp(-logit)), 0)
    cnt = rng.poisson(p * 2.5); ev = []
    for y, x in zip(*np.nonzero(cnt)):
        for _ in range(cnt[y, x]):
            d = pd.Timestamp("2015-01-01") + pd.Timedelta(days=int(rng.integers(0, 3650)))
            ev.append(dict(date=d.strftime(rng.choice(["%Y-%m-%d", "%d/%m/%Y"])), x=x, y=y, cause=rng.choice(["lightning", "human", "unknown"])))
    h = pd.DataFrame(ev)
    h = pd.concat([h, h.sample(frac=.03, random_state=1)])                      # duplicates
    bad = h.sample(frac=.02, random_state=2).copy(); bad["x"] = bad["x"] + 70   # out-of-grid records
    pd.concat([h, bad]).sample(frac=1, random_state=3).to_csv(f"{RAW}/history.csv", index=False)
    # --- terrain.csv (elevation / moisture / road distance) ---
    yy, xx = np.mgrid[0:N, 0:N]
    t = pd.DataFrame(dict(x=xx.ravel(), y=yy.ravel(), elevation=elev.ravel(), elev_unit="m",
                          moisture=moist.ravel(), dist_road_m=droad.ravel()))
    ft = rng.random(len(t)) < .15; t.loc[ft, "elevation"] *= 3.28084; t.loc[ft, "elev_unit"] = "ft"
    fr = rng.random(len(t)) < .2; t.loc[fr, "moisture"] /= 100                  # fraction vs percent
    for c, f in [("elevation", .04), ("moisture", .05), ("dist_road_m", .02)]:
        t.loc[rng.random(len(t)) < f, c] = np.nan
    t.loc[rng.random(len(t)) < .005, "elevation"] = -9999
    t.loc[rng.random(len(t)) < .005, "moisture"] = 250
    near = t.sample(frac=.015, random_state=5).copy(); near["elevation"] *= 1.01
    t = pd.concat([t, t.sample(frac=.03, random_state=4), near]).sample(frac=1, random_state=6)
    t.to_csv(f"{RAW}/terrain.csv", index=False)
    # --- vegetation.json (different format) ---
    vj = [dict(x=int(x), y=int(y), type=None if rng.random() < .02 else int(veg[y, x]),
               density=None if rng.random() < .03 else round(float(dens[y, x]), 3), asset=int(asset[y, x]))
          for y in range(N) for x in range(N)]
    vj += vj[:60]; json.dump(vj, open(f"{RAW}/vegetation.json", "w"))
    # --- weather.csv: 30-min irregular, mixed units, gaps, duplicates ---
    ts = pd.date_range("2026-07-14 12:00", periods=54, freq="30min"); h_ = np.arange(54) / 2
    spd = 5 + 1.5 * np.sin(h_ / 3) + 4 * np.clip((h_ - 5) / 2, 0, 1)             # m/s, ramps at t=5h
    dfr = 225 + 75 * np.clip((h_ - 5) / 2, 0, 1)                                  # wind FROM: SW -> NW
    tc = 31 + 4 * np.sin(h_ / 5); hum = 38 + 6 * np.sin(h_ / 6) + 8 * (h_ > 14)
    w = pd.DataFrame(dict(timestamp=ts, wind_speed=spd, wind_unit="ms", wind_dir_deg=dfr, temp=tc, temp_unit="C", humidity_pct=hum))
    u = rng.random(54); w.loc[u < .4, "wind_speed"] *= 3.6; w.loc[u < .4, "wind_unit"] = "kmh"
    w.loc[(u >= .4) & (u < .55), "wind_speed"] *= 2.23694; w.loc[(u >= .4) & (u < .55), "wind_unit"] = "mph"
    f = rng.random(54) < .3; w.loc[f, "temp"] = w.loc[f, "temp"] * 1.8 + 32; w.loc[f, "temp_unit"] = "F"
    w.loc[rng.random(54) < .04, "humidity_pct"] = np.nan; w.loc[[7, 20], "wind_speed"] = -999
    w = w.drop(w.sample(frac=.08, random_state=7).index); w = pd.concat([w, w.sample(frac=.05, random_state=8)])
    w["timestamp"] = [a.strftime(rng.choice(["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"])) for a in pd.to_datetime(w["timestamp"])]
    w.sample(frac=1, random_state=9).to_csv(f"{RAW}/weather.csv", index=False)
    print("raw data written to", RAW)

if __name__ == "__main__": main()
