"""Real-size flap with the disc retained by the hinge rod: the disc enters through a slot in the knuckle,
the rod then blocks the slot. Check: one solid, disc slides in before the rod, can't come out with the rod in."""
import numpy as np, cadquery as cq
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def xcyl(r, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)
def zcyl(r, h, x, y, z0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)
T, L, WF, ROD, BORE = 2.6, 7.0, 13.4, 1.0, 1.25
DW, DT = 3.0 + 0.30, 1.0 + 0.40          # tunnel width / height (decision 37 clearances)
DELTA = ROD / 2 + 1.5 + 0.2               # disc centre from hinge: rod r + disc r + 0.2
flap = box(-WF/2, WF/2, -L, 0, -T/2, T/2).union(xcyl(T/2, -WF/2, WF/2)).cut(xcyl(BORE/2, -WF, WF))
slot = box(-DW/2, DW/2, -DELTA, T, -DT/2, DT/2).union(zcyl(DW/2, DT, 0, -DELTA, -DT/2))
flap = flap.cut(slot)
print("solids", len(flap.solids().vals()), "valid", flap.val().isValid(), "vol", round(flap.val().Volume(), 1))
def disc(y): return zcyl(1.5, 1.0, 0, y, -0.5)
vol = lambda w: sum(s.Volume() for s in w.solids().vals()) if w.vals() else 0.0
ok_in = all(vol(flap.intersect(disc(y))) < 1e-4 for y in np.arange(3.0, -DELTA - 0.01, -0.25))
print("disc slides in from the knuckle side to its spot:", ok_in)
rod = xcyl(ROD/2, -WF, WF, 0, 0)
print("rod passes with the disc home:", vol(rod.intersect(disc(-DELTA))) < 1e-6)
blocked = vol(rod.intersect(disc(-DELTA + 0.25))) > 1e-3
print("disc moved 0.25 toward the rod hits it:", blocked, "-> play", round(DELTA - ROD/2 - 1.5, 2), "mm")
skin = (T - DT) / 2
knuckle_wall = (T - BORE) / 2
print(f"disc centre {DELTA:.2f} mm from hinge; face skins {skin:.2f}; wall round bore {knuckle_wall:.3f}; knuckle bearing length {WF - DW:.1f} of {WF}")
