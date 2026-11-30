"""Real-size hinged flap (decisions 40-42), parametric from params.yaml `flap:`.

Display frame as in flipflaps_cad: x across a row, y up, z toward the viewer. Here
z = 0 is the top of the base the flaps lie on. Cell (i, j) is a square of side
PITCH centred at ((i + 0.5) PITCH, (j + 0.5) PITCH). Its hinge runs up the cell's
centre line at height ZA, on a rod carried by fins at the cell's top and bottom
edges. In the white state the flap lies on the cell's left half, white side up,
and the right half of the base is white; in the black state it lies on the right
half, black side up, and the left half (black) shows.

One disc magnet per flap, magnetised through its thickness, sits next to the
hinge in a slot that opens at the hinge edge: it slides in past the bore line,
and the rod then keeps it in. The coil stands under the hinge, under the disc in
both states, COIL_GAP below the base top.
"""
import math

import cadquery as cq

import flipflaps_cad as F

P, PX, COIL = F.P, F.PX, F.COIL
FL = P["flap"]
box = F._box

PITCH = FL["pitch"]
T = FL["thickness"]
R_K = T / 2                                        # knuckle radius
REACH = FL["reach"]
ROD = PX["axle_d"]
BORE = ROD + PX["axle_clear_rotor"]
FIN_HOLE = ROD + PX["axle_clear_wall"]
FIN_T, FIN_GAP = FL["fin_t"], FL["fin_gap"]
BOSS_R, BOSS_H = FL["boss_d"] / 2, FL["boss_h"]
LF = PITCH - FIN_T - 2 * (FIN_GAP + BOSS_H)        # flap length along the hinge
ZA = R_K + 0.05                                    # hinge height: the flap sags the last 0.05 onto the base
FIN_R = R_K + 0.4                                  # fin: round top this far round the rod
COIL_GAP = FL["coil_gap"]
SKIN = FL["base_skin"]
INLAY = FL["inlay"]
DISCS = {"3x1": (3.0, 1.0), "2x1": (2.0, 1.0)}

# the 3x3 test block (Stage 0)
MARGIN = 6.5                                       # base beyond the cells: room for the corner screws
BASE_T = 2.0                                       # base plate; pockets from below leave SKIN over each coil
POCKET = (COIL["body_x"] + 0.6, COIL["body_y"] + 0.6)
ZP = -(COIL_GAP + COIL["body_h"])                  # coil bottom at design height: stands in for the PCB front
CB_T = 4.0                                         # coil base plate below ZP
RIM_T = 2.4
SCREW_IN = 3.2                                     # corner screw centre from the block's outer edge
COLLAR_H, COLLAR_T = F.COLLAR_H, F.COLLAR_T


def ycyl(r, y0, y1, x=0.0, z=0.0):
    """Cylinder along y from y0 to y1, centred on (x, z)."""
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def zcyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def disc_size(disc=None):
    return DISCS[disc or FL["disc"]]


def delta(disc=None):
    """Disc centre to the hinge axis, with the disc pushed home: as close as the rod allows."""
    d, _ = disc_size(disc)
    return ROD / 2 + FL["disc_play"] + d / 2


def disc_slot(disc=None):
    """Slot for one disc, lying flat at mid-thickness: from outside the knuckle, along -x
    past the bore line, to a round end that puts the disc centre at -delta."""
    d, l = disc_size(disc)
    w, h = d + PX["magnet_fit"], l + PX["tunnel_clear"]
    dl = delta(disc)
    return box(-dl, R_K + 1, -w / 2, w / 2, -h / 2, h / 2).union(zcyl(w / 2, -h / 2, h / 2, x=-dl))


def flap(disc=None):
    """One flap in its own frame: hinge along y through the origin, lying toward -x,
    white side (+z) up, black side down."""
    body = box(-REACH, 0, -LF / 2, LF / 2, -T / 2, T / 2).union(ycyl(R_K, -LF / 2, LF / 2))
    body = body.cut(ycyl(BORE / 2, -LF / 2 - 1, LF / 2 + 1))
    return body.cut(disc_slot(disc))


def flap_at(shape, theta, i=0, j=0):
    """theta 0: lying on the cell's left half, white up; 180: on the right half, black up."""
    return shape.rotate((0, 0, 0), (0, 1, 0), theta).translate(((i + 0.5) * PITCH, (j + 0.5) * PITCH, ZA))


def fin(x, y, faces):
    """A rod support on the hinge line at x, centred on the cell edge y. faces: which
    sides get a thrust boss, (+1, -1) for an interior fin."""
    f = box(x - FIN_R, x + FIN_R, y - FIN_T / 2, y + FIN_T / 2, -0.01, ZA)
    f = f.union(ycyl(FIN_R, y - FIN_T / 2, y + FIN_T / 2, x, ZA))
    for s in faces:
        y0 = y + s * FIN_T / 2
        f = f.union(ycyl(BOSS_R, min(y0, y0 + s * BOSS_H) - (0.01 if s > 0 else 0),
                         max(y0, y0 + s * BOSS_H) + (0.01 if s < 0 else 0), x, ZA))
    return f.cut(ycyl(FIN_HOLE / 2, y - FIN_T, y + FIN_T, x, ZA))


def outline(nx, ny):
    return -MARGIN, nx * PITCH + MARGIN, -MARGIN, ny * PITCH + MARGIN


def screw_points(nx, ny):
    x0, x1, y0, y1 = outline(nx, ny)
    return [(x, y) for x in (x0 + SCREW_IN, x1 - SCREW_IN) for y in (y0 + SCREW_IN, y1 - SCREW_IN)]


def block(nx=3, ny=3):
    """The test block's base: a plate whose top is the display base, with a fin at both
    ends of every hinge, a pocket from below over every coil, and clearance holes for
    the corner screws. Returns (black part, white inlay). Prints plate-down."""
    x0, x1, y0, y1 = outline(nx, ny)
    b = box(x0, x1, y0, y1, -BASE_T, 0)
    for i in range(nx):
        hx = (i + 0.5) * PITCH
        for j in range(ny + 1):
            faces = (1,) if j == 0 else (-1,) if j == ny else (1, -1)
            b = b.union(fin(hx, j * PITCH, faces))
        for j in range(ny):
            cy = (j + 0.5) * PITCH
            b = b.cut(box(hx - POCKET[0] / 2, hx + POCKET[0] / 2, cy - POCKET[1] / 2, cy + POCKET[1] / 2,
                          -BASE_T - 0.01, -SKIN))
    for x, y in screw_points(nx, ny):
        b = b.cut(zcyl(1.7, -BASE_T - 1, 1, x, y))
    inlay = None
    for i in range(nx):
        hx = (i + 0.5) * PITCH
        s = box(hx, (i + 1) * PITCH, 0, ny * PITCH, -INLAY, 0)
        inlay = s if inlay is None else inlay.union(s)
    inlay = inlay.cut(b.intersect(box(x0, x1, y0, y1, 0, 10)))      # nothing under the fins changes
    return b.cut(inlay), inlay


def coil_base(nx=3, ny=3):
    """Stands in for the PCB under the test block: a plate with a CD54 pocket under every
    hinge (the coil on a shim, 1.0 mm = design height, a collar round it, its leads out
    the back), and a rim up to the block's underside with a boss for each corner screw."""
    x0, x1, y0, y1 = outline(nx, ny)
    b = box(x0, x1, y0, y1, ZP - CB_T, ZP)
    rim = box(x0, x1, y0, y1, ZP - 0.01, -BASE_T).cut(box(x0 + RIM_T, x1 - RIM_T, y0 + RIM_T, y1 - RIM_T, ZP - 1, 0))
    b = b.union(rim)
    for x, y in screw_points(nx, ny):
        b = b.union(zcyl(3.0, ZP - 0.01, -BASE_T, x, y))
        b = b.cut(zcyl(1.3, ZP - 2.0, 0, x, y))                    # M3 self-tap, 6 mm deep
    bx, by = COIL["body_x"] + 0.45, COIL["body_y"] + 0.45           # fits the CD54's +-0.3 mm tolerance
    for i in range(nx):
        for j in range(ny):
            cx, cy = (i + 0.5) * PITCH, (j + 0.5) * PITCH
            b = b.union(box(cx - bx / 2 - COLLAR_T, cx + bx / 2 + COLLAR_T, cy - by / 2 - COLLAR_T,
                            cy + by / 2 + COLLAR_T, ZP - 0.01, ZP + COLLAR_H))
            b = b.cut(box(cx - bx / 2, cx + bx / 2, cy - by / 2, cy + by / 2, ZP - 1.0, ZP + COLLAR_H + 0.01))
            for s in F._pad_slots(cx, cy, ZP - CB_T - 0.5, ZP + 0.01):
                b = b.cut(s)
            b = b.cut(zcyl(1.2, ZP - CB_T - 0.5, ZP + 0.01, cx, cy))
    return b


def coil_body(i, j, dh=0.0):
    """A CD54 as a box (with the height tolerance dh), standing on its design plane."""
    cx, cy = (i + 0.5) * PITCH, (j + 0.5) * PITCH
    return box(cx - COIL["body_x"] / 2, cx + COIL["body_x"] / 2, cy - COIL["body_y"] / 2, cy + COIL["body_y"] / 2,
               ZP, ZP + COIL["body_h"] + dh)
