import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
"""
magsim.py - small magnetostatic toolkit for flip-dot pixel concepts.

Method (stated so results can be judged):
  * Permanent magnets: rigid, uniform polarization (magpylib analytic fields).
  * Coils: stacks of circular current loops (magpylib analytic fields).
  * Soft iron / ferrite: voxelized into cuboid cells with uniform magnetization
    per cell (volume-integral / "method of moments"). Cell i sees
    H_i = H_ext(r_i) + sum_j K_ij M_j, and M_i = f(|H_i|) along H_i, with
    f(H) = Ms * tanh(chi0 * H / Ms) (simple saturating curve, no hysteresis).
    Solved by secant-susceptibility iteration.
  * Torque on a rotor magnet: the magnet is cut into small dipoles; force on
    each is grad(m.B) (central finite differences) and torque about the axle
    is sum[(r-p) x F + m x B].
All lengths in this file are METRES at the API boundary of magpylib; scenario
scripts work in mm and convert with MM.

Accuracy: coarse (cell size 0.3-0.6 mm). Expect +-30 % on absolute torques;
trends and ratios (detent vs crosstalk vs coil) are what this is used for.
"""
import numpy as np
from magpylib import func as mf
from scipy.spatial.transform import Rotation as R

MU0 = 4e-7 * np.pi
MM = 1e-3


# ---------------------------------------------------------------- soft iron
class SoftIron:
    """Collection of cuboid cells of one or more soft-magnetic bodies."""

    def __init__(self):
        self.c = np.zeros((0, 3))   # centres (m)
        self.d = np.zeros((0, 3))   # dimensions (m)
        self.chi0 = np.zeros(0)
        self.Ms = np.zeros(0)
        self.tag = []

    def add_cells(self, centres_mm, dims_mm, chi0, Ms, tag):
        centres_mm = np.atleast_2d(centres_mm)
        n = len(centres_mm)
        self.c = np.vstack([self.c, centres_mm * MM])
        self.d = np.vstack([self.d, np.broadcast_to(np.asarray(dims_mm) * MM, (n, 3))])
        self.chi0 = np.concatenate([self.chi0, np.full(n, chi0)])
        self.Ms = np.concatenate([self.Ms, np.full(n, Ms)])
        self.tag += [tag] * n

    @property
    def n(self):
        return len(self.c)

    def build_K(self):
        """K[3i+a, 3j+b] = H_a at centre i from cell j with M = 1 A/m along b."""
        n = self.n
        K = np.zeros((3 * n, 3 * n))
        obs = (self.c[:, None, :] - self.c[None, :, :]).reshape(-1, 3)  # i - j
        dims = np.broadcast_to(self.d[None, :, :], (n, n, 3)).reshape(-1, 3)
        for b in range(3):
            pol = np.zeros((n * n, 3))
            pol[:, b] = MU0  # M = 1 A/m  -> J = mu0 * 1
            H = mf.cuboid_field("H", obs, dims, pol)  # (n*n,3)
            H = H.reshape(n, n, 3)
            for a in range(3):
                K[a::3, b::3] = H[:, :, a]
        self.K = K
        return K

    def solve(self, Hext, iters=20, tol=2e-3, damp=0.7):
        """Hext: (n,3) A/m external field at cell centres. Returns M (n,3)."""
        n = self.n
        chi = self.chi0.copy()
        M = np.zeros((n, 3))
        I3 = np.eye(3 * n)
        for it in range(iters):
            A = I3 - np.repeat(chi, 3)[:, None] * self.K
            rhs = (np.repeat(chi, 3) * Hext.reshape(-1))
            Mnew = np.linalg.solve(A, rhs).reshape(n, 3)
            H = Hext + (self.K @ Mnew.reshape(-1)).reshape(n, 3)
            Hn = np.linalg.norm(H, axis=1) + 1e-9
            Mmag = self.Ms * np.tanh(self.chi0 * Hn / self.Ms)
            chi_new = Mmag / Hn
            change = np.max(np.abs(chi_new - chi) / (chi + 1e-9))
            chi = damp * chi_new + (1 - damp) * chi
            M = Mnew
            if change < tol:
                break
        # final consistent M with converged chi
        self.M = M
        self.iters = it + 1
        return M

    def field_B(self, pts):
        """B (T) at pts (P,3) m from magnetized cells."""
        P = len(pts)
        n = self.n
        obs = (pts[:, None, :] - self.c[None, :, :]).reshape(-1, 3)
        dims = np.broadcast_to(self.d[None], (P, n, 3)).reshape(-1, 3)
        pol = np.broadcast_to((MU0 * self.M)[None], (P, n, 3)).reshape(-1, 3)
        B = mf.cuboid_field("B", obs, dims, pol).reshape(P, n, 3).sum(axis=1)
        return B


def voxel_cylinder(center_mm, radius, height, axis, h):
    """Cube cells (size h, mm) filling a cylinder. axis in {'x','y','z'}."""
    nr = int(np.ceil(radius / h))
    nh = max(1, int(round(height / h)))
    hh = height / nh
    pts = []
    for i in range(-nr, nr):
        for j in range(-nr, nr):
            u, v = (i + 0.5) * h, (j + 0.5) * h
            if u * u + v * v <= radius * radius:
                for k in range(nh):
                    w = -height / 2 + (k + 0.5) * hh
                    pts.append((u, v, w))
    pts = np.array(pts)
    if axis == "z":
        p = pts
        dims = (h, h, hh)
    elif axis == "x":
        p = pts[:, [2, 0, 1]]
        dims = (hh, h, h)
    else:  # y
        p = pts[:, [0, 2, 1]]
        dims = (h, hh, h)
    return p + np.asarray(center_mm), np.array(dims)


def voxel_box(lo_mm, hi_mm, h):
    lo, hi = np.asarray(lo_mm, float), np.asarray(hi_mm, float)
    n = np.maximum(1, np.round((hi - lo) / h).astype(int))
    step = (hi - lo) / n
    g = [lo[a] + (np.arange(n[a]) + 0.5) * step[a] for a in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing="ij")
    return np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), step


# ---------------------------------------------------------------- sources
class Magnet:
    """Cylinder magnet, axially magnetized. pos mm, rot scipy Rotation
    mapping local z (magnetization) to world."""

    def __init__(self, diameter, length, Jr, pos_mm, rot):
        self.D, self.L, self.Jr = diameter, length, Jr
        self.pos = np.asarray(pos_mm, float) * MM
        self.rot = rot

    def field_B(self, pts):
        n = len(pts)
        loc = self.rot.inv().apply(pts - self.pos)
        B = mf.cylinder_field("B", loc, np.broadcast_to([self.D * MM, self.L * MM], (n, 2)),
                              np.broadcast_to([0, 0, self.Jr], (n, 3)))
        return self.rot.apply(np.atleast_2d(B))

    def field_H(self, pts):
        n = len(pts)
        loc = self.rot.inv().apply(pts - self.pos)
        H = mf.cylinder_field("H", loc, np.broadcast_to([self.D * MM, self.L * MM], (n, 2)),
                              np.broadcast_to([0, 0, self.Jr], (n, 3)))
        return self.rot.apply(np.atleast_2d(H))

    def dipoles(self, nr=3, nphi=8, nz=10):
        """Discretize into point dipoles (positions m, moments A m^2)."""
        M = self.Jr / MU0
        pts, w = [], []
        rr = (np.arange(nr) + 0.5) / nr * (self.D / 2)
        dr = self.D / 2 / nr
        for r in rr:
            nph = max(1, int(nphi * r / (self.D / 2)))
            for k in range(nph):
                ph = 2 * np.pi * (k + 0.5) / nph
                for zi in range(nz):
                    z = -self.L / 2 + (zi + 0.5) * self.L / nz
                    pts.append((r * np.cos(ph), r * np.sin(ph), z))
                    w.append(2 * np.pi * r * dr / nph * self.L / nz)
        pts = np.array(pts) * MM
        vol = np.array(w) * MM ** 3
        vol *= (np.pi * (self.D * MM / 2) ** 2 * self.L * MM) / vol.sum()
        mom_local = np.zeros((len(pts), 3))
        mom_local[:, 2] = M * vol
        return self.rot.apply(pts) + self.pos, self.rot.apply(mom_local)


class Coil:
    """Solenoid of n_turns approximated by nl x na circular loops (axis z
    in local frame), inner/outer winding radius, height. pos mm = centre."""

    def __init__(self, r_in, r_out, height, n_turns, pos_mm, rot=None, nl=3, na=5):
        self.pos = np.asarray(pos_mm, float) * MM
        self.rot = rot if rot is not None else R.identity()
        rs = r_in + (np.arange(nl) + 0.5) / nl * (r_out - r_in)
        zs = -height / 2 + (np.arange(na) + 0.5) / na * height
        self.loops = [(r * MM, z * MM) for r in rs for z in zs]
        self.turns_per_loop = n_turns / len(self.loops)
        self.I = 0.0

    def field_H(self, pts):
        if self.I == 0:
            return np.zeros_like(pts)
        loc = self.rot.inv().apply(pts - self.pos)
        H = np.zeros_like(loc)
        n = len(loc)
        for r, z in self.loops:
            o = loc - np.array([0, 0, z])
            H += mf.circle_field("H", o, np.full(n, 2 * r),
                                 np.full(n, self.I * self.turns_per_loop))
        return self.rot.apply(H)

    def field_B(self, pts):
        return MU0 * self.field_H(pts)


# ---------------------------------------------------------------- torque
def torque_on(dip_pos, dip_mom, field_B_fn, pivot, axis, eps=2e-6):
    """Torque component along `axis` on a set of dipoles about `pivot`."""
    B0 = field_B_fn(dip_pos)
    F = np.zeros_like(dip_pos)
    for a in range(3):
        d = np.zeros(3)
        d[a] = eps
        Bp = field_B_fn(dip_pos + d)
        Bm = field_B_fn(dip_pos - d)
        F[:, a] = np.sum(dip_mom * (Bp - Bm), axis=1) / (2 * eps)
    t = np.cross(dip_pos - pivot, F) + np.cross(dip_mom, B0)
    T = t.sum(axis=0)
    return float(np.dot(T, axis)), F.sum(axis=0)
