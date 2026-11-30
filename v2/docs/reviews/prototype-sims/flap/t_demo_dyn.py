import os, json, numpy as np
os.environ["OMP_NUM_THREADS"] = "1"
from flapsim import *
from dyn import run, THS
zh, delta = 3.35, 4.575
out = {}
for ztop in (-5.0, -6.0, -7.0):
    si, coils = relay(ztop, yoke="x")
    t0, t1 = [], []
    for th in THS:
        m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0)
        t0.append(torque_theta(m, si, coils, 0.0, zh)); t1.append(torque_theta(m, si, coils, -0.0714, zh))
    out[ztop] = (t0, t1)
    print("core top", ztop, "latch", [round(x) for x in t0], "\n            on   ", [round(x) for x in t1], flush=True)
    for J in (0.86e-7, 1.27e-7):
        for f in (5e-6, 15e-6, 30e-6, 50e-6):
            r = []
            for tp in (20, 50, 100, 500):
                ok, tl, vl = run(np.array(t0) * 1e-6, np.array(t1) * 1e-6, J, tp * 1e-3, f=f, tL=3e-3, t_end=0.8, dt=2e-5)
                r.append(f"{tp}ms:" + (f"ok@{tl*1e3:.0f}ms" if ok else "no"))
            print(f"   wall, J {J:.2e}, friction {f*1e6:.0f} uN.m:", " ".join(r), flush=True)
json.dump(out, open("demo_tables.json", "w"))
