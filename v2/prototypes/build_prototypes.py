"""Demo-size prototypes of the two candidate pixels (decision 40): the hinged flap
and the seated rotor. Built for the parts on hand: 5 mm cube magnets, a 5 V
relay's coil as the electromagnet, and 0.7 mm (21 AWG) copper wire for the axle.
Both cells drop into the same test stand. See README.md.

    python3 prototypes/build_prototypes.py      # from v2/; writes prototypes/export/
    python3 prototypes/build_prototypes.py --render   # also prototypes/renders/*.png
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(HERE, "..", "mechanical", "cad")
RENDER = os.path.join(HERE, "..", "mechanical", "render", "render.mjs")
sys.path.insert(0, CAD)
RENDER_TOO = "--render" in sys.argv
sys.argv = sys.argv[:1]          # build.py reads its own flags from argv

import numpy as np               # noqa: E402
import cadquery as cq            # noqa: E402
import build as B                # noqa: E402
from mf3 import write_3mf        # noqa: E402

OUT = os.path.join(HERE, "export")
RENDERS = os.path.join(HERE, "renders")

# ---------------------------------------------------------------- shared
CUBE = 5.0          # the owner's cube magnets (5 x 5 x 5 mm)
FIT = 0.5           # tunnel = cube + this both ways (demo_cube/export/cube_slot_test.3mf checks it)
S = CUBE + FIT      # tunnel size
SKIN = 0.6          # face skin over a cube: 4 layers at 0.15 mm
HOLE = 1.25         # axle holes and slots, loose on the 0.7 mm wire (as in the octagon demo)
END_GAP = 0.4       # moving part to the thrust boss on each end wall
BOSS_R, BOSS_H = 1.5, 0.4   # thrust boss around each axle hole: the end face rubs at r <= 1.5 mm,
                            # not on its whole face (a flap resting on its end wall: ~10 vs ~50 uN.m)
WALL_T = 2.0        # end walls
PLATE = 40.0        # both cell plates are 40 x 40 and drop into the same stand
PLATE_T = 3.0       # solid: the review found a relay core closer than ~2 mm under it holds the cube
                    # too hard to flip, so there is no recess to bring it closer
INLAY = 1.0         # white top layer on the flap cell's uncovered half (thinner reads grey over black)
UNDER = 16.0        # stand: plate underside this high above the table (room to hold a cube under it)
WHITE, BLACK = 1, 2  # filament slots, as in mechanical/


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xcyl(r, x0, x1, y=0.0, z=0.0):
    """Cylinder along x from x0 to x1, centred on (y, z)."""
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)


def vol(w):
    return sum(s.Volume() for s in w.solids().vals()) if w.vals() else 0.0


def overlap(a, b):
    return vol(a.intersect(b))


def halves(body):
    """Split at z = 0: the white part above, the black part below."""
    return body.intersect(box(-60, 60, -60, 60, 0, 60)), body.intersect(box(-60, 60, -60, 60, -60, 0))


def plate(mark_x, mark_y):
    """A cell's floor, top face at z = 0: 40 x 40 x 3 mm. V-notches in the edges mark
    where the relay's core goes: on the line x = mark_x and the line y = mark_y."""
    p = box(-PLATE / 2, PLATE / 2, -PLATE / 2, PLATE / 2, -PLATE_T, 0)
    for x, y in ((mark_x, PLATE / 2), (mark_x, -PLATE / 2), (PLATE / 2, mark_y), (-PLATE / 2, mark_y)):
        notch = (cq.Workplane("XY").rect(2.4, 2.4).extrude(PLATE_T + 0.02)
                 .rotate((0, 0, 0), (0, 0, 1), 45).translate((x, y, -PLATE_T - 0.01)))
        p = p.cut(notch)
    return p


# ---------------------------------------------------------------- hinged flap
T = S + 2 * SKIN                  # 6.7: as thick as the cube needs
R_K = T / 2                       # the hinge edge is a round knuckle
DELTA = HOLE / 2 + 1.2 + S / 2    # cube centre from the hinge: as close as the bore allows
L = 12.0                          # hinge to free edge
WF = 22.0                         # flap length along the hinge
ZA = T / 2 + 0.15                 # axle height above the plate; the flap sags the last 0.15 onto it
CW = 2 * L + 1.0                  # cell width across the hinge
TUN_END = -WF / 2 + CUBE + 0.3    # the tunnel stops here: the cube sits between its end and the end wall
CUBE_X = TUN_END - CUBE / 2       # cube centre along the hinge (the relay goes under it)


def flap():
    """Flap in its own frame: hinge along x through the origin, lying toward -y,
    white side (+z) up. The cube slides into a short tunnel in the -x end face;
    the end wall then keeps it there (it can move 1.1 mm at most, not 9)."""
    body = box(-WF / 2, WF / 2, -L, 0, -T / 2, T / 2).union(xcyl(R_K, -WF / 2, WF / 2))
    body = body.cut(xcyl(HOLE / 2, -WF / 2 - 1, WF / 2 + 1))
    body = body.cut(box(-WF / 2 - 1, TUN_END, -DELTA - S / 2, -DELTA + S / 2, -S / 2, S / 2))
    return body


def flap_at(shape, theta):
    """theta 0: lying on the -y half, white up. 180: on the +y half, black up."""
    return shape.rotate((0, 0, 0), (1, 0, 0), -theta).translate((0, 0, ZA))


def flap_cell():
    """Plate + two end walls with thrust bosses and the axle holes. Returns (cell,
    white inlay): the inlay is the top 1 mm of the plate's +y half, the half left
    showing in the white state."""
    p = plate(CUBE_X, 0.0)
    xw = WF / 2 + END_GAP + BOSS_H
    hw = ZA + math.hypot(DELTA + S / 2, S / 2) + 1.5      # covers the tunnel mouth at every angle
    for s in (1, -1):
        x0, x1 = (xw, xw + WALL_T) if s > 0 else (-xw - WALL_T, -xw)
        bx0, bx1 = (xw - BOSS_H, xw + 0.01) if s > 0 else (-xw - 0.01, -xw + BOSS_H)
        w = box(x0, x1, -CW / 2, CW / 2, -0.01, hw).union(xcyl(BOSS_R, bx0, bx1, 0, ZA))
        p = p.union(w.cut(xcyl(HOLE / 2, -xw - WALL_T - 1, xw + WALL_T + 1, 0, ZA)))
    inlay = box(-xw, xw, 0, CW / 2, -INLAY, 0)
    return p, inlay


def check_flap():
    body = flap()
    assert body.val().isValid() and len(body.solids().vals()) == 1, "flap"
    cell, inlay = flap_cell()
    cell_all = cell.union(inlay)
    assert cell_all.val().isValid() and len(cell_all.solids().vals()) == 1, "flap cell"
    for th in range(0, 181, 5):                          # swings over freely, rests flat at both ends
        assert overlap(cell_all, flap_at(body, th)) < 1e-3, f"flap hits the cell at {th} deg"
    for x in np.arange(-WF / 2 - CUBE / 2 - 0.5, CUBE_X + 0.01, 0.25):   # the cube slides in from the end
        c = box(x - CUBE / 2, x + CUBE / 2, -DELTA - CUBE / 2, -DELTA + CUBE / 2, -CUBE / 2, CUBE / 2)
        assert overlap(body, c) < 1e-4, f"cube catches in the flap at x {x:.1f}"
    gap = END_GAP + BOSS_H                                # flap end to the wall, beside the boss
    out = box(-WF / 2 - gap - 0.1, -WF / 2 - gap - 0.1 + CUBE, -DELTA - CUBE / 2, -DELTA + CUBE / 2, -CUBE / 2, CUBE / 2)
    for th in range(0, 181, 10):                          # ...and can't come back out
        assert overlap(cell, flap_at(out, th)) > 0.05, f"cube could slip out at {th} deg"
    return body, cell, inlay


# ---------------------------------------------------------------- seated rotor
R = 10.0                          # round sides
F = 8.5                           # flats: the axle drops R - F = 1.5 mm as a flat sits down
C = math.sqrt(R * R - F * F)      # half-width of a flat
E = 2.0                           # each cube sits this far off-centre across its face: the coil's lever
LR = 20.0                         # rotor length
LIFT = R + 0.3                    # top of the axle slot: spinning, the round sides clear the plate by 0.3
FACET = 40.0                      # corner facets, degrees from the flat (see rotor())


def rotor():
    """Rotor in its own frame: axle along x, white face (+z) up, black face down.
    The profile is a circle with two flats; next to each flat the round side is
    cut by a 40-degree facet through the flat's edge (overhang <= 50 degrees as it
    prints). A 45-degree facet would print a little better but leaves a 0.27 mm dip
    at 45/135 degrees, a small second resting place; this one leaves 0.10 mm. Two cube tunnels, point-symmetric
    about the axle: the back one (under the black face, y = +E) opens at the -x
    end, the front one (under the white face, y = -E) at the +x end."""
    body = xcyl(R, -LR / 2, LR / 2).intersect(box(-LR, LR, -R - 1, R + 1, -F, F))
    a = math.radians(FACET)
    d = C * math.sin(a) + F * math.cos(a)                  # the facet passes through the flat's edge
    for sgn in (1, -1):                                    # slab |y sin a + z cos a| <= d, and its mirror
        body = body.intersect(box(-LR, LR, -40, 40, -d, d).rotate((0, 0, 0), (1, 0, 0), -sgn * FACET))
    body = body.cut(xcyl(HOLE / 2, -LR, LR))
    body = body.cut(box(-LR / 2 - 1, CUBE / 2 + 0.1, E - S / 2, E + S / 2, -F + SKIN, -F + SKIN + S))
    body = body.cut(box(-CUBE / 2 - 0.1, LR / 2 + 1, -E - S / 2, -E + S / 2, F - SKIN - S, F - SKIN))
    return body


def rotor_at(shape, theta, z):
    """Rotor turned theta about its axle, axle at height z above the plate."""
    return shape.rotate((0, 0, 0), (1, 0, 0), theta).translate((0, 0, z))


def rotor_cell():
    """Plate + two end walls, each with a slot that lets the axle drop until a flat
    sits on the plate and rise until the round sides clear it."""
    p = plate(0.0, E)
    xw = LR / 2 + END_GAP + BOSS_H
    hw = LIFT + R + 1.5                                    # covers the tunnel mouths at every angle

    def stadium(r, x0, x1):
        return (box(x0, x1, -r, r, F - 0.3, LIFT)
                .union(xcyl(r, x0, x1, 0, F - 0.3)).union(xcyl(r, x0, x1, 0, LIFT)))
    for s in (1, -1):
        x0, x1 = (xw, xw + WALL_T) if s > 0 else (-xw - WALL_T, -xw)
        bx0, bx1 = (xw - BOSS_H, xw + 0.01) if s > 0 else (-xw - 0.01, -xw + BOSS_H)
        w = box(x0, x1, -R - 1, R + 1, -0.01, hw).union(stadium(BOSS_R, bx0, bx1))
        p = p.union(w.cut(stadium(HOLE / 2, x0 - 1, x1 + 1)))
    return p


def check_rotor():
    body = rotor()
    assert body.val().isValid() and len(body.solids().vals()) == 1, "rotor"
    a = math.radians(FACET)
    wall = min(R - math.hypot(E + S / 2, F - SKIN),                  # tunnel corner to the round side
               (C * math.sin(a) + F * math.cos(a)) - ((E + S / 2) * math.sin(a) + (F - SKIN) * math.cos(a)))
    assert wall > 0.6, f"tunnel corner only {wall:.2f} mm inside the outline"
    cell = rotor_cell()
    assert cell.val().isValid() and len(cell.solids().vals()) == 1, "rotor cell"
    for th in (0, 180):                                    # sits flat on the plate, either face down
        assert overlap(cell, rotor_at(body, th, F + 0.05)) < 1e-3, f"seated at {th}"
    for th in (-6, 6, 174, 186):                           # and can't turn without lifting
        assert overlap(cell, rotor_at(body, th, F + 0.05)) > 0.01, f"turns without lifting at {th}"
    for th in (45, 135):                                   # no second resting place on the facets
        dip = R + rotor_at(body, th, 0).val().BoundingBox().zmin
        assert dip < 0.15, f"{dip:.2f} mm dip at {th} deg"
    for th in range(0, 360, 10):                           # at the top of the slot it spins freely
        assert overlap(cell, rotor_at(body, th, LIFT)) < 1e-3, f"hits the cell at {th} while lifted"
    for x in np.arange(-LR / 2 - CUBE / 2 - 0.5, 0.11, 0.5):   # the cubes slide in from the ends
        back = box(x - CUBE / 2, x + CUBE / 2, E - CUBE / 2, E + CUBE / 2, -F + SKIN, -F + SKIN + CUBE)
        front = box(-x - CUBE / 2, -x + CUBE / 2, -E - CUBE / 2, -E + CUBE / 2, F - SKIN - CUBE, F - SKIN)
        assert overlap(body, back) < 1e-4 and overlap(body, front) < 1e-4, f"cube catches at x {x:.1f}"
    gap = END_GAP + BOSS_H
    out = box(-LR / 2 - gap - 0.1, -LR / 2 - gap - 0.1 + CUBE, E - CUBE / 2, E + CUBE / 2, -F + SKIN, -F + SKIN + CUBE)
    for th in range(0, 360, 20):                           # ...and can't come back out
        for z in (F + 0.05, LIFT):
            assert overlap(cell, rotor_at(out, th, z)) > 0.05, f"cube could slip out at {th}"
    return body, cell, wall


# ---------------------------------------------------------------- test stand
POCKET = PLATE + 0.5      # the plate drops in with 0.25 mm all round
LIP = 2.0                 # posts stand this far outside the plate
STAND_O = POCKET + 2 * LIP
POST = 6.0                # square corner posts: 4 mm under a plate corner, 2 mm outside it
RING_W, RING_H = 3.0, 1.6  # the ring on the table that ties the posts together


def stand():
    """Four square corner posts on a thin ring. Each plate corner rests on a post, UNDER
    above the table, and a 2.5 mm lip on the post's outer corner keeps the plate in
    place. The sides and the middle are open: a hand with a cube fits underneath, and
    with the stand on its side the relay reaches the plate's underside through the ring.
    Nothing overhangs, so it prints upright with no supports."""
    o = STAND_O / 2
    t = box(-o, o, -o, o, 0, RING_H).cut(box(-o + RING_W, o - RING_W, -o + RING_W, o - RING_W, -1, RING_H + 1))
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((sx * o, sx * (o - POST)))
            y0, y1 = sorted((sy * o, sy * (o - POST)))
            t = t.union(box(x0, x1, y0, y1, 0, UNDER + 2.5))
    return t.cut(box(-POCKET / 2, POCKET / 2, -POCKET / 2, POCKET / 2, UNDER, UNDER + 3))


def spacers():
    """Three spacers for setting the relay's gap in test 3: 1, 2 and 3 mm thick, with
    that many notches on one edge. Together they make any gap from 1 to 6 mm."""
    out = []
    for th in (1.0, 2.0, 3.0):
        sp = box(-8, 8, -7, 7, 0, th)
        for k in range(int(th)):
            sp = sp.cut(box(-6 + k * 2.2, -5 + k * 2.2, -7.01, -6.2, -0.01, th + 0.01))
        out.append((th, sp))
    return out


def check_stand(cells):
    st = stand()
    assert st.val().isValid() and len(st.solids().vals()) == 1, "stand"
    for c in cells:                                        # a cell drops in, on the four posts
        assert overlap(st, c.translate((0, 0, UNDER + PLATE_T + 0.02))) < 1e-3, "cell doesn't fit the stand"
        assert overlap(st, c.translate((0, 0, UNDER + PLATE_T - 0.2))) > 1e-2, "cell isn't held by the posts"
    relay = box(-9.5, 9.5, -8, 8, -30, UNDER - 0.1)       # the relay reaches the plate through the ring
    assert overlap(st, relay) < 1e-3 and overlap(st, relay.rotate((0, 0, 0), (0, 0, 1), 90)) < 1e-3, "relay"
    hand = box(-30, 30, -12, 12, RING_H + 0.1, UNDER - 0.1)   # and a hand gets in from the side
    assert overlap(st, hand) < 1e-3, "no room under the plate"
    return st


# ---------------------------------------------------------------- export
def obj(name, parts, at):
    """parts: [(part name, shape, filament)] -> one 3MF object whose parts keep their
    relative positions, sitting on the bed at (x, y) from its centre."""
    meshes = [(pn, *B.tess(sh), ex) for pn, sh, ex in parts]
    allv = np.vstack([v for _, v, _, _ in meshes])
    lo, hi = allv.min(0), allv.max(0)
    shift = np.array([(lo[0] + hi[0]) / 2 - 128 - at[0], (lo[1] + hi[1]) / 2 - 128 - at[1], lo[2]])
    return dict(name=name, offset=(0, 0, 0),
                parts=[dict(name=pn, vertices=v - shift, triangles=t, extruder=ex) for pn, v, t, ex in meshes])


def export(fl, fcell, inlay, rot, rcell, st):
    os.makedirs(OUT, exist_ok=True)
    fw, fb = halves(fl)
    # each cell and its moving parts on separate plates: together, the parts' white
    # layers and the cell's black walls would need an AMS swap on every layer
    write_3mf(os.path.join(OUT, "flap_cell.3mf"),
              [obj("flap_cell", [("cell", fcell.cut(inlay), BLACK), ("white_half", inlay, WHITE)], (0, 0))],
              title="flap_cell")
    write_3mf(os.path.join(OUT, "flaps.3mf"), [
        obj("flap_1", [("white", fw, WHITE), ("black", fb, BLACK)], (0, -15)),
        obj("flap_2", [("white", fw, WHITE), ("black", fb, BLACK)], (0, 15))], title="flaps")
    rw, rb = halves(rot)
    write_3mf(os.path.join(OUT, "rotor_cell.3mf"), [obj("rotor_cell", [("cell", rcell, BLACK)], (0, 0))],
              title="rotor_cell")
    write_3mf(os.path.join(OUT, "rotors.3mf"), [
        obj("rotor_1", [("white", rw, WHITE), ("black", rb, BLACK)], (0, -14)),
        obj("rotor_2", [("white", rw, WHITE), ("black", rb, BLACK)], (0, 14))], title="rotors")
    write_3mf(os.path.join(OUT, "test_stand.3mf"),
              [obj("test_stand", [("stand", st, BLACK)], (-16, 0))]
              + [obj(f"spacer_{th:.0f}mm", [(f"spacer_{th:.0f}mm", sp, BLACK)], (24, -18 + k * 18))
                 for k, (th, sp) in enumerate(spacers())], title="test_stand")


# ---------------------------------------------------------------- renders
def render(fl, fcell, inlay, rot, rcell, st):
    """Iso renders of each prototype in the stand, through mechanical/render/render.mjs."""
    os.makedirs(RENDERS, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="proto_render_")
    z0 = UNDER + PLATE_T                                   # cell frame -> stand frame

    def stl(shape, name):
        cq.exporters.export(shape, os.path.join(tmp, name + ".stl"), tolerance=0.03, angularTolerance=0.15)
        return name + ".stl"

    common = [dict(stl=stl(st, "stand"), color="#3a3a3e")]
    fw, fb = halves(fl)
    axle_f = xcyl(0.35, -WF / 2 - END_GAP - BOSS_H - WALL_T - 2, WF / 2 + END_GAP + BOSS_H + WALL_T + 2)
    for name, th in (("flap_prototype", 55), ("flap_prototype_rest", 0)):
        items = common + [
            dict(stl=stl(fcell.cut(inlay), "fcell"), color="#2b2b2e", pos=[0, 0, z0]),
            dict(stl=stl(inlay, "finlay"), color="#f1efe7", pos=[0, 0, z0]),
            dict(stl=stl(flap_at(fw, th), f"fw{th}"), color="#f1efe7", pos=[0, 0, z0]),
            dict(stl=stl(flap_at(fb, th), f"fb{th}"), color="#1d1d1f", pos=[0, 0, z0]),
            dict(stl=stl(axle_f.translate((0, 0, ZA)), "faxle"), color="#c9773a", metal=0.5, pos=[0, 0, z0])]
        _render(tmp, name, items, [60, 120, 95], [0, 0, UNDER])
    rw, rb = halves(rot)
    axle_r = xcyl(0.35, -LR / 2 - END_GAP - BOSS_H - WALL_T - 2, LR / 2 + END_GAP + BOSS_H + WALL_T + 2)
    items = common + [
        dict(stl=stl(rcell, "rcell"), color="#2b2b2e", pos=[0, 0, z0]),
        dict(stl=stl(rotor_at(rw, 0, F + 0.05), "rw"), color="#f1efe7", pos=[0, 0, z0]),
        dict(stl=stl(rotor_at(rb, 0, F + 0.05), "rb"), color="#1d1d1f", pos=[0, 0, z0]),
        dict(stl=stl(axle_r.translate((0, 0, F + 0.05)), "raxle"), color="#c9773a", metal=0.5, pos=[0, 0, z0])]
    _render(tmp, "seated_rotor_prototype", items, [70, 120, 100], [0, 0, UNDER + 3])


def _render(tmp, name, items, cam, target):
    scene = dict(width=1400, height=1000, camera=dict(pos=cam, target=target, fov=30, up=[0, 0, 1]),
                 items=items, light=[-200, -300, 600], shadowSize=80)
    f = os.path.join(tmp, name + ".json")
    json.dump(scene, open(f, "w"))
    subprocess.run(["node", RENDER, f, os.path.join(RENDERS, name + ".png")], check=True)


def main():
    fl, fcell, inlay = check_flap()
    print(f"flap: {T:.1f} mm thick, {L:.0f} mm hinge to edge, {WF:.0f} mm long; cube centre "
          f"{DELTA:.1f} mm from the hinge, {CUBE_X:.1f} mm along it; swings clear, cube slides in and can't fall out")
    rot, rcell, wall = check_rotor()
    print(f"seated rotor: {2 * R:.0f} mm round, flats {2 * C:.1f} mm wide and {2 * F:.0f} mm apart, {LR:.0f} mm long; "
          f"axle drops {R - F:.1f} mm to sit down; cubes {E:.0f} mm off-centre, {wall:.2f} mm wall at the "
          f"tunnel corner; sits flat, can't turn without lifting, spins clear when lifted")
    st = check_stand([fcell.union(inlay), rcell])
    print(f"stand: {vol(st) / 1000:.1f} cm3; both cells drop in; a hand fits under the plate, the relay reaches it")
    export(fl, fcell, inlay, rot, rcell, st)
    print("written to", OUT)
    if RENDER_TOO:
        render(fl, fcell, inlay, rot, rcell, st)
        print("renders in", RENDERS)


if __name__ == "__main__":
    main()
