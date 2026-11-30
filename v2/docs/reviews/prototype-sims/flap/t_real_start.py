"""Start torque at rest (theta 0) vs disc offset from the hinge and coil depth, single CD54, no neighbours."""
import os, json
os.environ["OMP_NUM_THREADS"] = "2"
from flapsim import *
res = {}
for size in ((3.0, 1.0), (2.0, 1.0)):
    for top in (-0.6, -0.9, -1.2, -1.6):
        si, coils = cd54(top)
        for delta in (2.2, 2.6, 3.1, 3.6, 4.0, 4.5):
            m = magnet_on_flap("disc", 0, delta, 1.3, size=size)
            lat = torque_theta(m, si, coils, 0.0, 1.3)
            on1 = torque_theta(m, si, coils, -0.79, 1.3)
            on2 = torque_theta(m, si, coils, -1.7 * 184 / 268, 1.3)   # 470 uH: same A-t as 1.17 A on 268 t
            res[f"{size[0]:.0f}x1 top{top} d{delta}"] = (round(lat, 1), round(on1, 1), round(on2, 1))
            print(f"{size[0]:.0f}x1 coil top {top} delta {delta}: latch {lat:6.1f}  on(1mH 0.79A) {on1:6.1f}  on(470uH 1.7A) {on2:6.1f}", flush=True)
json.dump(res, open("real_start.json", "w"), indent=0)
