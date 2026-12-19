"""Physics-inspired stochastic cellular automaton for wildfire spread (8-neighbour, 10-min steps).
P(ignite cell c from burning neighbour n) = P0 * f_fuel(c) * f_moisture(c, weather) * f_wind(dir, v) * f_slope(n->c) / dist * f_suppression(c)
States: 0 unburned, 1 burning, 2 burned/extinguished, 3 cleared (firebreak)."""
import numpy as np
from config import N
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]   # (dy, dx), y grows southwards
FF = np.array([0, 1.0, .8, .5, .4, .12]); BT = np.array([0, 2, 4, 7, 10, 2]); LOAD = np.array([0, .2, .5, .8, 1., .3])
P0, KW, KS, MEXT = 0.30, 0.13, 3.0, 40.0

def shift(a, dy, dx, fill=0):
    o = np.full_like(a, fill)
    o[max(dy, 0):N + min(dy, 0), max(dx, 0):N + min(dx, 0)] = a[max(-dy, 0):N + min(-dy, 0), max(-dx, 0):N + min(-dx, 0)]
    return o

class Env:
    def __init__(s, g):
        s.elev = g["elevation"].astype(np.float32); s.veg = g["veg_type"].astype(int); s.dens = g["veg_density"]
        s.moist = g["moisture"]; s.asset = g["asset"]; s.ff = FF[s.veg]; s.load = LOAD[s.veg] * s.dens
        s.btime = np.ceil(BT[s.veg] * (.6 + .8 * s.dens)).astype(np.int16); s.flam = s.veg > 0; s.fs = []
        for dy, dx in DIRS:
            d = np.hypot(dy, dx); dz = s.elev - shift(s.elev, dy, dx, 0); dz[np.abs(dz) > 5000] = 0
            s.fs.append(np.exp(KS * np.clip(dz / (d * 100), -.7, .7)) / d)

class Sim:
    def __init__(s, env, seed=0):
        s.env = env; s.rng = np.random.default_rng(seed); s.state = np.zeros((N, N), np.int8)
        s.timer = np.zeros((N, N), np.int16); s.wet_t = np.zeros((N, N), np.int16); s.wet_f = np.ones((N, N), np.float32)
    def ignite(s, cells):
        for y, x in cells:
            if s.env.flam[y, x]: s.state[y, x] = 1; s.timer[y, x] = s.env.btime[y, x]
    def clone(s, seed):
        c = Sim(s.env, seed); c.state = s.state.copy(); c.timer = s.timer.copy(); c.wet_t = s.wet_t.copy(); c.wet_f = s.wet_f.copy(); return c
    def step(s, wx):
        env = s.env; sp, to, temp, hum = wx; st = s.state; burning = st == 1
        s.wet_t = np.maximum(s.wet_t - 1, 0); wetf = np.where(s.wet_t > 0, s.wet_f, 1.0)
        eff = env.moist * (.7 + .6 * hum / 60.) * (1 - .012 * (temp - 25)); fm = np.clip(1 - eff / MEXT, 0, 1)
        base = P0 * env.ff * fm * wetf * (st == 0); th = np.deg2rad(to); ex, ny = np.sin(th), np.cos(th)
        keep = np.ones(st.shape, np.float32)
        for i, (dy, dx) in enumerate(DIRS):
            sb = shift(burning, dy, dx, False)
            if not sb.any(): continue
            fw = np.exp(KW * sp * (dx * ex - dy * ny) / np.hypot(dy, dx))
            keep *= np.where(sb, 1 - np.minimum(base * fw * env.fs[i], .95), 1.0)
        new = (s.rng.random(st.shape, dtype=np.float32) > keep) & (st == 0)
        s.timer[burning] -= 1; st[burning & (s.timer <= 0)] = 2
        st[new] = 1; s.timer[new] = env.btime[new]
    # --- suppression primitives used by firefighting units ---
    def extinguish(s, y, x, r, max_cells):
        sub = s.state[max(0, y-r):y+r+1, max(0, x-r):x+r+1]; idx = np.argwhere(sub == 1)
        if len(idx) == 0: return 0
        d = np.abs(idx - [y - max(0, y-r), x - max(0, x-r)]).max(1); idx = idx[np.argsort(d)][:max_cells]
        sub[idx[:, 0], idx[:, 1]] = 2; return len(idx)
    def wet(s, y, x, r, f, dur):
        sl = (slice(max(0, y-r), y+r+1), slice(max(0, x-r), x+r+1)); m = s.state[sl] == 0
        s.wet_t[sl][m] = dur; s.wet_f[sl][m] = f
    def clear_line(s, y, x, vertical, half=4):
        for k in range(-half, half + 1):
            yy, xx = (y + k, x) if vertical else (y, x + k)
            if 0 <= yy < N and 0 <= xx < N and s.state[yy, xx] == 0: s.state[yy, xx] = 3
    def near_burning(s, y, x, r): return bool((s.state[max(0, y-r):y+r+1, max(0, x-r):x+r+1] == 1).any())
