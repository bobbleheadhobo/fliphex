"""Concepts B / F: thin flat dot on an in-plane axle (x), in-plane rod
magnet (along y) whose poles sit at the dot's top/bottom edges, iron pins
reaching into the gap between rows.

 variant "pins2" (earlier-chat concept B): radial drum lying flat behind the
     dot (axis y), two L-shaped iron pins from its flanges to the top and
     bottom row gaps.
 variant "pin1" (concept F): one straight iron pin standing on the top
     flange of an upright SMD drum that sits behind the row gap.
"""
import numpy as np
from scipy.spatial.transform import Rotation as R
from magsim import *
from drum import add_drum, DRUMS

STEEL = dict(chi0=800.0, Ms=1.6 / MU0)   # low-carbon wire, ASSUMED

def add_pin_z(si, x, y, z0, z1, d, h, tag):
    c, st = voxel_box((x - d / 2, y - d / 2, min(z0, z1)), (x + d / 2, y + d / 2, max(z0, z1)), h)
    si.add_cells(c, st, STEEL["chi0"], STEEL["Ms"], tag)

def add_pin_y(si, x, y0, y1, z, d, h, tag):
    c, st = voxel_box((x - d / 2, min(y0, y1), z - d / 2), (x + d / 2, max(y0, y1), z + d / 2), h)
    si.add_cells(c, st, STEEL["chi0"], STEEL["Ms"], tag)

def pin_geometry(P):
    s = P["dot_s"]
    y_tip = s / 2 + P["tip_clear"] + P["pin_d"] / 2
    return y_tip

def make_scene(P):
    si = SoftIron()
    coils = {}
    h = P.get("h", 0.45)
    s = P["dot_s"]
    y_tip = pin_geometry(P)
    for (i, j) in P.get("cells", [(0, 0)]):
        xm = P["mag_dx"] * (1 if (j % 2 == 0) else -1) + i * P["pitch_x"]
        yc = j * P["pitch_y"]
        if P["variant"] == "pin1":
            # drum behind the top row gap; flange top must clear both rows' sweep
            zf = -P["drum_depth"]
            coils[(i, j)] = add_drum(si, P["drum"], (xm, yc + y_tip, zf), "z", +1, h=h, tag=f"drum{i},{j}")
            add_pin_z(si, xm, yc + y_tip, zf, P["tip_z"], P["pin_d"], h * 0.7, f"pin{i},{j}")
        else:  # pins2
            d = DRUMS[P["drum"]]
            half = d["wh"] / 2 + d["ft_top"]
            zd = -P["drum_depth"]          # drum axis height
            # drum lying along y: top face at +half -> use add_drum with axis y
            coils[(i, j)] = add_drum(si, P["drum"], (xm, yc + half, zd), "y", +1, h=0.6, tag=f"drum{i},{j}")
            for sgn in (+1, -1):
                ye = yc + sgn * half
                yt = yc + sgn * y_tip
                add_pin_y(si, xm, ye, yt + sgn * P["pin_d"] / 2, zd, P["pin_d"], h * 0.7, f"pinh{sgn}")
                add_pin_z(si, xm, yt, zd + P["pin_d"] / 2, P["tip_z"], P["pin_d"], h * 0.7, f"pinv{sgn}")
    si.build_K()
    return si, coils

def magnet_at(P, theta, cell=(0, 0)):
    i, j = cell
    xm = P["mag_dx"] * (1 if (j % 2 == 0) else -1) + i * P["pitch_x"]
    rot = R.from_euler("x", theta) * R.from_euler("x", -np.pi / 2)  # local z -> +y at theta=0
    return Magnet(P["mag_d"], P["mag_l"], P["mag_J"], (xm, j * P["pitch_y"], 0.0), rot)

def torque(P, si, coils, theta, I, neighbour_states=None, energize=(0, 0), target=(0, 0), want_force=False):
    for k, c in coils.items():
        c.I = I if k == energize else 0.0
    mag = magnet_at(P, theta, target)
    nbrs = [magnet_at(P, th, cell) for cell, th in (neighbour_states or {}).items()]
    Hext = mag.field_H(si.c)
    for c in coils.values():
        Hext = Hext + c.field_H(si.c)
    for m in nbrs:
        Hext = Hext + m.field_H(si.c)
    si.solve(Hext)
    def Bfn(pts):
        B = si.field_B(pts)
        for c in coils.values():
            B = B + c.field_B(pts)
        for m in nbrs:
            B = B + m.field_B(pts)
        return B
    dp, dm = mag.dipoles(nr=2, nphi=6, nz=12)
    pivot = np.array([mag.pos[0], mag.pos[1], 0.0])
    T, F = torque_on(dp, dm, Bfn, pivot, np.array([1.0, 0, 0]))
    return (T, F) if want_force else T

BASE_F = dict(variant="pin1", dot_s=12.0, pitch_x=13.0, pitch_y=13.4, mag_dx=3.0,
              mag_d=1.5, mag_l=10.0, mag_J=1.2, pin_d=1.0, tip_clear=0.35, tip_z=-0.3,
              drum="CD54_1mH", drum_depth=6.0, h=0.45)
BASE_B = dict(variant="pins2", dot_s=18.0, pitch_x=19.0, pitch_y=22.4, mag_dx=0.0,
              mag_d=2.0, mag_l=16.0, mag_J=1.2, pin_d=1.2, tip_clear=0.5, tip_z=-0.3,
              drum="R0810_10mH", drum_depth=13.5, h=0.5)

if __name__ == "__main__":
    import time
    for name, P in (("F", BASE_F), ("B", BASE_B)):
        t = time.time()
        si, coils = make_scene(P)
        print(name, "cells", si.n, "build", round(time.time() - t, 1))
        for I in (0.0, 0.3):
            row = [torque(P, si, coils, np.radians(a), I) * 1e6 for a in (0, 15, 30, 60, 90, 120, 150, 165)]
            print(f"  I={I}:", " ".join(f"{x:7.1f}" for x in row))
