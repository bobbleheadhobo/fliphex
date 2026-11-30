import time, numpy as np
from flapsim import *
zh, delta = 3.35, 4.575
t = time.time()
si, coils = relay(-1.0, yoke="x")
print("cells", si.n, "build", round(time.time() - t, 1), "s")
for I in (0.0, 0.0714, -0.0714):
    for th in (0, 90, 180):
        m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0, Jr=1.2)
        t = time.time()
        tau, F = torque_theta(m, si, coils, I, zh, want_F=True)
        print(f"I {I:+.4f} th {th:3d}: tau_theta {tau:8.1f} uN.m  F(mN) {np.round(F*1e3,1)}  ({time.time()-t:.1f}s)")
