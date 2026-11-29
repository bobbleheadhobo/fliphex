"""
Fliphex v2 parametric CAD (CadQuery). Every number comes from v2/params.yaml.

Coordinates (display frame): x along a row (= rotor axle), y up, z toward the
viewer. Rotor axles sit at z = 0. A module's cell (col i, row j) is centred at
x = (i+0.5)*pitch_x, y = (j+0.5)*pitch_y, with row 0 at the BOTTOM in CAD.

Run `python3 build.py` to export everything.
"""
import math
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import params as params_mod  # noqa: E402

P = params_mod.load()
PX, MOD, COIL, D = P["pixel"], P["module"], P["coil"], P["derived"]


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


# ------------------------------------------------------------------ rotor
def octagon_prism(circumradius, length, sides):
    """Prism along x, facets centred on +/-y and +/-z."""
    return (cq.Workplane("YZ").transformed(rotate=(0, 0, 180.0 / sides))
            .polygon(sides, 2 * circumradius).extrude(length / 2, both=True))


def arc_slot_x(x_face, r_mid, width, a0_deg, a1_deg, depth):
    """Arc groove cut into a face at x = x_face (extends toward -x).
    Angles in the y-z plane from +y toward +z."""
    ro, ri = r_mid + width / 2, r_mid - width / 2
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    am = 0.5 * (a0 + a1)
    pt = lambda r, a: (r * math.cos(a), r * math.sin(a))
    wp = (cq.Workplane("YZ", origin=(x_face, 0, 0))
          .moveTo(*pt(ro, a0)).threePointArc(pt(ro, am), pt(ro, a1))
          .lineTo(*pt(ri, a1)).threePointArc(pt(ri, am), pt(ri, a0)).close())
    return wp.extrude(-depth)


def _hollow_rotor():
    """Octagonal shell with its two end caps, in rotor-local coordinates."""
    Rc, L, n = PX["rotor_circumradius"], D["rotor_len"], PX["rotor_sides"]
    Rin = Rc - PX["shell_t"] / math.cos(math.pi / n)
    return octagon_prism(Rc, L, n).cut(octagon_prism(Rin, L - 2 * PX["cap_t"], n))


def _cut_axle_and_stop(body):
    """Axle bore, then the stop groove on the +x end cap and its entry notch.
    The frame's stop boss sits at world angle -90 deg (behind the axle); the
    rotor turns between theta = +stop and 180 - stop. The notch lets the boss
    slide in when the rotor is pushed straight back into the frame in its ON
    orientation (theta = +stop, boss at local angle phib - stop)."""
    Rc, L = PX["rotor_circumradius"], D["rotor_len"]
    body = body.cut(cq.Workplane("YZ").circle((PX["axle_d"] + PX["axle_clear_rotor"]) / 2).extrude(L, both=True))
    st = PX["stop_angle_deg"]
    phib = -90.0
    half = math.degrees(math.asin((PX["stop_boss_d"] / 2) / PX["stop_radius"]))
    body = body.cut(arc_slot_x(L / 2, PX["stop_radius"], PX["stop_groove_w"],
                               phib - (180 - st) - half, phib - st + half, PX["stop_groove_depth"]))
    r0 = PX["stop_radius"] - PX["stop_groove_w"] / 2
    notch_len = Rc + 0.5 - r0
    return body.cut(cq.Workplane("YZ", origin=(L / 2, 0, 0)).transformed(rotate=(0, 0, phib - st))
                    .center(r0 + notch_len / 2, 0).rect(notch_len, PX["stop_groove_w"]).extrude(-PX["stop_groove_depth"]))


def _split(body):
    """(local z > 0, local z < 0): the ON-face and OFF-face sides of a rotor."""
    big = 4 * PX["rotor_circumradius"]
    return (body.intersect(_box(-big, big, -big, big, 0, big)),
            body.intersect(_box(-big, big, -big, big, -big, 0)))


def rotor():
    """One-piece rotor (the print-pause fallback). Returns (white, black)
    solids in rotor-local coordinates. Local +z is the face that shows when
    the pixel is ON (white); the magnets lie along local z. Rotating about +x
    by theta: state ON rests at theta=+stop, OFF at 180-stop (magnetic
    detents at 0/180, stops preload the rotor)."""
    Rc, L, n = PX["rotor_circumradius"], D["rotor_len"], PX["rotor_sides"]
    cap = PX["cap_t"]
    body = _hollow_rotor()
    mx = PX["magnet_x"]
    bore_r = (PX["magnet_d"] + PX["magnet_fit"]) / 2
    tube_r = bore_r + PX["magnet_tube_wall"]
    inner = D["rotor_flat_to_flat"] / 2 - PX["shell_t"]   # inner face of the front/back facets
    # a solid post across the rotor (supports itself while printing) with a
    # pocket at each end for a disc; each pocket is open at a print pause
    # and the next layers close it
    post = cq.Workplane("XY").center(mx, 0).circle(tube_r).extrude(inner, both=True)
    body = body.union(post.intersect(octagon_prism(Rc, L, n)))
    # axle hub ring inside each end cap is the cap itself; add a thin hub tube
    # so the axle bore has 2 mm of bearing length per side
    hub_len = 2.0
    for s in (-1, 1):
        hub = (cq.Workplane("YZ", origin=(s * (L / 2 - cap - hub_len / 2), 0, 0))
               .circle(PX["axle_d"] / 2 + 0.9).extrude(hub_len / 2, both=True))
        body = body.union(hub)
    # lighten the end caps: four windows between the hub and the stop ring
    rw0, rw1 = PX["axle_d"] / 2 + 1.1, PX["stop_radius"] - PX["stop_groove_w"] / 2 - 0.45
    if rw1 - rw0 > 0.6:
        for s in (-1, 1):
            for q in range(4):
                a0, a1 = q * 90 + 12, q * 90 + 78
                if s > 0 and q == 3:
                    continue        # keep the quadrant behind the stop groove solid
                win = arc_slot_x(L / 2 if s > 0 else -L / 2 + cap, (rw0 + rw1) / 2, rw1 - rw0, a0, a1, cap + 0.01)
                body = body.cut(win)
    # magnet pockets
    for s in (1, -1):
        pocket = (cq.Workplane("XY").center(mx, 0).circle(bore_r).extrude(-s * (PX["magnet_l"] + 0.1))
                  .translate((0, 0, s * inner)))
        body = body.cut(pocket)
    return _split(_cut_axle_and_stop(body))


def rotor_halves(join=None):
    """Two-piece rotor (decisions 30-31): the ON half (local z > 0, the face
    that shows when the dot is on) and the OFF half (z < 0), split on the
    plane through the axle where the colour changes. Outside it is the same
    rotor as rotor(). Each half prints face-down in any colour, with no pause,
    and the disc goes into a shallow pocket on the inside of the face skin
    after printing (a drop of CA glue first), exactly where rotor() puts it.

    Kept light (inertia sets the pulse width): no posts from skin to skin.
    The pocket is a short collar on the skin; two pins on small blocks at the
    -x end cap (one each side of the axle, so the rotor stays balanced) fit
    sockets in the OFF half; the -x end cap is spokes; and 45-degree cones on
    the inside of both end caps give the axle 2.4 mm of bearing per side.
    Every overhang is 45 degrees or a short bridge, so the halves print
    without supports. Returns (on_half, off_half) in rotor-local coordinates.

    join="axle" (decision 34, on trial against the glued pins): the axle holds
    the halves together. Each half owns the middle of one end cap, around the
    axle hole (the ON half at -x, the OFF half at +x), and a ring around the
    axle just inside the other end cap, so with the axle threaded through,
    each half is held at both ends; slide the axle out and they come apart.
    The face skins and the end caps' rims still split along the colour line,
    so neither face shows the other colour. The rings replace the bearing
    cones; the pins stay, as a light fit that keeps the halves lined up while
    the rotor goes into the frame."""
    join = join or PX.get("rotor_join", "pins")
    axle_lock = join == "axle"
    L, n = D["rotor_len"], PX["rotor_sides"]
    t, cap = PX["shell_t"], PX["cap_t"]
    Rin = PX["rotor_circumradius"] - t / math.cos(math.pi / n)
    body = _hollow_rotor()
    mx = PX["magnet_x"]
    bore_r = (PX["magnet_d"] + PX["magnet_fit"]) / 2
    wall = PX["magnet_tube_wall"]
    inner = D["rotor_flat_to_flat"] / 2 - t
    xc = L / 2 - cap                                   # inner face of each end cap
    # -x end cap as spokes: four windows between the bearing cone and the rim
    rw0, rw1 = 3.0, Rin - 0.7
    for q in range(4):
        body = body.cut(arc_slot_x(-L / 2 + cap, (rw0 + rw1) / 2, rw1 - rw0, q * 90 + 20, q * 90 + 70, cap + 0.01))
    # bearing cones (45 deg) on the inside of both caps (the axle-lock rings
    # take their place)
    hub_l, hub_r0 = 1.4, 1.2 + 1.4
    for s_ in (() if axle_lock else (1, -1)):
        cone = cq.Solid.makeCone(hub_r0, 1.2, hub_l, pnt=cq.Vector(s_ * xc, 0, 0), dir=cq.Vector(-s_, 0, 0))
        body = body.union(cq.Workplane("XY").add(cone))
    # magnet tunnels on the inside of each face skin (decision 33): the magnet
    # slides in along the axle from the open end (toward the rotor's middle)
    # to the closed end, right over the coil. The roof holds it against the
    # skin and the walls hold it sideways, so it needs no glue; on the coil
    # side the core's pull keeps it centred.
    cube = PX.get("magnet_shape", "disc") == "cube"
    hw = bore_r                                        # half-width of the slot
    gap = PX["magnet_l"] + 0.1                         # slot height
    roof, entry = PX.get("tunnel_roof_t", 0.6), PX.get("tunnel_entry", 0.5)
    x_in = mx - bore_r - entry                         # open end
    cavities = []
    for s_ in (1, -1):
        z_skin = s_ * inner
        zlo, zhi = sorted((z_skin, z_skin - s_ * (gap + roof)))
        body_t = _box(x_in, mx, -hw - wall, hw + wall, zlo, zhi)
        cav_lo, cav_hi = sorted((z_skin, z_skin - s_ * gap))
        cav = _box(x_in - 0.01, mx, -hw, hw, cav_lo, cav_hi)
        if cube:                                       # square closed end
            body_t = body_t.union(_box(mx, mx + bore_r + wall, -hw - wall, hw + wall, zlo, zhi))
            cav = cav.union(_box(mx, mx + bore_r, -hw, hw, cav_lo, cav_hi))
        else:                                          # round closed end, like the disc
            body_t = body_t.union(cq.Workplane("XY").center(mx, 0).circle(bore_r + wall).extrude(zhi - zlo).translate((0, 0, zlo)))
            cav = cav.union(cq.Workplane("XY").center(mx, 0).circle(bore_r).extrude(cav_hi - cav_lo).translate((0, 0, cav_lo)))
        body = body.union(body_t).cut(cav)
        cavities.append(cav)
    # pin blocks on the -x cap: a 45-degree wedge on each side of the axle, in both halves
    py = PX["pin_y"]
    bw, bd = 2.8, 2.6                                  # block width (y), depth at the cap (z)
    for sz in (1, -1):
        for sy in (1, -1):
            wedge = (cq.Workplane("XZ").polyline([(-xc, 0), (-xc + bd, 0), (-xc, sz * bd)]).close()
                     .extrude(bw / 2, both=True).translate((0, sy * py, 0)))
            body = body.union(wedge)
    # axle bore, stop groove and entry notch, as in rotor()
    body = _cut_axle_and_stop(body)
    if axle_lock:
        on, off = _axle_lock_split(body, xc, inner, cavities)
    else:
        on, off = _split(body)
    pd, ph, fit = PX["pin_d"], PX["pin_h"], PX["pin_fit"]
    xp = -xc + 0.9                                     # pins near the cap, where the wedge is deepest
    for sy in (1, -1):
        on = on.union(cq.Workplane("XY").center(xp, sy * py).circle(pd / 2).extrude(-ph))
        off = off.cut(cq.Workplane("XY").center(xp, sy * py).circle((pd + fit) / 2).extrude(-(ph + 0.3))
                      .translate((0, 0, 0.01)))
    return on, off


def _axle_lock_split(body, xc, inner, cavities, r_own=2.9, clr=0.15, ring_r=1.4, ring_l=1.4, gap=0.2, web=2.0):
    """Split for join="axle": the ON half gets the middle (r < r_own, the
    spoke hub) of the -x end cap and a ring around the axle just inside the +x
    cap; the OFF half the reverse. The other half is cut back by clr around
    each hub, and each ring stops gap short of the cap, so the halves still
    close straight along z. Each ring stands on a web as wide as its 45 deg
    tangents (it prints on the web without supports); the magnet tunnels are
    cut again so no web blocks them."""
    L = D["rotor_len"]
    big = 4 * PX["rotor_circumradius"]
    zpos, zneg = _box(-big, big, -big, big, 0, big), _box(-big, big, -big, big, -big, 0)

    def hub(x0, r):
        return cq.Workplane("YZ", origin=(x0 - 0.01, 0, 0)).circle(r).extrude(L / 2 - xc + 0.02)
    on = body.intersect(zpos).cut(hub(xc, r_own + clr)).union(body.intersect(hub(-L / 2, r_own)))
    off = body.intersect(zneg).cut(hub(-L / 2, r_own + clr)).union(body.intersect(hub(xc, r_own)))
    ax_r = (PX["axle_d"] + PX["axle_clear_rotor"]) / 2
    for half, s_, sz in ((0, 1, 1), (1, -1, -1)):      # ON: ring at +x, web up; OFF: ring at -x, web down
        x0 = s_ * (xc - gap) - (ring_l if s_ > 0 else 0)
        ring = cq.Workplane("YZ", origin=(x0, 0, 0)).circle(ring_r).extrude(ring_l)
        zlo, zhi = sorted((sz * ring_r * 0.7, sz * inner))
        ring = ring.union(_box(x0, x0 + ring_l, -web / 2, web / 2, zlo, zhi))
        ring = ring.cut(cq.Workplane("YZ").circle(ax_r).extrude(L, both=True))
        for cav in cavities:
            ring = ring.cut(cav)
        if half == 0:
            on = on.union(ring)
        else:
            off = off.union(ring)
    return on, off


# ------------------------------------------------------------------ frame
def frame(rows=None, cols=None):
    """Egg-crate frame that sits on the coil PCB. Column walls carry the axles
    and stop bosses; row ribs stay behind the swept circles. Edge walls/ribs
    are half thickness so two modules side by side look like one."""
    rows = rows or MOD["rows"]
    cols = cols or MOD["cols"]
    px, py = PX["pitch_x"], PX["pitch_y"]
    W, H = cols * px, rows * py
    z0, zf = D["pcb_front_z"], MOD["wall_front_z"]
    zr = MOD["rib_top_z"]
    wt, rt = MOD["wall_t"], MOD["rib_t"]
    z_behind = -(PX["rotor_circumradius"] + 0.5)   # behind every swept circle
    # the edge stiffeners hang from the edge walls and ribs and stop short of
    # the PCB, so the row/column drivers and resistors along the edges are free
    zs = z0 + MOD["stiffener_lift"]
    sr = MOD["stiffener_r"]
    parts = []
    for k in range(cols + 1):
        x = k * px
        if k == 0:
            parts.append(_box(0, wt / 2, 0, H, z0, zf))
            parts.append(_box(0, 3.0, 0, H, zs, z_behind))          # stiffener behind rotors
        elif k == cols:
            parts.append(_box(W - wt / 2, W, 0, H, z0, zf))
            parts.append(_box(W - sr, W, 0, H, zs, z_behind))       # coil is close on this side
        else:
            parts.append(_box(x - wt / 2, x + wt / 2, 0, H, z0, zf))
    for j in range(rows + 1):
        y = j * py
        if j == 0:
            parts.append(_box(0, W, 0, rt / 2, z0, zr))
            parts.append(_box(0, W, 0, 2.0, zs, z_behind))
        elif j == rows:
            parts.append(_box(0, W, H - rt / 2, H, z0, zr))
            parts.append(_box(0, W, H - 2.0, H, zs, z_behind))
        else:
            parts.append(_box(0, W, y - rt / 2, y + rt / 2, z0, zr))
    f = parts[0]
    for p in parts[1:]:
        f = f.union(p, clean=False)
    # screw bosses under the hole cells (shared rule with the PCB generator:
    # params.hole_cells). They sit in each cell's free "left zone" under the
    # rotor, so their tops stay below the swept circle, and a web ties each
    # boss to the wall on its left.
    zb = -(PX["rotor_circumradius"] + COIL["gap"] + 0.15)
    pts = boss_points(rows, cols)
    for (x, y) in pts:
        f = f.union(cq.Workplane("XY").center(x, y).circle(MOD["boss_d"] / 2).extrude(zb - z0).translate((0, 0, z0)), clean=False)
        xw = (round(x / px - 0.5) + 0.5) * px - px / 2       # wall on the cell's left
        f = f.union(_box(xw, x, y - 0.6, y + 0.6, z0, zb), clean=False)
    f = f.clean()
    for (x, y) in pts:
        f = f.cut(cq.Workplane("XY").center(x, y).circle(MOD["boss_hole_d"] / 2).extrude(zb - z0 - 0.8).translate((0, 0, z0)))
    # axle holes through every wall
    for j in range(rows):
        yc = (j + 0.5) * py
        f = f.cut(cq.Workplane("YZ", origin=(-1, 0, 0)).center(yc, 0)
                  .circle((PX["axle_d"] + PX["axle_clear_wall"]) / 2).extrude(W + 2))
    # stop bosses on the -x face of walls 1..cols (behind the axle)
    for k in range(1, cols + 1):
        xface = k * px - wt / 2
        for j in range(rows):
            yc = (j + 0.5) * py
            b = (cq.Workplane("YZ", origin=(xface, 0, 0)).center(yc, -PX["stop_radius"])
                 .circle(PX["stop_boss_d"] / 2).extrude(-PX["stop_boss_h"]))
            f = f.union(b, clean=False)
    return f.clean()


def boss_points(rows, cols):
    """Screw points in CAD coordinates (y up). Same cells as the PCB holes:
    hole at (cell_x - 4.0, cell_y) in PCB coordinates (y down)."""
    px, py = PX["pitch_x"], PX["pitch_y"]
    H = rows * py
    hx, hy = params_mod.CELL["hole"]
    pts = []
    for (c, r) in params_mod.hole_cells(rows, cols):
        x = (c + 0.5) * px + hx
        y_pcb = (r + 0.5) * py + hy
        pts.append((x, H - y_pcb))
    return pts


# ------------------------------------------------------------------ joiners & mounting
def joiner(thick=3.0):
    """Plate across a seam on the PCB backs. The PCB holes nearest a seam are
    11.5 mm (left/top module) and 18.5 mm (right/bottom module) from the edge,
    so the two M3 holes are 30 mm apart and the plate is not symmetric about
    the seam - the arrow on it points at the right/bottom module."""
    s = 30.0
    j = cq.Workplane("XY").box(s + 10, 12.0, thick).edges("|Z").fillet(2.0)
    j = j.faces(">Z").workplane().pushPoints([(-s / 2, 0), (s / 2, 0)]).hole(3.3)
    arrow = cq.Workplane("XY").polyline([(-2, -2.5), (3, 0), (-2, 2.5)]).close().extrude(0.6).translate((4 - 0.5, 0, thick / 2))
    return j.union(arrow)


def _profile_x(points_yz, width):
    """Extrude a closed (y, z) polygon symmetrically along x."""
    return cq.Workplane("YZ").polyline(points_yz).close().extrude(width / 2, both=True)


CLEAT_T = 12.0      # cleat thickness off the wall
STANDOFF = 22.0     # PCB back to cleat front (room for headers and cables)


def hanger(width=24.0, plate=4.0):
    """French-cleat hook for a module's top joiner holes. Profile in (y, z):
    y up, z from the PCB back (z=0) toward the wall. The hook's lower face
    is a 45 degree bevel that drops behind the wall cleat's matching bevel.
    Print it lying on its side (the profile flat on the plate)."""
    z1, z2 = STANDOFF, STANDOFF + CLEAT_T
    base = _profile_x([(-15, 0), (15, 0), (15, plate), (-15, plate)], width)
    post = _profile_x([(7, plate), (15, plate), (15, z1), (7, z1)], width)
    hook = _profile_x([(-5, z1), (-5 - CLEAT_T, z2), (3, z2), (15, z1)], width)
    h = base.union(post).union(hook)
    # M3 hole through the base plate (into a joiner hole of the module)
    h = h.cut(cq.Workplane("XY").circle(1.65).extrude(plate + 1).translate((0, 0, -0.5)))
    return h


def cleat(length=240.0):
    """Wall cleat (print it lying on its wall face, or cut 3/4" board at 45).
    Profile in (y, z): z=0 faces the module, z=CLEAT_T is the wall; the top is
    a 45 degree bevel falling toward the wall. Countersunk screw holes."""
    h = 40.0
    t = CLEAT_T
    c = _profile_x([(0, 0), (0, t), (h - t, t), (h, 0)], length)
    for i in range(4):
        x = -length / 2 + 25 + i * (length - 50) / 3
        hole = cq.Workplane("XY").center(x, 14).circle(2.25).extrude(t + 2).translate((0, 0, -1))
        sink = cq.Workplane("XY").center(x, 14).circle(4.5).workplane(offset=2.5).circle(2.25).loft().translate((0, 0, -0.01))
        c = c.cut(hole).cut(sink)
    return c


# ------------------------------------------------------------------ test fixtures
COLLAR_H, COLLAR_T = 2.0, 0.8     # coil-base collars: height above the PCB plane, wall
PAD_SLOT = (1.0, 3.4, 1.0)         # lead slot under each coil pad: |x| from, |x| to, half-width in y


def _pad_slots(cx, cy, z_lo, z_hi):
    x0, x1, hy = PAD_SLOT
    return [_box(cx + s * x0 if s > 0 else cx - x1, cx + x1 if s > 0 else cx - x0, cy - hy, cy + hy, z_lo, z_hi)
            for s in (1, -1)]


def coil_base(rows=3, cols=3):
    """Stands in for the PCB in the 3x3 test block: a plate with a CD54 pocket
    under every cell. The coil stands on a shim in the pocket (1.0 mm shim =
    design height: coil bottom at the PCB plane) and a collar around the pocket
    holds it sideways. Slots under the two pad ends take the soldered leads
    out the back, so a wired coil sits as flat as an unwired one; tape the
    leads at the back to hold a wired coil down, and glue the unwired ones.
    Screw holes match the frame bosses."""
    px, py = PX["pitch_x"], PX["pitch_y"]
    W, H = cols * px, rows * py
    t = 4.0
    z0 = D["pcb_front_z"]
    b = _box(0, W, 0, H, z0 - t, z0)
    # pocket = nominal body + 0.45 mm: fits the CD54's +-0.3 mm size tolerance
    bx, by = COIL["body_x"] + 0.45, COIL["body_y"] + 0.45
    xmax = W - MOD["stiffener_r"] - 0.3        # keep clear of the frame's right stiffener
    for i in range(cols):
        for j in range(rows):
            cx, cy = (i + 0.5) * px + PX["magnet_x"], (j + 0.5) * py
            collar = _box(cx - bx / 2 - COLLAR_T, min(cx + bx / 2 + COLLAR_T, xmax),
                          cy - by / 2 - COLLAR_T, cy + by / 2 + COLLAR_T, z0 - 0.01, z0 + COLLAR_H)
            b = b.union(collar)
            # pocket: the shim sits on its floor 1.0 mm below the PCB plane
            b = b.cut(_box(cx - bx / 2, cx + bx / 2, cy - by / 2, cy + by / 2, z0 - 1.0, z0 + COLLAR_H + 0.01))
            # lead channels out the back: one under each pad end, one in the centre
            for s in _pad_slots(cx, cy, z0 - t - 0.5, z0 + 0.01):
                b = b.cut(s)
            b = b.cut(cq.Workplane("XY").center(cx, cy).circle(1.2).extrude(t + 1).translate((0, 0, z0 - t - 0.5)))
    for (x, y) in boss_points(rows, cols):
        b = b.cut(cq.Workplane("XY").center(x, y).circle(1.7).extrude(t + 2).translate((0, 0, z0 - t - 1)))
    return b


def shim(t):
    """Coil-height shim for the test pockets (1.0 mm = design height), with the
    same lead slots under the pad ends as the base."""
    s = cq.Workplane("XY").box(COIL["body_x"], COIL["body_y"], t, centered=(True, True, False))
    s = s.cut(cq.Workplane("XY").circle(1.0).extrude(t))
    for sl in _pad_slots(0, 0, -0.1, t + 0.1):
        s = s.cut(sl)
    return s


def fit_coupon():
    """Tolerance coupon: axle holes (wall fit) and rotor bores for 1.0 mm rod
    and 1.75 mm filament, magnet bores. Print, try the parts, then update
    params.yaml (axle_clear_*, magnet_fit)."""
    c = cq.Workplane("XY").box(60, 24, 4, centered=False)
    xs = [6 + i * 8 for i in range(7)]
    rod = [PX["axle_d"] + d for d in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)]
    fil = [1.75 + d for d in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)]
    mag = [PX["magnet_d"] + d for d in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)]
    for x, r in zip(xs, rod):
        c = c.cut(cq.Workplane("XY").center(x, 5).circle(r / 2).extrude(4))
    for x, r in zip(xs, fil):
        c = c.cut(cq.Workplane("XY").center(x, 12).circle(r / 2).extrude(4))
    for x, r in zip(xs, mag):
        c = c.cut(cq.Workplane("XY").center(x, 19).circle(r / 2).extrude(4).translate((0, 0, 1.0)))
    # index notches along the edge: 1 notch = smallest
    for n, x in enumerate(xs):
        for k in range(n + 1):
            c = c.cut(_box(x - 2.5 + k * 0.9, x - 2.0 + k * 0.9, 0, 1.2, 3.4, 4.01))
    # two upright fins with HORIZONTAL holes, the way the real bores print:
    # fin A is as thick as the rotor hub (2.0 mm: rotor bore), fin B as thick
    # as a frame wall (0.8 mm: wall holes). Same sizes as row 1, same notches.
    wall_t = MOD["wall_t"]
    for (y0, th) in ((24.0, 2.0), (27.0, wall_t)):
        fin = _box(0, 60, y0, y0 + th, 0, 10)
        for x, r in zip(xs, rod):
            fin = fin.cut(cq.Workplane("XZ").center(x, 7.0).circle(r / 2).extrude(th, both=True)
                          .translate((0, y0 + th / 2, 0)))
        c = c.union(fin)
    for x0 in (0, 58):          # end tabs tie the thin fin to the thick one
        c = c.union(_box(x0, x0 + 2, 24.0, 27.0 + wall_t, 0, 10))
    return c
