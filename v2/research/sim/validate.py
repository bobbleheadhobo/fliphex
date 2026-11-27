"""Sanity checks of magsim against closed-form results."""
import numpy as np, time
from magsim import *

def sphere_test(h=0.4):
    si = SoftIron()
    r = 2.0
    pts, st = voxel_box((-r,-r,-r), (r,r,r), h)
    keep = np.linalg.norm(pts, axis=1) <= r
    si.add_cells(pts[keep], st, chi0=1000, Ms=1e9, tag="sphere")
    si.build_K()
    H0 = np.array([0,0,1000.0])
    M = si.solve(np.broadcast_to(H0, (si.n,3)).copy())
    return si.n, M[:,2].mean()

for h in (0.6, 0.4):
    t=time.time(); n, Mz = sphere_test(h)
    print(f"sphere h={h}mm cells={n}: <Mz>={Mz:.0f} A/m (exact 3*H0*chi/(chi+3)= {3000*1000/1003:.0f}) t={time.time()-t:.1f}s")

# magnet attracted to a large soft-iron plate: compare with image method
# (2mm x 2mm N42 cylinder, axis normal to plate, gap g)
def plate_force(g, h=0.5):
    si = SoftIron()
    pts, st = voxel_box((-6,-6,-3.0), (6,6,0.0), h)
    si.add_cells(pts, st, chi0=2000, Ms=1.6/MU0, tag="plate")
    si.build_K()
    mag = Magnet(2.0, 2.0, 1.3, (0,0,g+1.0), R.identity())
    M = si.solve(mag.field_H(si.c))
    dp, dm = mag.dipoles()
    _, F = torque_on(dp, dm, si.field_B, np.zeros(3), np.array([1,0,0]))
    # image method: magnet + mirror image (infinite mu plate), force from image
    img = Magnet(2.0, 2.0, 1.3, (0,0,-(g+1.0)), R.identity())
    _, Fi = torque_on(dp, dm, img.field_B, np.zeros(3), np.array([1,0,0]))
    return F[2], Fi[2]
for g in (0.5, 1.0, 2.0):
    F, Fi = plate_force(g)
    print(f"gap {g} mm: plate sim Fz={F*1000:.1f} mN, ideal image Fz={Fi*1000:.1f} mN")
