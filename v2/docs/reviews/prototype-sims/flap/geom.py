import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..", "..", ".."))
import sys, math
sys.path.insert(0, ROOT + "/mechanical/cad")
sys.path.insert(0, ROOT + "/prototypes")
import build_prototypes as BP
import cadquery as cq
import numpy as np
fl = BP.flap()
v = BP.vol(fl)
print("T", BP.T, "DELTA", BP.DELTA, "L", BP.L, "WF", BP.WF, "ZA", BP.ZA, "R_K", BP.R_K)
print("flap volume mm3", round(v, 1))
s = fl.val()
c = s.Center() if hasattr(s, "Center") else None
cm = cq.Shape.centerOfMass(s)
print("centroid (plastic)", cm)
# inertia about hinge (x axis through origin): integrate via voxel sampling
pts = np.random.default_rng(1).uniform([-11, -12, -3.35], [11, 3.35, 3.35], size=(200000, 3))
inside = np.array([s.isInside(cq.Vector(*p)) for p in pts[:40000]])
p = pts[:40000][inside]
boxv = 22 * 15.35 * 6.7
vol_mc = boxv * inside.mean()
r2 = (p[:, 1] ** 2 + p[:, 2] ** 2).mean()
print("MC vol", round(vol_mc, 1), "mean r^2 about hinge", round(r2, 2), "mean |y| (lever, flat)", round(-p[:, 1].mean(), 2))
for rho_eff, lab in ((1.24, "solid PLA"), (0.75, "~60% effective")):
    m = v * rho_eff * 1e-6  # kg (mm3 * g/cm3 * 1e-3 g... ) -> v mm3 * rho g/cm3 = v*rho*1e-3 g
    mg = v * rho_eff * 1e-3
    I = mg * 1e-3 * r2 * 1e-6
    print(lab, "mass g", round(mg, 2), "I kg m2", f"{I:.2e}", "gravity torque flat uNm", round(mg * 1e-3 * 9.81 * (-p[:, 1].mean()) * 1e-3 * 1e6, 1))
mc = 7.5 * 0.125  # g, 5mm NdFeB cube
print("cube mass g", mc, "cube I", f"{mc*1e-3*(BP.DELTA**2 + 25/6)*1e-6:.2e}", "cube gravity torque uNm", round(mc*1e-3*9.81*BP.DELTA*1e-3*1e6,1))
# tunnel extents
print("tunnel x from", -BP.WF/2, "to", BP.CUBE/2+0.1, "len", BP.CUBE/2+0.1+BP.WF/2, "cube travel", BP.CUBE/2+0.1+BP.WF/2 + BP.END_GAP - BP.CUBE)
print("tunnel y", -BP.DELTA - BP.S/2, -BP.DELTA + BP.S/2, "wall to bore", -BP.DELTA + BP.S/2 + BP.HOLE/2)
print("cell wall height", BP.ZA + math.hypot(BP.DELTA + BP.S/2, BP.S/2) + 1.5)
