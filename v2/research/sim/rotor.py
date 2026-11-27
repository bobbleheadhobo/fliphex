"""Concept A: cylinder rotor with a diametral bar magnet, SMD drum core
standing behind it (axis normal to the display)."""
import numpy as np, json, sys, time
from multiprocessing import Pool
from scipy.spatial.transform import Rotation as R
from magsim import *
from drum import add_drum, DRUMS

def make_scene(P):
    """P: dict of parameters (mm). Returns (si, coils, rotor_fn, neighbours)."""
    si = SoftIron()
    Rr = P["rotor_d"] / 2
    coils = {}
    # centre drum + optional neighbour drums (same geometry)
    for (i, j) in P.get("drum_cells", [(0, 0)]):
        x0, y0 = i * P["pitch_x"] + P.get("magnet_dx", 0.0), j * P["pitch_y"]
        hh = P.get("h", 0.45) if (i, j) == (0, 0) else P.get("h_nbr", 0.7)
        coils[(i, j)] = add_drum(si, P["drum"], (x0, y0, -(Rr + P["gap"])), "z",
                                 sign=+1, h=hh, tag=f"drum{i},{j}")
    si.build_K()
    return si, coils

def magnet_at(P, theta, cell=(0, 0)):
    """Rotor magnet at rotor angle theta (rad). theta=0: magnetization -z."""
    rot = R.from_euler("x", theta) * R.from_euler("x", np.pi)
    x0 = cell[0] * P["pitch_x"] + P.get("magnet_dx", 0.0)
    y0 = cell[1] * P["pitch_y"]
    return Magnet(P["mag_d"], P["mag_l"], P["mag_J"], (x0, y0, 0.0), rot)

def torque(P, si, coils, theta, I, neighbour_states=None, energize=(0, 0), want_force=False):
    """Torque about +x on the centre rotor (N m)."""
    for k, c in coils.items():
        c.I = I if k == energize else 0.0
    mag = magnet_at(P, theta)
    nbrs = []
    if neighbour_states:
        for cell, th in neighbour_states.items():
            nbrs.append(magnet_at(P, th, cell))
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
    dp, dm = mag.dipoles(nr=2, nphi=6, nz=10)
    pivot = np.array([mag.pos[0], mag.pos[1], 0.0])
    T, F = torque_on(dp, dm, Bfn, pivot, np.array([1.0, 0, 0]))
    return (T, F) if want_force else T

BASE = dict(rotor_d=12.0, gap=0.6, pitch_x=13.0, pitch_y=12.6, drum="CD54_1mH",
            mag_d=2.0, mag_l=10.0, mag_J=1.2, h=0.45)

def sweep(P, currents, thetas, neighbour_states=None):
    si, coils = make_scene(P)
    out = {}
    for I in currents:
        out[I] = [torque(P, si, coils, th, I, neighbour_states) for th in thetas]
    return out

if __name__ == "__main__":
    P = dict(BASE)
    thetas = np.radians(np.arange(0, 181, 15))
    t = time.time()
    res = sweep(P, [0.0, 0.5, 1.0], thetas)
    print("time", time.time() - t)
    for I, T in res.items():
        print(f"I={I} A:", " ".join(f"{x*1e6:7.1f}" for x in T), "uN.m")
