"""A neighbour's coil firing (0.79 A) while our flap rests: change in our holding torque."""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
from flapsim import *
import drum as DR
top, zh, delta = -1.6, 1.3, 3.1
for cell in ((0, 1), (1, 0)):
    si = SoftIron()
    coils = []
    for c in ((0, 0), cell):
        cc = DR.add_drum(si, "CD54_1mH", (c[0] * 15.0, c[1] * 15.0, top), "z", +1, h=0.45 if c == (0, 0) else 0.6, tag=str(c))
        if c == cell:
            coils.append(cc)
    si.build_K()
    for th in (0, 180):
        m = magnet_on_flap("disc", th, delta, zh, size=(3.0, 1.0))
        base = torque_theta(m, si, coils, 0.0, zh)
        r = [round(torque_theta(m, si, coils, I, zh) - base, 2) for I in (0.79, -0.79)]
        print(f"neighbour coil at {cell} fires +-0.79 A; our flap at {th} deg: latch {base:.1f}, change {r} uN.m", flush=True)
