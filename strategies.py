"""Firefighting units (multi-agent) + baseline and optimised planners + episode runner."""
import numpy as np
from scipy.ndimage import uniform_filter, maximum_filter
from scipy.optimize import linear_sum_assignment
from config import N
from simulator import Sim

KINDS = dict(engine=dict(speed=3, cap=6, cd=2, ground=True), crew=dict(speed=2, cap=4, cd=3, ground=True),
             heli=dict(speed=7, cap=4, cd=3, ground=False))
FLEET = ["engine"] * 3 + ["crew"] * 2 + ["heli"]
BASE = (58, 8); DETECT = 3; REPLAN = 2

class Unit:
    def __init__(s, i, kind):
        s.id, s.kind = i, kind; s.k = KINDS[kind]; s.y, s.x = BASE; s.charges = s.k["cap"]; s.cd = 0
        s.target = None; s.mode = "fight"; s.dist = 0.0; s.used = 0; s.acted = 0
    def tick(s):
        s.acted = 0
        if s.cd > 0: s.cd -= 1
        if max(abs(s.y - BASE[0]), abs(s.x - BASE[1])) <= 1 and s.charges < s.k["cap"]:   # depot refill
            s.charges = s.k["cap"]; s.cd = max(s.cd, 2)
    def move(s, sim):
        if s.target is None: return
        for _ in range(s.k["speed"]):
            if (s.y, s.x) == tuple(s.target): break
            best, bd = None, np.hypot(s.target[0] - s.y, s.target[1] - s.x)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = s.y + dy, s.x + dx
                    if (dy == dx == 0) or not (0 <= ny < N and 0 <= nx < N): continue
                    if s.k["ground"] and sim.state[ny, nx] == 1: continue
                    d = np.hypot(s.target[0] - ny, s.target[1] - nx)
                    if d < bd - 1e-9: bd, best = d, (ny, nx, np.hypot(dy, dx))
            if best is None: break
            s.y, s.x = best[0], best[1]; s.dist += best[2]
    def act(s, sim, wx):
        if s.cd > 0 or s.charges <= 0: return
        y, x = s.y, s.x; ok = False
        if s.kind == "engine":
            ok = sim.extinguish(y, x, 2, 4) > 0
            if ok: sim.wet(y, x, 2, .35, 6)
        elif s.kind == "heli":
            ok = sim.extinguish(y, x, 2, 8) > 0
            if ok: sim.wet(y, x, 3, .15, 10)
        else:
            ok = sim.near_burning(y, x, 3) if s.mode == "fight" else (s.target is not None and (y, x) == tuple(s.target))
            if ok:
                th = np.deg2rad(wx[1]); sim.clear_line(y, x, abs(np.sin(th)) > abs(np.cos(th)))
                if s.mode == "break": s.target = None
        if ok: s.charges -= 1; s.used += 1; s.cd = s.k["cd"]; s.acted = 1

def pick(score, k, sep):
    s = score.copy(); out = []
    for _ in range(k):
        i = int(np.argmax(s))
        if s.flat[i] <= 0: break
        y, x = divmod(i, N); out.append((y, x)); s[max(0, y-sep):y+sep+1, max(0, x-sep):x+sep+1] = 0
    return out

def plan_baseline(sim, units, wx, t, vuln):
    b = np.argwhere(sim.state == 1)
    for u in units:
        if u.charges <= 0 or len(b) == 0: u.target = BASE
        else: u.target = tuple(b[np.argmin(np.hypot(b[:, 0] - u.y, b[:, 1] - u.x))]); u.mode = "fight"

def plan_assign(sim, units, wx, t, vuln):
    """Ablation: de-conflicted nearest-fire assignment (Hungarian on distance only, no forecast / risk / crew firebreaks)."""
    b = pick((sim.state == 1).astype(float), 12, 2)
    for u in units: u.target = BASE
    act = [u for u in units if u.charges > 0]
    if not b or not act: return
    C = np.array([[np.hypot(y - u.y, x - u.x) / u.k["speed"] for (y, x) in b] for u in act]); r, c = linear_sum_assignment(C)
    for i, j in zip(r, c): act[i].target = b[j]; act[i].mode = "fight"
    for i, u in enumerate(act):
        if i not in r: plan_baseline(sim, [u], wx, t, vuln)

def forecast(sim, wx, K=4, H=12, seed=0):
    """Monte-Carlo look-ahead with PERSISTENCE weather (no future knowledge): burn probability + mean arrival time."""
    p = np.zeros((N, N)); eta = np.zeros((N, N)); n0 = sim.state != 0
    for k in range(K):
        c = sim.clone(seed * 131 + k); arr = np.full((N, N), H + 1.0)
        for h in range(H):
            c.step(wx); arr[(c.state != 0) & (arr > H)] = h + 1
        hit = arr <= H; p += hit; eta += arr
    return p / K, eta / K

def plan_optimised(sim, units, wx, t, vuln):
    env = sim.env; burning = sim.state == 1
    if not burning.any():
        for u in units: u.target = BASE
        return
    p, eta = forecast(sim, wx, seed=t); unb = sim.state == 0
    val = (.3 + vuln) * (1 + 4 * env.asset); E = p * val * unb                      # expected loss if left alone
    threat = uniform_filter(E, 7, mode="constant") * 49
    fire_t = pick(np.where(burning, threat, 0), 10, 2)
    blocked = maximum_filter(sim.state == 3, size=9)
    S = np.where(unb & (p > .3) & (eta >= 3) & ~blocked & env.flam, uniform_filter(E, 9, mode="constant") * 81 * p, 0)
    site_t = pick(S, 6, 6); cols = [("f", c) for c in fire_t] + [("b", c) for c in site_t]
    act = [u for u in units if u.charges > 0]
    for u in units:
        if u.charges <= 0: u.target = BASE
    if not act or not cols: plan_baseline(sim, act, wx, t, vuln); return
    U = np.zeros((len(act), len(cols)))
    for i, u in enumerate(act):
        for j, (kind, (y, x)) in enumerate(cols):
            tt = np.ceil(np.hypot(y - u.y, x - u.x) / u.k["speed"])
            if kind == "f" and u.kind != "crew": U[i, j] = threat[y, x] / (1 + .5 * tt)
            if kind == "b" and u.kind == "crew" and tt + 1 <= eta[y, x]: U[i, j] = S[y, x] / (1 + .3 * tt)
    r, c = linear_sum_assignment(-U); got = set()
    for i, j in zip(r, c):
        if U[i, j] > 0: act[i].target = cols[j][1]; act[i].mode = "break" if cols[j][0] == "b" else "fight"; got.add(i)
    rest = [u for i, u in enumerate(act) if i not in got]
    if rest: plan_baseline(sim, rest, wx, t, vuln)

def run_episode(env, weather, ign, strategy, seed, vuln, record=False, T=144):
    sim = Sim(env, seed); sim.ignite(ign); units = [Unit(i, k) for i, k in enumerate(FLEET)]
    planner = dict(optimised=plan_optimised, assign=plan_assign).get(strategy, plan_baseline); every = REPLAN if strategy != "baseline" else 1
    frames, ufr, hist = [], [], []; done_t = None; prev = None; sd = 0
    for t in range(T):
        wx = (weather["speed"][t], weather["to_deg"][t], weather["temp"][t], weather["hum"][t])
        for u in units: u.tick()
        if t >= DETECT:
            shifted = prev is not None and (abs((wx[1] - prev[1] + 180) % 360 - 180) > 25 or abs(wx[0] - prev[0]) > .3 * max(prev[0], 1))
            if shifted or (t - DETECT) % every == 0: planner(sim, units, wx, t, vuln)
            prev = wx
            for u in units: u.move(sim); u.act(sim, wx)
        sim.step(wx); burning = int((sim.state == 1).sum()); burned = int(((sim.state == 1) | (sim.state == 2)).sum()); hist.append(burned)
        if record:
            frames.append("".join(map(str, sim.state.ravel()))); ufr.append([[u.y, u.x, u.acted, u.charges] for u in units])
        if burning == 0 and done_t is None: done_t = t + 1; break
    burned_mask = (sim.state == 1) | (sim.state == 2)
    m = dict(burned_ha=int(burned_mask.sum()), contained=done_t is not None, contain_steps=done_t or T,
             charges_used=sum(u.used for u in units), travel_km=round(sum(u.dist for u in units) * .1, 2),
             assets_burned=int((burned_mask & (env.asset > 0)).sum()))
    return (m, frames, ufr, hist) if record else m
