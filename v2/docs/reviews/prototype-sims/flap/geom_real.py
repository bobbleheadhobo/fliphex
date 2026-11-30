import math, numpy as np, cadquery as cq
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def xcyl(r, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)
for T, L, WF, delta in ((2.6, 7.0, 13.4, 3.1), (2.6, 7.0, 13.4, 2.2)):
    b = box(-WF/2, WF/2, -L, 0, -T/2, T/2).union(xcyl(T/2, -WF/2, WF/2)).cut(xcyl(0.625, -WF, WF))
    b = b.cut(box(-WF/2 - 1, 1.6, -delta - 1.65, -delta + 1.65, -0.7, 0.7))
    s = b.val(); V = s.Volume()
    rng = np.random.default_rng(0); n = 60000
    P = rng.uniform([-WF/2, -L, -T/2], [WF/2, T/2, T/2], (n, 3))
    ins = np.array([s.isInside(cq.Vector(*p)) for p in P])
    q = P[ins]; r2 = (q[:, 1]**2 + q[:, 2]**2).mean(); ybar = -q[:, 1].mean()
    m = V * 1.24e-3  # g, solid PLA
    md = 7.5e-3 * math.pi * 1.5**2 * 1.0  # 3x1 disc g
    I = m * 1e-3 * r2 * 1e-6 + md * 1e-3 * (delta**2) * 1e-6
    print(f"T {T} L {L} WF {WF} delta {delta}: V {V:.0f} mm3, plastic {m:.3f} g (solid), CoM {ybar:.2f} mm from hinge, disc {md:.3f} g, I {I:.2e} kg m2")
