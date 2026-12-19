"""Data cleaning + spatio-temporal integration. Every fix is logged to data/clean/cleaning_report.json."""
import json, numpy as np, pandas as pd
from scipy.ndimage import distance_transform_edt, gaussian_filter, uniform_filter
from config import N, RAW, CLEAN, T_MAX, CELL_M
LOAD = np.array([0, .2, .5, .8, 1., .3])

def fill_grid(g, categorical=False):
    m = np.isnan(g)
    if not m.any(): return g
    idx = distance_transform_edt(m, return_distances=False, return_indices=True)
    f = g[tuple(idx)]
    if not categorical:
        s = gaussian_filter(f, 1.0); f[m] = s[m]
    return f

def to_grid(df, col, rep, log):
    df = df[(df.x.between(0, N-1)) & (df.y.between(0, N-1))]
    g = np.full((N, N), np.nan); s = df.groupby(["y", "x"])[col].mean()
    g[s.index.get_level_values(0), s.index.get_level_values(1)] = s.values
    log[f"{col}_missing_cells_filled"] = int(np.isnan(g).sum()); return fill_grid(g)

def run():
    L = {}
    t = pd.read_csv(f"{RAW}/terrain.csv"); L["terrain_rows_raw"] = len(t)
    L["terrain_exact_duplicates"] = int(t.duplicated().sum())
    L["terrain_duplicate_cells_total"] = int(t.duplicated(["x", "y"]).sum())   # averaged by groupby
    ft = t.elev_unit.str.lower().eq("ft"); t.loc[ft, "elevation"] *= 0.3048; L["elevation_ft_converted"] = int(ft.sum())
    bad = (t.elevation < -400) | (t.elevation > 9000); L["elevation_outliers_nulled"] = int(bad.sum()); t.loc[bad, "elevation"] = np.nan
    fr = t.moisture.between(0, 1.0); t.loc[fr, "moisture"] *= 100; L["moisture_fraction_to_percent"] = int(fr.sum())
    bad = (t.moisture < 0) | (t.moisture > 60); L["moisture_outliers_nulled"] = int(bad.sum()); t.loc[bad, "moisture"] = np.nan
    elev = to_grid(t, "elevation", None, L); moist = to_grid(t, "moisture", None, L); droad = to_grid(t, "dist_road_m", None, L)

    v = pd.DataFrame(json.load(open(f"{RAW}/vegetation.json"))); L["veg_rows_raw"] = len(v)
    L["veg_duplicates"] = int(v.duplicated(["x", "y"]).sum()); v = v.drop_duplicates(["x", "y"])
    L["veg_missing_type"] = int(v.type.isna().sum()); L["veg_missing_density"] = int(v.density.isna().sum())
    vg = np.full((N, N), np.nan); dg = np.full((N, N), np.nan); ag = np.zeros((N, N))
    vg[v.y, v.x] = v.type.astype(float); dg[v.y, v.x] = v.density.astype(float); ag[v.y, v.x] = v.asset
    veg = fill_grid(vg, True).astype(int); dens = np.clip(fill_grid(dg), .1, 1.0)

    w = pd.read_csv(f"{RAW}/weather.csv"); L["weather_rows_raw"] = len(w)
    w["timestamp"] = pd.to_datetime(w.timestamp, format="mixed"); L["weather_duplicates"] = int(w.duplicated("timestamp").sum())
    k = w.wind_unit.map({"ms": 1, "kmh": 1/3.6, "mph": .44704}); w["ws"] = w.wind_speed * k
    bad = (w.ws < 0) | (w.ws > 40); L["wind_outliers_nulled"] = int(bad.sum()); w.loc[bad, "ws"] = np.nan
    w["tc"] = np.where(w.temp_unit.eq("F"), (w.temp - 32) / 1.8, w.temp)
    to = np.deg2rad((w.wind_dir_deg + 180) % 360)                     # met "from" -> "blowing toward"
    w["e"] = w.ws * np.sin(to); w["n"] = w.ws * np.cos(to)
    w = w.groupby("timestamp")[["e", "n", "tc", "humidity_pct"]].mean().sort_index()
    L["weather_missing_humidity"] = int(w.humidity_pct.isna().sum())
    w = w.resample("10min").interpolate("time").ffill().bfill().iloc[:T_MAX + 1]   # 10-min simulation interval
    L["weather_steps"] = len(w)
    ws = np.hypot(w.e, w.n).values; wd = (np.degrees(np.arctan2(w.e, w.n)) % 360).values

    h = pd.read_csv(f"{RAW}/history.csv"); L["history_rows_raw"] = len(h)
    h["date"] = pd.to_datetime(h.date, format="mixed", dayfirst=True, errors="coerce")
    L["history_bad_dates"] = int(h.date.isna().sum()); inv = ~(h.x.between(0, N-1) & h.y.between(0, N-1)); L["history_out_of_grid"] = int(inv.sum())
    h = h[~inv].dropna(subset=["date"]); L["history_duplicates"] = int(h.duplicated(["date", "x", "y"]).sum()); h = h.drop_duplicates(["date", "x", "y"])
    cnt = np.zeros((N, N)); np.add.at(cnt, (h.y.values, h.x.values), 1)

    gy, gx = np.gradient(elev, CELL_M); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    aspect = np.arctan2(-gx, gy); fuel = LOAD[veg] * dens
    feats = dict(elevation=elev, slope=slope, asp_sin=np.sin(aspect), asp_cos=np.cos(aspect), tpi=elev - gaussian_filter(elev, 3),
                 moisture=moist, fuel_load=fuel, veg_type=veg.astype(float), veg_density=dens, dist_road=droad,
                 nbr_fuel=uniform_filter(fuel, 5), nbr_moisture=uniform_filter(moist, 5), dryness=1 - moist / 40)
    np.savez(f"{CLEAN}/grid.npz", elevation=elev, veg_type=veg, veg_density=dens, moisture=moist, asset=ag.astype(int),
             ignitions=cnt, **{f"f_{k}": v_ for k, v_ in feats.items()})
    np.savez(f"{CLEAN}/weather.npz", speed=ws, to_deg=wd, temp=w.tc.values, hum=w.humidity_pct.values)
    L["features_engineered"] = list(feats); L["history_events_clean"] = int(cnt.sum()); L["ignited_cells"] = int((cnt > 0).sum())
    json.dump(L, open(f"{CLEAN}/cleaning_report.json", "w"), indent=2); print(json.dumps(L, indent=1)); return L

if __name__ == "__main__": run()
