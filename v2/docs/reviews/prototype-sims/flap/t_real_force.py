import os
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
from flapsim import *
si, coils = cd54(-0.9)
for size in ((3.0, 1.0), (2.0, 1.0)):
    for I in (0.0, -0.79, -1.17):
        for th in (0, 10):
            m = magnet_on_flap("disc", th, 3.1, 1.3, size=size)
            t, F = torque_theta(m, si, coils, I, 1.3, want_F=True)
            print(size, "I", I, "th", th, "tau", round(t, 1), "F mN (x,y,z)", np.round(F * 1e3, 1))
