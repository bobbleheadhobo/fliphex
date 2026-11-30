import time, json, numpy as np
from flapsim import *
zh, delta = 3.35, 4.575
I = -0.0714   # flip direction for the cube at theta 0 (sign = +1)
out = {}
for ztop in (-1.0, -2.0, -3.0, -4.0, -6.0, -8.0):
    si, coils = relay(ztop, yoke="x")
    row = {}
    for th in (0, 5, 15, 30, 60, 90):
        m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0, Jr=1.2)
        t0 = torque_theta(m, si, coils, 0.0, zh)
        t1 = torque_theta(m, si, coils, I, zh)
        row[th] = (round(t0), round(t1))
    out[ztop] = row
    print("core top", ztop, "mm (gap below plate top) | theta: (latch, coil on) uN.m:", row, flush=True)
json.dump(out, open("relay_gap.json", "w"))
