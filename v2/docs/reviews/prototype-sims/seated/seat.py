import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..", "..", ".."))
"""Seated-rotor magnetics for the review: cube or disc magnets in a rotor whose
axle is at (y=0, z=z_axle) above the plate top (z=0); soft-iron core (relay core,
CD54 drum or a steel washer) below the plate; coil current I.
Returns total force (y, z) and torque about the axle (x axis) on the rotor's
magnets, from the iron + coil only (the rotor's own magnets act on each other
with internal forces, which cancel)."""
import sys
sys.path.insert(0, ROOT + "/research/sim")
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from magpylib import func as mf
from magsim import SoftIron, Magnet, Coil, MU0, MM, voxel_cylinder, voxel_box, torque_on
from drum import add_drum


class Cube:
    """Cube magnet, edge a mm, magnetised along local z."""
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

    def field_H(self, pts):
        return self._f("H", pts)

    def field_B(self, pts):
        return self._f("B", pts)

    def dipoles(self, n=4):
        g = (np.arange(n) + 0.5) / n * self.a - self.a / 2
        X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1) * MM
        m = np.zeros_like(p)
        m[:, 2] = self.Jr / MU0 * (self.a * MM) ** 3 / n ** 3
        return self.rot.apply(p) + self.pos, self.rot.apply(m)


IRON = dict(chi0=2000.0, Ms=1.6 / MU0)


def relay(core_top_z, core_d=4.0, core_l=12.0, turns=1700, yoke=False, fine=0.4, coarse=0.8):
    """Relay core (iron rod, axis z, top face at core_top_z, centred x=0, y=yc set by
    caller via shift) + winding. Graded voxels: fine in the top 2 mm."""
    si = SoftIron()
    top = 2.0
    c, d = voxel_cylinder((0, 0, core_top_z - top / 2), core_d / 2, top, "z", fine)
    si.add_cells(c, d, IRON["chi0"], IRON["Ms"], "core_top")
    c, d = voxel_cylinder((0, 0, core_top_z - top - (core_l - top) / 2), core_d / 2, core_l - top, "z", coarse)
    si.add_cells(c, d, IRON["chi0"], IRON["Ms"], "core")
    if yoke:   # L-shaped yoke: plate under the core, strip up the +x side to the core top
        zb = core_top_z - core_l
        p, st = voxel_box((-2.5, -3, zb - 1.0), (6.5, 3, zb), 0.8)
        si.add_cells(p, st, IRON["chi0"], IRON["Ms"], "yoke_b")
        p, st = voxel_box((5.5, -3, zb), (6.5, 3, core_top_z - 0.5), 0.8)
        si.add_cells(p, st, IRON["chi0"], IRON["Ms"], "yoke_s")
    coil = Coil(core_d / 2 + 0.4, 4.8, core_l - 1.5, turns,
                (0, 0, core_top_z - 0.75 - (core_l - 1.5) / 2), nl=4, na=8)
    return si, coil


def washer(top_z, d=10.0, t=1.0, h=0.5):
    si = SoftIron()
    c, dd = voxel_cylinder((0, 0, top_z - t / 2), d / 2, t, "z", h)
    si.add_cells(c, dd, IRON["chi0"], IRON["Ms"], "washer")
    return si, None


def cd54(top_z, name="CD54_1mH", h=0.45):
    si = SoftIron()
    coil = add_drum(si, name, (0, 0, top_z), "z", +1, h=h)
    return si, coil


def shift(si, coil, dy):
    si.c = si.c + np.array([0, dy, 0]) * MM
    if coil is not None:
        coil.pos = coil.pos + np.array([0, dy, 0]) * MM
    return si, coil


def rotor_magnets(spec, theta, z_axle, Jr=1.2):
    """spec: list of (kind, size, y, z) in the rotor frame, magnetised +z (rotor frame).
    kind 'cube' (size = edge) or 'disc' (size = (d, t)). theta rotates about x."""
    rot = Rot.from_euler("x", theta)
    out = []
    for item in spec:
        kind, size, y, z = item[:4]
        ax = item[4] if len(item) > 4 else "z"
        r = rot * Rot.from_euler("x", -np.pi / 2) if ax == "y" else rot
        p = rot.apply([0.0, y, z]) + np.array([0, 0, z_axle])
        if kind == "cube":
            out.append(Cube(size, Jr, p, r))
        else:
            out.append(Magnet(size[0], size[1], Jr, p, r))
    return out


def state(si, coil, spec, theta, z_axle, I, Jr=1.2, ndip=4):
    mags = rotor_magnets(spec, theta, z_axle, Jr)
    if coil is not None:
        coil.I = I
    Hext = sum(m.field_H(si.c) for m in mags)
    if coil is not None:
        Hext = Hext + coil.field_H(si.c)
    si.solve(Hext)

    def Bfn(pts):
        B = si.field_B(pts)
        if coil is not None:
            B = B + coil.field_B(pts)
        return B
    dps, dms = [], []
    for m in mags:
        if isinstance(m, Cube):
            p, mo = m.dipoles(ndip)
        else:
            p, mo = m.dipoles(nr=2, nphi=6, nz=3)
        dps.append(p)
        dms.append(mo)
    dp, dm = np.vstack(dps), np.vstack(dms)
    T, F = torque_on(dp, dm, Bfn, np.array([0, 0, z_axle]) * MM, np.array([1.0, 0, 0]))
    return T, F   # N m, N


def built(si):
    si.build_K()
    return si
