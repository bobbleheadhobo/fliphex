import json, numpy as np
from flapsim import *
zh = 3.35
I = -0.0714
res = {}
cases = {
 "nominal (1300 t, d4, N35, yoke x)": dict(turns=1300, core_d=4.0, Jr=1.2, yoke="x", delta=4.575),
 "turns 2000": dict(turns=2000, core_d=4.0, Jr=1.2, yoke="x", delta=4.575),
 "turns 900": dict(turns=900, core_d=4.0, Jr=1.2, yoke="x", delta=4.575),
 "core d5": dict(turns=1300, core_d=5.0, Jr=1.2, yoke="x", delta=4.575),
 "N42 cube": dict(turns=1300, core_d=4.0, Jr=1.32, yoke="x", delta=4.575),
 "no yoke": dict(turns=1300, core_d=4.0, Jr=1.2, yoke=None, delta=4.575),
}
for name, c in cases.items():
    row = {}
    for ztop in (-1.0, -3.0, -5.0, -7.0):
        si, coils = relay(ztop, core_d=c["core_d"], turns=c["turns"], yoke=c["yoke"])
        r = []
        for th in (0, 10, 90):
            m = magnet_on_flap("cube", th, c["delta"], zh, x=0.1, size=5.0, Jr=c["Jr"])
            r.append((round(torque_theta(m, si, coils, 0.0, zh)), round(torque_theta(m, si, coils, I, zh))))
        row[ztop] = r
    res[name] = row
    print(name, "| core top z: [(latch, on) at th 0, 10, 90]", row, flush=True)
json.dump(res, open("relay_sens.json", "w"))
