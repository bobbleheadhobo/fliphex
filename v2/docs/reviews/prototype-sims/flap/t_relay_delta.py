import os, json
os.environ["OMP_NUM_THREADS"] = "2"
from flapsim import *
zh = 3.35
res = {}
for ztop in (-1.0, -3.0, -5.0, -7.0):
    si, coils = relay(ztop, yoke="x")
    for delta in (4.575, 6.0, 7.5):
        r = []
        for th in (0, 10, 45, 90):
            m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0)
            r.append((round(torque_theta(m, si, coils, 0.0, zh)), round(torque_theta(m, si, coils, -0.0714, zh))))
        res[f"{ztop} {delta}"] = r
        print("core top", ztop, "delta", delta, "(latch, on) th 0,10,45,90:", r, flush=True)
json.dump(res, open("relay_delta.json", "w"))
