import json, numpy as np
from flapsim import *
zh, delta = 3.35, 4.575
out = {}
# 1. yoke under the +y half (relay turned the wrong way): both states, at a workable gap
for ztop in (-5.0, -7.0):
    si, coils = relay(ztop, yoke="y")
    r = {}
    for th, I in ((0, -0.0714), (180, +0.0714)):
        m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0)
        lat = torque_theta(m, si, coils, 0.0, zh); on = torque_theta(m, si, coils, I, zh)
        # express as the torque that drives the flip (sign so that + = toward the other state)
        s = 1 if th == 0 else -1
        r[th] = (round(s * lat), round(s * on))
    out[f"yoke_y_{ztop}"] = r
    print("yoke under +y half, core top", ztop, "| state: (latch, coil on), + = toward flip:", r, flush=True)
# 2. steel washer under the plate (test 2): 10 mm M4 washer and 6 mm M2.5, latch at rest and at 10 deg
for od, idia in ((10.0, 4.3), (6.0, 2.7), (12.0, 6.4)):
    si, _ = washer(-1.0, od=od, idia=idia, t=1.0 if od < 12 else 1.6)
    r = []
    for th in (0, 10, 30, 90):
        m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0)
        r.append(round(torque_theta(m, si, [], 0.0, zh)))
    out[f"washer_{od}"] = r
    print(f"washer od {od} (taped at plate underside) latch at th 0,10,30,90:", r, flush=True)
# 3. hand cube under the notch cross (test 1), no iron: hand cube centre z, its moment up or down
for zc in (-10.0, -15.5):
    r = {}
    for hs in (+1, -1):
        hand = Cube(5.0, 1.2, (0, 0, zc), Rot.identity() if hs > 0 else Rot.from_euler("x", np.pi))
        row = []
        for th in (0, 10, 45, 90, 135, 170, 180):
            m = magnet_on_flap("cube", th, delta, zh, x=0.1, size=5.0)
            dp, dm = dip(m)
            T, F = torque_on(dp, dm, hand.field_B, np.array([0, 0, zh]) * MM, np.array([1.0, 0, 0]))
            row.append(round(-T * 1e6))
        r[hs] = row
    out[f"hand_{zc}"] = r
    print("hand cube centre z", zc, "| th 0,10,45,90,135,170,180 for hand up / down:", r, flush=True)
json.dump(out, open("misc.json", "w"))
