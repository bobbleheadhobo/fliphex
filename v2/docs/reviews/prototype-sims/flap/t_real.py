"""Real-size flap: 15 mm pitch, CD54 centred under the hinge, 3x1 N35 disc lying in the flap."""
import os, sys, json
os.environ["OMP_NUM_THREADS"] = "2"
import numpy as np
from multiprocessing import Pool
from flapsim import *
import drum as DR
DR.DRUMS["CD54_470uH"] = dict(DR.DRUMS["CD54_1mH"], turns=184, dcr=2.6, Lnom=0.47e-3)
P = 15.0
N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
N8 = N4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
THS = [0, 5, 10, 20, 30, 45, 60, 90, 120, 150, 170, 180]

def nbr_sources(state, zh, delta, size, nbrs=N8):
    out = []
    for (i, j) in nbrs:
        th = state if not isinstance(state, dict) else state[(i, j)]
        pos, r = flap_pose(th, [0, -delta, 0], zh)
        out.append(Magnet(size[0], size[1], 1.2, pos + np.array([i * P, j * P, 0]), r))
    return out

def job(a):
    name, cfg, case, I, th = a
    zh, delta, size, top = cfg["zh"], cfg["delta"], cfg["size"], cfg["top"]
    si, coils = cd54(top, name=cfg.get("drum", "CD54_1mH"), cells=[(0, 0)] + N4)
    extra = [] if case == "none" else nbr_sources(0.0 if case == "nbr0" else 180.0, zh, delta, size)
    m = magnet_on_flap("disc", th, delta, zh, size=size)
    return name, case, I, th, torque_theta(m, si, coils, I, zh, extra_sources=extra)

CFG = {
  "base":      dict(zh=1.3, delta=3.1, size=(3.0, 1.0), top=-0.9),
  "470uH":     dict(zh=1.3, delta=3.1, size=(3.0, 1.0), top=-0.9, drum="CD54_470uH"),
  "2x1":       dict(zh=1.3, delta=3.1, size=(2.0, 1.0), top=-0.9),
  "delta4":    dict(zh=1.3, delta=4.0, size=(3.0, 1.0), top=-0.9),
  "gap1.2":    dict(zh=1.3, delta=3.1, size=(3.0, 1.0), top=-1.2),
  "3x1_gap1.6": dict(zh=1.3, delta=3.1, size=(3.0, 1.0), top=-1.6),
  "3x1_d2.2_gap1.2": dict(zh=1.3, delta=2.2, size=(3.0, 1.0), top=-1.2),
  "2x1_gap0.9": dict(zh=1.3, delta=3.1, size=(2.0, 1.0), top=-0.9),
  "A_2x1_d2.2_gap1.6": dict(zh=1.3, delta=2.2, size=(2.0, 1.0), top=-1.6),
  "B_3x1_d2.2_gap1.6_470": dict(zh=1.3, delta=2.2, size=(3.0, 1.0), top=-1.6, drum="CD54_470uH"),
}
if __name__ == "__main__":
    which = sys.argv[1:] or ["base"]
    jobs = []
    for n in which:
        c = CFG[n]
        Iflip = -1.7 if c.get("drum") == "CD54_470uH" else -0.79
        for case in ("none", "nbr0", "nbr180"):
            for I in (0.0, Iflip):
                for th in THS:
                    jobs.append((n, c, case, I, th))
    res = {}
    fn = "real_" + "_".join(which) + ".json"
    with Pool(2) as p:
        for name, case, I, th, t in p.imap_unordered(job, jobs):
            res.setdefault(name, {}).setdefault(case, {}).setdefault(str(I), {})[th] = t
            json.dump(res, open(fn, "w"))
    for n in which:
        for case in ("none", "nbr0", "nbr180"):
            for I in res[n][case]:
                row = res[n][case][I]
                print(n, case, "I", I, [round(row[t], 1) for t in THS], flush=True)
