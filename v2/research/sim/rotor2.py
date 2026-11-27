"""Rotor model with any set of axially-magnetised cylinders per rotor
(e.g. one long bar, or two thin discs at the front and back faces).
Used for the crosstalk-limited design study (study_magnets.py)."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from magsim import *
from drum import add_drum

def make_scene(P):
    si = SoftIron()
    coils = {}
    Rr = P["rotor_r"]
    for (i, j) in P.get("drum_cells", [(0, 0)]):
        hh = P.get("h", 0.45) if (i, j) == (0, 0) else P.get("h_nbr", 0.7)
        coils[(i, j)] = add_drum(si, P["drum"], (i * P["pitch"] + P["mag_x"], j * P["pitch"], -(Rr + P["gap"])),
                                 "z", +1, h=hh, tag=f"drum{i},{j}")
    si.build_K()
    return si, coils

def magnets_at(P, theta, cell=(0, 0)):
    """theta=0: magnetisation along -z (toward the coil)."""
    rot = R.from_euler("x", theta) * R.from_euler("x", np.pi)
    out = []
    for (d, l, zc) in P["mags"]:
        pos_local = np.array([0.0, 0.0, zc])
        pos = rot.apply(pos_local) + np.array([cell[0] * P["pitch"] + P["mag_x"], cell[1] * P["pitch"], 0.0])
        out.append(Magnet(d, l, P["J"], pos, rot))
    return out

def torque(P, si, coils, theta, I, neighbour_states=None, energize=(0, 0), want_force=False):
    for k, c in coils.items():
        c.I = I if k == energize else 0.0
    mine = magnets_at(P, theta)
    nbrs = []
    for cell, th in (neighbour_states or {}).items():
        nbrs += magnets_at(P, th, cell)
    Hext = sum(m.field_H(si.c) for m in mine)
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
    dps, dms = [], []
    for m in mine:
        p, mo = m.dipoles(nr=2, nphi=6, nz=max(2, int(m.L * 2)))
        dps.append(p); dms.append(mo)
    dp, dm = np.vstack(dps), np.vstack(dms)
    pivot = np.array([P["mag_x"], 0.0, 0.0])
    T, F = torque_on(dp, dm, Bfn, pivot, np.array([1.0, 0, 0]))
    return (T, F) if want_force else T
