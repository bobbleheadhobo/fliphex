import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..", "..", ".."))
"""Hinged-flap torque model on top of v2/research/sim/magsim.py (read-only import).
World frame (mm): base/plate top at z = 0, hinge along x through (0, 0, zh).
Flap frame: hinge on the x axis, flap toward -y, white face +z. theta 0 = lying on
the -y half; theta 180 = lying on the +y half. tau_theta > 0 drives theta up."""
import sys, os
os.environ.setdefault("OMP_NUM_THREADS", "4")
sys.path.insert(0, ROOT + "/research/sim")
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from magpylib import func as mf
from magsim import SoftIron, Magnet, Coil, MU0, MM, torque_on, voxel_cylinder, voxel_box
import drum as DR


class Cube:
    def __init__(self, a, Jr, pos_mm, rot):
        self.a, self.Jr = a, Jr
        self.pos = np.asarray(pos_mm, float) * MM
        self.rot = rot

    def _f(self, kind, pts):
        n = len(pts)
        loc = self.rot.inv().apply(pts - self.pos)
        F = mf.cuboid_field(kind, loc, np.broadcast_to([self.a * MM] * 3, (n, 3)),
                            np.broadcast_to([0, 0, self.Jr], (n, 3)))
        return self.rot.apply(np.atleast_2d(F))

    def field_B(self, pts):
        return self._f("B", pts)

    def field_H(self, pts):
        return self._f("H", pts)

    def dipoles(self, n=5):
        g = (np.arange(n) + 0.5) / n * self.a - self.a / 2
        X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1) * MM
        mom = np.zeros_like(p)
        mom[:, 2] = self.Jr / MU0 * (self.a * MM) ** 3 / len(p)
        return self.rot.apply(p) + self.pos, self.rot.apply(mom)


def flap_pose(theta_deg, local_mm, zh):
    """Flap-frame point -> world (mm), and the rotation for a body fixed in the flap."""
    r = Rot.from_euler("x", -np.radians(theta_deg))
    return r.apply(local_mm) + np.array([0, 0, zh]), r


def magnet_on_flap(kind, theta, delta, zh, x=0.0, zoff=0.0, size=None, Jr=1.2, sign=+1):
    pos, r = flap_pose(theta, [x, -delta, zoff], zh)
    if sign < 0:
        r = r * Rot.from_euler("x", np.pi)
    if kind == "cube":
        return Cube(size, Jr, pos, r)
    d, t = size
    return Magnet(d, t, Jr, pos, r)


def dip(m):
    return m.dipoles() if isinstance(m, Cube) else m.dipoles(nr=2, nphi=6, nz=3)


def torque_theta(mag, si, coils, I, zh, extra_sources=(), want_F=False):
    """Torque driving theta up (uN.m) on `mag` about the hinge."""
    for c in coils:
        c.I = I
    Hext = mag.field_H(si.c) if si is not None and si.n else None
    if si is not None and si.n:
        for c in coils:
            Hext = Hext + c.field_H(si.c)
        for s in extra_sources:
            Hext = Hext + s.field_H(si.c)
        si.solve(Hext)

    def Bfn(pts):
        B = np.zeros_like(pts)
        if si is not None and si.n:
            B = B + si.field_B(pts)
        for c in coils:
            B = B + c.field_B(pts)
        for s in extra_sources:
            B = B + s.field_B(pts)
        return B
    dp, dm = dip(mag)
    T, F = torque_on(dp, dm, Bfn, np.array([0, 0, zh]) * MM, np.array([1.0, 0, 0]))
    return (-T * 1e6, F) if want_F else -T * 1e6


# ------------------------------------------------------------------ relay (SRD-05VDC, armature off)
STEEL = dict(chi0=2000.0, Ms=1.6 / MU0)


def relay(core_top_z, core_d=4.0, core_len=12.0, turns=1300, yoke="x", yoke_off=6.5, h_top=0.5, h=1.0):
    """Iron core along z, top face at core_top_z, plus an L-bracket yoke (1 mm thick,
    8 mm wide) whose upright leg tops out level with the core top. yoke='x': upright
    leg at x = +yoke_off (edge runs across the hinge, symmetric for both states);
    'y': at y = +yoke_off (under the +y half only); None: no yoke."""
    si = SoftIron()
    zt = core_top_z
    c, d = voxel_cylinder((0, 0, zt - 1.5), core_d / 2, 3.0, "z", h_top)   # fine top 3 mm
    si.add_cells(c, d, STEEL["chi0"], STEEL["Ms"], "core_top")
    c, d = voxel_cylinder((0, 0, zt - 3 - (core_len - 3) / 2), core_d / 2, core_len - 3, "z", h)
    si.add_cells(c, d, STEEL["chi0"], STEEL["Ms"], "core")
    zb = zt - core_len
    if yoke:
        if yoke == "x":
            lo, hi = (yoke_off, -4, zb - 1), (yoke_off + 1, 4, zt)
            blo, bhi = (-2, -4, zb - 1), (yoke_off, 4, zb)
        else:
            lo, hi = (-4, yoke_off, zb - 1), (4, yoke_off + 1, zt)
            blo, bhi = (-4, -2, zb - 1), (4, yoke_off, zb)
        p, st = voxel_box(lo, hi, h)
        si.add_cells(p, st, STEEL["chi0"], STEEL["Ms"], "yoke_up")
        p, st = voxel_box(blo, bhi, h)
        si.add_cells(p, st, STEEL["chi0"], STEEL["Ms"], "yoke_bot")
    si.build_K()
    wh = core_len - 2.0
    coil = Coil(core_d / 2 + 0.3, 5.5, wh, turns, (0, 0, zt - 1.0 - wh / 2))
    return si, [coil]


def washer(top_z, od=10.0, idia=4.3, t=1.0, h=0.5):
    si = SoftIron()
    c, d = voxel_cylinder((0, 0, top_z - t / 2), od / 2, t, "z", h)
    keep = np.hypot(c[:, 0], c[:, 1]) >= idia / 2
    si.add_cells(c[keep], d, STEEL["chi0"], STEEL["Ms"], "washer")
    si.build_K()
    return si, []


def cd54(top_z, name="CD54_1mH", cells=((0, 0),), pitch=15.0, h=0.45, h_nbr=0.75):
    si = SoftIron()
    coils = []
    for (i, j) in cells:
        c = DR.add_drum(si, name, (i * pitch, j * pitch, top_z), "z", +1, h=h if (i, j) == (0, 0) else h_nbr,
                        tag=f"d{i},{j}")
        if (i, j) == (0, 0):
            coils.append(c)
    si.build_K()
    return si, coils
