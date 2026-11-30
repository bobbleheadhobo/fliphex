"""One-off flip demo with parts on hand: 5 mm cube magnets, a relay's coil as the
electromagnet and copper wire as the axle (see README.md). Not part of the
stage plan: the real rotor is too small for a 5 mm cube, so this builds a larger
demo rotor from the same CAD (same pins, axle-lock, tunnels and stop groove).

    python3 demo_cube/build_demo.py      # from v2/; writes demo_cube/export/
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(HERE, "..", "mechanical", "cad")
sys.path.insert(0, CAD)
sys.argv = sys.argv[:1]          # build.py reads its own flags from argv

import numpy as np               # noqa: E402
import cadquery as cq            # noqa: E402
import flipflaps_cad as F          # noqa: E402
import build as B                # noqa: E402
from mf3 import write_3mf        # noqa: E402

OUT = os.path.join(HERE, "export")
CUBE = 5.0                       # the owner's cube magnets (5 x 5 x 5 mm)
FIT = 0.5                        # slot = cube + this, both ways (the test strip checks it)

# ---------------------------------------------------------------- demo rotor
# A bigger rotor so a 5 mm cube, its slot and the roof fit between the face and
# the axle: 17 mm across the flats, 20 mm long. Clearances, pins and groove stay.
PX, D = F.PX, F.D
PX.update(magnet_d=CUBE, magnet_l=CUBE, magnet_shape="cube", magnet_fit=FIT,
          tunnel_clear=FIT, tunnel_entry=0.0,
          rotor_circumradius=9.2,            # flat-to-flat 17.0
          pitch_x=21.2)                      # rotor length 20.0 (pitch - wall - 2 x end play)
n = PX["rotor_sides"]
D["rotor_len"] = PX["pitch_x"] - F.MOD["wall_t"] - 2 * PX["axial_clear"]
D["rotor_flat_to_flat"] = 2 * PX["rotor_circumradius"] * math.cos(math.pi / n)
L, RC = D["rotor_len"], PX["rotor_circumradius"]
INNER = D["rotor_flat_to_flat"] / 2 - PX["shell_t"]
box = F._box


def vol(w):
    return w.val().Volume() if w.vals() else 0.0


def check_rotor(join):
    on, off = F.rotor_halves(join)
    assert on.val().isValid() and off.val().isValid(), join
    assert len(on.solids().vals()) == 1 and len(off.solids().vals()) == 1, join
    assert vol(on.intersect(off)) < 1e-4, f"{join}: halves overlap"
    for dz in (2.0, 0.3, 0.0):                       # the halves close straight together
        assert vol(on.translate((0, 0, dz)).intersect(off)) < 1e-4, f"{join}: halves collide closing"
    # the cube can be set down in front of each tunnel mouth and pushed home
    bore_r = (CUBE + FIT) / 2
    x_mouth = PX["magnet_x"] - bore_r
    for half, sz in ((on, 1), (off, -1)):
        for xc in np.arange(x_mouth - CUBE / 2 - 0.1, PX["magnet_x"] + bore_r - CUBE / 2 + 0.01, 0.5):
            for zc in ((0.0, 2.0, INNER - CUBE / 2 - 0.05) if xc < x_mouth - CUBE / 2 else (INNER - CUBE / 2 - 0.05,)):
                c = cq.Workplane("XY").box(CUBE, CUBE, CUBE).translate((xc, 0, sz * zc))
                assert vol(half.intersect(c)) < 1e-4, f"{join}: the cube hits the half at x {xc:.1f}"
    return on, off


# ---------------------------------------------------------------- relay stand
def stand_and_spacers():
    """Two posts hold the rotor on its axle with the frame's stop boss; the relay
    stands underneath on stackable spacers, its core under the cross on the base.
    The rotor's lowest point is 28.6 mm above the table, as in the first stand."""
    xi = L / 2 + PX["axial_clear"]           # post inner face
    tp = 1.6                                 # post thickness
    zb = -RC - 25.6                          # base top
    st = box(-24, 24, -16, 16, zb - 3, zb)
    for s in (1, -1):
        x0, x1 = (xi, xi + tp) if s > 0 else (-xi - tp, -xi)
        st = st.union(box(x0, x1, -13, 13, -5.6, 3.0))                      # crossbar
        for sy in (1, -1):
            y0, y1 = (11.0, 13.0) if sy > 0 else (-13.0, -11.0)
            st = st.union(box(x0, x1, y0, y1, zb, 3.0))                     # legs
    st = st.cut(cq.Workplane("YZ").circle((PX["axle_d"] + PX["axle_clear_wall"]) / 2).extrude(40, both=True))
    st = st.union(F._stop_boss(xi, 0, -PX["stop_radius"]))
    mx = PX["magnet_x"]                     # a cross on the base: the relay core goes here
    for (a, b, c, d) in ((mx - 4, mx + 4, -0.3, 0.3), (mx - 0.3, mx + 0.3, -4, 4)):
        st = st.cut(box(a, b, c, d, zb - 0.4, zb + 0.01))
    spacers = []
    for th, notches in ((0.5, 1), (1.0, 2), (2.0, 3), (4.0, 4), (4.0, 4)):
        sp = box(-12, 12, -10, 10, 0, th)
        for k in range(notches):            # 1-4 notches = 0.5 / 1 / 2 / 4 mm
            sp = sp.cut(box(-10 + k * 2.2, -9 + k * 2.2, -10.01, -9.2, -0.01, th + 0.01))
        spacers.append((th, sp))
    return st, spacers


def slot_test():
    """Five slots built exactly like the rotor's, cube + 0.3 ... 1.1 mm (1-5 notches)."""
    skin, wall, roof = PX["shell_t"], PX["magnet_tube_wall"], PX["tunnel_roof_t"]
    pitch = CUBE + 1.1 + 2 * wall + 2.0
    t = box(0, 5 * pitch + 2, 0, CUBE + 6, 0, skin)
    for k, extra in enumerate((0.3, 0.5, 0.7, 0.9, 1.1)):
        x, s = 1 + pitch / 2 + k * pitch, CUBE + extra
        body = box(x - s / 2 - wall, x + s / 2 + wall, 1.5, 1.5 + CUBE + 1.5 + wall, skin, skin + s + roof)
        t = t.union(body.cut(box(x - s / 2, x + s / 2, 1.49, 1.5 + CUBE + 1.5, skin - 0.01, skin + s)))
        for m in range(k + 1):
            t = t.cut(box(x - 2.4 + m * 1.0, x - 1.9 + m * 1.0, CUBE + 5, CUBE + 6.01, -0.01, skin + 0.01))
    return t.union(box(0, 5 * pitch + 2, CUBE + 4, CUBE + 5, 0, 2.0))


def single_3mf(shapes, name):
    """[(object name, shape, xy offset)] -> one 3MF with an object each."""
    objs = []
    for oname, shape, (ox, oy) in shapes:
        v, t = B.tess(shape)
        v = B.to_bed(v) + np.array([128 + ox, 128 + oy, 0])
        objs.append(dict(name=oname, offset=(0, 0, 0), parts=[dict(name=oname, vertices=v, triangles=t, extruder=1)]))
    write_3mf(os.path.join(OUT, name + ".3mf"), objs, title=name)


def main():
    os.makedirs(OUT, exist_ok=True)
    B.OUT = OUT
    print(f"demo rotor: {D['rotor_flat_to_flat']:.1f} mm across the flats, {L:.1f} mm long; "
          f"slot {CUBE + FIT:.1f} x {CUBE + FIT:.1f} mm for a {CUBE:.0f} mm cube")
    rotors = {}
    for join, suffix in (("pins", ""), ("axle", "_axlelock")):
        on, off = check_rotor(join)
        rotors[join] = (on, off)
        for which in ("on", "off"):
            B.plate_of_halves(2, 2, f"plate_halves_{which}_demo_cube5mm{suffix}", which, join)
        print(f"  {join}: halves valid, close cleanly, the cube slides in")
    st, spacers = stand_and_spacers()
    on, off = rotors["pins"]
    rot = on.union(off)
    s = PX["stop_angle_deg"]
    for th in (s, 45, 90, 135, 180 - s):     # the rotor swings stop to stop in the stand
        assert vol(st.intersect(rot.rotate((0, 0, 0), (1, 0, 0), th))) < 1e-3, f"stand hits the rotor at {th}"
    assert vol(st.intersect(rot.rotate((0, 0, 0), (1, 0, 0), 180))) > 1e-3   # ...and stops there
    single_3mf([("relay_demo_stand", st, (-22, 0))]
               + [(f"spacer_{th:.1f}mm", sp, (30, -48 + k * 22)) for k, (th, sp) in enumerate(spacers)],
               "relay_demo_stand")
    print("  stand: clear from stop to stop")
    single_3mf([("cube_slot_test", slot_test(), (0, 0))], "cube_slot_test")
    print("written to", OUT)


if __name__ == "__main__":
    main()
