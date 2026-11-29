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


def _cut_axle_and_stop(body, bore_d=None):
    """Axle bore, then the stop groove on the +x end cap and its entry notch.
    The frame's stop boss sits at world angle -90 deg (behind the axle); the
    rotor turns between theta = +stop and 180 - stop. The notch lets the boss
    slide in when the rotor is pushed straight back into the frame in its ON
    orientation (theta = +stop, boss at local angle phib - stop)."""
    Rc, L = PX["rotor_circumradius"], D["rotor_len"]
    bore_d = bore_d or PX["axle_d"] + PX["axle_clear_rotor"]
    body = body.cut(cq.Workplane("YZ").circle(bore_d / 2).extrude(L, both=True))
    # 45 deg countersink on both end caps: before the rod is in, a rotor rests on
    # its stop boss and its far end hangs up to ~0.75 mm low; the cone leads the rod in
    rs = PX.get("bore_sink_d", bore_d) / 2
    if rs > bore_d / 2:
        for s_ in (1, -1):
            depth = rs - bore_d / 2 + 0.01
            cone = cq.Solid.makeCone(rs + 0.01, bore_d / 2, depth + 0.01,
                                     pnt=cq.Vector(s_ * (L / 2 + 0.01), 0, 0), dir=cq.Vector(-s_, 0, 0))
            body = body.cut(cq.Workplane("XY").add(cone))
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
    and the disc slides into a low tunnel on the inside of the face skin
    after printing, exactly where rotor() puts it.

    Kept light (inertia sets the pulse width): no posts from skin to skin.
    Two pins on small blocks at the -x end cap (one each side of the axle, so
    the rotor stays balanced) fit sockets in the OFF half, and 45-degree cones
    on the inside of both end caps give the axle 2.4 mm of bearing per side.
    Both end caps are solid: windows in the -x cap would leave the pin
    blocks' lowest edges, as printed, in mid-air (the slicer's "floating
    regions").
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
    body = _hollow_rotor()
    mx = PX["magnet_x"]
    bore_r = (PX["magnet_d"] + PX["magnet_fit"]) / 2
    wall = PX["magnet_tube_wall"]
    inner = D["rotor_flat_to_flat"] / 2 - t
    xc = L / 2 - cap                                   # inner face of each end cap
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
    gap = PX["magnet_l"] + PX.get("tunnel_clear", 0.1)  # slot height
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
    bw, bd = 2.8, 3.4                                  # block width (y), depth at the cap (z): holds the socket
    for sz in (1, -1):
        for sy in (1, -1):
            wedge = (cq.Workplane("XZ").polyline([(-xc, 0), (-xc + bd, 0), (-xc, sz * bd)]).close()
                     .extrude(bw / 2, both=True).translate((0, sy * py, 0)))
            body = body.union(wedge)
    # axle bore, stop groove and entry notch, as in rotor(). Split between the
    # halves (pins join), the bore prints as two stepped half-grooves that close
    # it up, so it is cut larger; the axle-lock's bores are whole circles.
    body = _cut_axle_and_stop(body, None if axle_lock else PX["axle_d"] + PX.get("axle_clear_split", PX["axle_clear_rotor"]))
    if axle_lock:
        on, off = _axle_lock_split(body, xc, inner, cavities)
    else:
        on, off = _split(body)
    pd, ph, fit = PX["pin_d"], PX["pin_h"], PX["pin_fit"]
    xp = -xc + 1.2                                     # pins near the cap, where the wedge is deepest
    for sy in (1, -1):
        on = on.union(cq.Workplane("XY").center(xp, sy * py).circle(pd / 2).extrude(-ph))
        off = off.cut(cq.Workplane("XY").center(xp, sy * py).circle((pd + fit) / 2).extrude(-(ph + 0.1))
                      .translate((0, 0, 0.01)))
    return on, off


def _axle_lock_split(body, xc, inner, cavities, r_own=2.9, clr=0.15, ring_r=1.4, ring_l=1.4, gap=0.2, web=2.0):
    """Split for join="axle": the ON half gets the middle (r < r_own) of
    the -x end cap and a ring around the axle just inside the +x
    cap; the OFF half the reverse. The other half is cut back by clr around
    each hub, and each ring stops gap short of the cap, so the halves still
    close straight along z. Each ring stands on a web as wide as its 45 deg
    tangents (it prints on the web without supports); the magnet tunnels are
    cut again so no web blocks them."""
    L = D["rotor_len"]
    big = 4 * PX["rotor_circumradius"]
    zpos, zneg = _box(-big, big, -big, big, 0, big), _box(-big, big, -big, big, -big, 0)

    def hub(x0, r, extra=0.0):
        return cq.Workplane("YZ", origin=(x0 - 0.01, 0, 0)).circle(r).extrude(L / 2 - xc + 0.02 + extra)
    on = body.intersect(zpos).cut(hub(xc, r_own + clr)).union(body.intersect(hub(-L / 2, r_own)))
    # the OFF half's pin blocks stand right beside the ON hub: cut them back by gap
    off = body.intersect(zneg).cut(hub(-L / 2, r_own + clr, gap)).union(body.intersect(hub(xc, r_own)))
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
    et = max(wt / 2, MOD.get("edge_t", wt / 2))       # edge walls: one printable line
    z_behind = -(PX["rotor_circumradius"] + 0.5)   # behind every swept circle
    # the edge stiffeners hang from the edge walls and ribs and stop short of
    # the PCB, so the row/column drivers and resistors along the edges are free
    zs = z0 + MOD["stiffener_lift"]
    sr = MOD["stiffener_r"]
    parts = []
    for k in range(cols + 1):
        x = k * px
        if k == 0:
            parts.append(_box(0, et, 0, H, z0, zf))
            parts.append(_box(0, 3.0, 0, H, zs, z_behind))          # stiffener behind rotors
        elif k == cols:
            parts.append(_box(W - et, W, 0, H, z0, zf))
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
        f = f.cut(cq.Workplane("XY").center(x, y).circle(MOD["boss_hole_d"] / 2)
                  .extrude(zb - z0 - MOD.get("boss_cap", 0.8)).translate((0, 0, z0)))
    # axle holes through every wall
    for j in range(rows):
        yc = (j + 0.5) * py
        f = f.cut(cq.Workplane("YZ", origin=(-1, 0, 0)).center(yc, 0)
                  .circle((PX["axle_d"] + PX["axle_clear_wall"]) / 2).extrude(W + 2))
    # stop bosses on the -x face of walls 1..cols (behind the axle)
    # (the edge wall is et - wt/2 thicker than half a wall: its bosses are that
    # much shorter, so every boss tip sits at the same place in its cell)
    for k in range(1, cols + 1):
        edge = k == cols
        xface = k * px - (et if edge else wt / 2)
        h = PX["stop_boss_h"] - ((et - wt / 2) if edge else 0.0)
        for j in range(rows):
            f = f.union(_stop_boss(xface, (j + 0.5) * py, -PX["stop_radius"], h), clean=False)
    return f.clean()


def _stop_boss(xface, y, z, h=None):
    """Stop boss on a wall face at x = xface, pointing -x: a cylinder with a 45
    degree chamfer on its tip, so it rides over a small step where the rotor's
    groove crosses the colour seam."""
    r, h = PX["stop_boss_d"] / 2, h or PX["stop_boss_h"]
    c = min(PX.get("stop_boss_chamfer", 0.0), r - 0.1, h - 0.1)
    boss = cq.Solid.makeCylinder(r, h - c + 0.01, pnt=cq.Vector(xface + 0.01, y, z), dir=cq.Vector(-1, 0, 0))
    if c > 0:
        boss = boss.fuse(cq.Solid.makeCone(r, r - c, c, pnt=cq.Vector(xface - (h - c), y, z), dir=cq.Vector(-1, 0, 0)))
    return cq.Workplane("XY").add(boss)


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
    """Plate across a seam on the PCB backs: two M3 holes 30 mm apart, one in
    each module's hole nearest the seam. It fits either way round."""
    s = 30.0
    j = cq.Workplane("XY").box(s + 10, 12.0, thick).edges("|Z").fillet(2.0)
    return j.faces(">Z").workplane().pushPoints([(-s / 2, 0), (s / 2, 0)]).hole(3.3)


def _profile_x(points_yz, width):
    """Extrude a closed (y, z) polygon symmetrically along x."""
    return cq.Workplane("YZ").polyline(points_yz).close().extrude(width / 2, both=True)


CLEAT_T = 12.0      # cleat thickness off the wall
STANDOFF = 22.0     # PCB back to cleat front (room for headers and cables)


def hanger(width=24.0, plate=3.0):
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


def standoff(width=24.0, plate=3.0):
    """Foot for the bottom row's free joiner holes: it holds the wall's lower
    edge as far off the wall as the hooks hold the top (the board backs stay
    parallel to the wall, and the headers and C1 can't touch it). Print it
    lying on its side, like the hanger."""
    zw = STANDOFF + CLEAT_T
    base = _profile_x([(-15, 0), (15, 0), (15, plate), (-15, plate)], width)
    post = _profile_x([(7, plate), (15, plate), (15, zw), (7, zw)], width)
    foot = _profile_x([(-3, zw - 3.0), (15, zw - 3.0), (15, zw), (-3, zw)], width)
    st = base.union(post).union(foot)
    return st.cut(cq.Workplane("XY").circle(1.65).extrude(plate + 1).translate((0, 0, -0.5)))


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
    et = max(MOD["wall_t"] / 2, MOD.get("edge_t", MOD["wall_t"] / 2))
    for i in range(cols):
        # 0.4 mm from the wall on the collar's right (the frame drops over nine collars at once)
        xwall = (i + 1) * px - (et if i == cols - 1 else MOD["wall_t"] / 2) - 0.4
        for j in range(rows):
            cx, cy = (i + 0.5) * px + PX["magnet_x"], (j + 0.5) * py
            collar = _box(cx - bx / 2 - COLLAR_T, min(cx + bx / 2 + COLLAR_T, xmax, xwall),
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
        # counterbore from the back: an M3 x 6 then reaches 3 mm into the frame boss
        b = b.cut(cq.Workplane("XY").center(x, y).circle(3.25).extrude(1.01).translate((0, 0, z0 - t - 0.01)))
    return b


def shim(t):
    """Coil-height shim for the test pockets (1.0 mm = design height), with the
    same lead slots under the pad ends as the base."""
    s = cq.Workplane("XY").box(COIL["body_x"], COIL["body_y"], t, centered=(True, True, False))
    # centre hole r 1.2: it overlaps the slots' inner ends (at r 1.0 it only touched
    # them, pinching the plate to zero thickness along a line)
    s = s.cut(cq.Workplane("XY").circle(1.2).extrude(t))
    for sl in _pad_slots(0, 0, -0.1, t + 0.1):
        s = s.cut(sl)
    return s


def _notches(shape, x, y_edge, n, z_top, step=0.9):
    """n small index notches at x on the y = y_edge edge (1 notch = smallest)."""
    for k in range(n):
        shape = shape.cut(_box(x - 2.0 + k * step, x - 1.5 + k * step, y_edge - 0.01, y_edge + 1.2, z_top - 0.6, z_top + 0.01))
    return shape


def fit_coupon():
    """Tolerance coupon: every clearance that decides whether the parts fit,
    printed the way the real part prints. Try the parts, then update params.yaml.
      fins (sideways holes, like the real bores): A = rotor bore (2 mm thick),
        B = frame wall (wall_t), C = edge wall (edge_t, must print solid) with a
        stop boss on it; 7 sizes each, 1 notch = smallest   -> axle_clear_rotor/_wall
      M3 boss as on the frame (hole depth = 3.85 mm)          -> screw_board fits
      magnet tunnels on a 0.45 mm skin, 3 sizes               -> magnet_fit, tunnel_clear
      one pin and three sockets                               -> pin_fit
      two blocks with split bores (pins rotor), 3 sizes       -> axle_clear_split"""
    xs = [6 + i * 8 for i in range(7)]
    rod = [PX["axle_d"] + d for d in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)]
    wall_t = MOD["wall_t"]
    et = max(wall_t / 2, MOD.get("edge_t", wall_t / 2))
    # ---- fins on a base plate
    c = _box(0, 64, 0, 9, 0, 2)
    for x in xs:
        c = _notches(c, x, 0.0, xs.index(x) + 1, 2.0)
    for (y0, th) in ((1.0, 2.0), (4.0, wall_t), (6.0, et)):
        fin = _box(0, 64, y0, y0 + th, 0, 10)
        for x, r in zip(xs, rod):
            fin = fin.cut(cq.Workplane("XZ").center(x, 7.0).circle(r / 2).extrude(th, both=True)
                          .translate((0, y0 + th / 2, 0)))
        c = c.union(fin)
    for x0 in (0, 62):          # end tabs tie the thin fins to the thick one
        c = c.union(_box(x0, x0 + 2, 1.0, 6.0 + et, 0, 10))
    # a stop boss on the edge-wall fin, pointing +y like a frame boss points into its cell
    r, h = PX["stop_boss_d"] / 2, PX["stop_boss_h"]
    ch = min(PX.get("stop_boss_chamfer", 0.0), r - 0.1, h - 0.1)
    boss = cq.Solid.makeCylinder(r, h - ch + 0.01, pnt=cq.Vector(59.0, 6.0 + et - 0.01, 6.0), dir=cq.Vector(0, 1, 0))
    if ch > 0:
        boss = boss.fuse(cq.Solid.makeCone(r, r - ch, ch, pnt=cq.Vector(59.0, 6.0 + et + h - ch, 6.0), dir=cq.Vector(0, 1, 0)))
    c = c.union(cq.Workplane("XY").add(boss))
    # M3 boss, hole as deep as the frame's
    hb = 3.85 + MOD.get("boss_cap", 0.5)
    m3 = cq.Workplane("XY").center(70, 4.5).circle(MOD["boss_d"] / 2).extrude(hb)
    m3 = m3.cut(cq.Workplane("XY").center(70, 4.5).circle(MOD["boss_hole_d"] / 2).extrude(3.85).translate((0, 0, hb - 3.85)))
    c = c.union(_box(62, 74, 0, 9, 0, 2)).union(m3)
    # ---- magnet tunnels on a skin as thin as the rotor's, open toward -y
    skin, wall, roof = PX["shell_t"], PX["magnet_tube_wall"], PX.get("tunnel_roof_t", 0.6)
    md, ml = PX["magnet_d"], PX["magnet_l"]
    t = _box(0, 30, 12, 22, 0, skin)
    for k, (fw, fh) in enumerate(((0.20, 0.25), (0.30, 0.40), (0.40, 0.55))):
        x, w, h = 6 + k * 9, md + fw, ml + fh
        body = _box(x - w / 2 - wall, x + w / 2 + wall, 13, 13 + md + 2.0 + wall, skin, skin + h + roof)
        body = body.cut(_box(x - w / 2, x + w / 2, 12.99, 13 + md + 2.0, skin - 0.01, skin + h))
        t = _notches(t.union(body), x, 22.0 - 1.2, k + 1, skin + 0.01, step=0.9)
    t = t.union(_box(0, 30, 21, 22, 0, 2.0))          # a rib so the thin skin stays flat
    c = c.union(t)
    # ---- one pin (as on the ON half) and three sockets (as in the OFF half)
    pd, ph = PX["pin_d"], PX["pin_h"]
    pin = _box(0, 8, 26, 32, 0, 1.2).union(cq.Workplane("XY").center(4, 29).circle(pd / 2).extrude(ph).translate((0, 0, 1.2)))
    sock = _box(12, 36, 26, 32, 0, 2.0)
    for k, fit in enumerate((0.20, 0.30, 0.40)):
        x = 16 + k * 8
        sock = sock.cut(cq.Workplane("XY").center(x, 29).circle((pd + fit) / 2).extrude(ph + 0.1).translate((0, 0, 2.0 - ph - 0.1 + 0.01)))
        sock = _notches(sock, x, 26.0, k + 1, 2.0)
    c = c.union(pin).union(sock)
    # ---- two blocks with half-bores on top (put them face to face, push the rod through)
    for y0 in (36.0, 44.0):
        blk = _box(0, 24, y0, y0 + 6, 0, 3.0)
        for k, d in enumerate((PX["axle_d"] + 0.25, PX["axle_d"] + 0.35, PX["axle_d"] + 0.45)):
            x = 5 + k * 7
            blk = blk.cut(cq.Workplane("XZ").center(x, 3.0).circle(d / 2).extrude(6.02, both=False)
                          .translate((0, y0 + 6.01, 0)))
            blk = _notches(blk, x, y0, k + 1, 3.0)
        c = c.union(blk)
    return c