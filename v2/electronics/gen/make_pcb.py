"""Generate the Fliphex coil/driver PCB with KiCad's pcbnew API.

  /usr/bin/python3.12 make_pcb.py --rows 16 --cols 16 --out ../pcb/module_16x16
  /usr/bin/python3.12 make_pcb.py --rows 4  --cols 4  --strip 38 --out ../pcb/block_4x4

Steps: place parts (pixel matrix on a fixed grid, drivers/IO packed into the
free "left zone" of cells or into the bottom strip), pre-route and lock the
matrix, export Specctra DSN, autoroute the rest with Freerouting, read the
SES back, pour GND, save. DRC + fab outputs: see fab.sh.
"""
import argparse, math, os, re, subprocess, sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import params as PM  # noqa: E402
import circuit  # noqa: E402

P = PM.load()
PX = P["pixel"]
FP_ROOT = "/usr/share/kicad/footprints"
LOCAL_LIB = os.path.join(HERE, "..", "lib", "fliphex.pretty")
FREEROUTING = os.environ.get("FREEROUTING_JAR", "/tmp/claude-0/freerouting/freerouting-2.4.1-executable.jar")
mm = pcbnew.FromMM

# ------------------------------------------------------------- cell geometry
COIL_X = PX["magnet_x"]          # coil centre offset in the cell (under the magnet)
PAD_DX = 2.15                    # CD54 pads at +/-2.15 mm, 1.8 x 3.6 mm (verify vs supplier drawing)
D_Y = 4.6                        # diodes above/below the coil
VIA_COL = (-0.6, 0.0)            # coil pad1 -> column bus via
N_X = COIL_X + PAD_DX + 1.25     # N net vertical on B.Cu
BUS_COL_X = -1.2                 # column bus on B.Cu
BUS_Y = 6.4                      # SET (-) / RST (+) buses on F.Cu
W_BUS, W_LOC = 0.8, 0.5
VIA_D, VIA_DRILL = 0.6, 0.3


def make_coil_footprint():
    os.makedirs(LOCAL_LIB, exist_ok=True)
    path = os.path.join(LOCAL_LIB, "L_CD54.kicad_mod")
    body_x, body_y = P["coil"]["body_x"], P["coil"]["body_y"]
    txt = f"""(footprint "L_CD54" (version 20221018) (generator pcbnew)
  (layer "F.Cu")
  (descr "CD54 5.8x5.2 mm unshielded drum inductor. Pads per typical CD54 land pattern - VERIFY against the supplier drawing")
  (attr smd)
  (fp_text reference "REF**" (at 0 -3.6) (layer "F.SilkS") (effects (font (size 0.6 0.6) (thickness 0.1))))
  (fp_text value "CD54" (at 0 3.6) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))
  (fp_rect (start {-body_x/2} {-body_y/2}) (end {body_x/2} {body_y/2}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
  (fp_circle (center 0 0) (end 2.6 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
  (fp_rect (start {-body_x/2-0.25} {-body_y/2-0.25}) (end {body_x/2+0.25} {body_y/2+0.25}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_line (start -1.0 {-body_y/2-0.1}) (end 1.0 {-body_y/2-0.1}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start -1.0 {body_y/2+0.1}) (end 1.0 {body_y/2+0.1}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (pad "1" smd rect (at {-PAD_DX} 0) (size 1.8 3.6) (layers "F.Cu" "F.Paste" "F.Mask"))
  (pad "2" smd rect (at {PAD_DX} 0) (size 1.8 3.6) (layers "F.Cu" "F.Paste" "F.Mask"))
)
"""
    open(path, "w").write(txt)


def load_fp(name):
    lib, fp = name.split(":")
    d = LOCAL_LIB if lib == "fliphex" else os.path.join(FP_ROOT, lib + ".pretty")
    f = pcbnew.FootprintLoad(d, fp)
    if f is None:
        raise RuntimeError("footprint not found: " + name)
    return f


# ------------------------------------------------------------- slot packing
GROUP_LAYOUT = {
    # relative to the slot centre: (ref prefix order, dx, dy, rot)
    "row": [("QS", -0.9, -3.95, 0), ("RS", -0.9, -1.2, 0), ("KS", 2.3, -3.0, 90),
            ("KR", 2.3, 3.0, 90), ("QR", -0.9, 3.95, 0), ("RR", -0.9, 1.2, 0)],
    # each MOSFET with its pull resistor standing beside it, two rows packed to
    # the top of the zone (y = -5.7..+1.8): the band y = +1.9..+5.7 stays free,
    # in line with the horizontal channel through the pixel cells (the old
    # four-high stack closed it at every column driver)
    "col": [("QH", -0.85, -3.85, 0), ("RH", 2.0, -3.85, 90), ("QL", -0.85, -0.05, 0), ("RL", 2.0, -0.05, 90)],
    # every chip's 100 nF sits next to its VCC pin (the chips are turned so the
    # VCC pin faces the free end of the zone; decap_orient() turns each cap so
    # its +5V pad faces that pin)
    # (the 595's cap sits under VCC pin 16, clear of pin 15's escape)
    "reg": [("U", -0.2, -1.3, 270), ("CU", 2.35, 4.15, 90)],
    "buf": [("UB", -0.85, -0.73, 0), ("CB", 1.95, -1.13, 90), ("RP", -0.8, 1.72, 0)],
    "out": [("RO", 0.0, 0.0, 0)],
    "gate": [("UG", 0.0, -1.4, 270), ("CG", 1.75, 4.0, 90)],
    "lim": [("RLS", 0.0, -4.9, 0), ("CL1", 0.0, -3.0, 0), ("RLIM", 0.0, -0.5, 0), ("DLIM", 0.0, 2.6, 0),
            ("CL2", 0.0, 4.75, 0)],
    "jin": [("J1", -1.27, -3.81, 0)], "jout": [("J2", -1.27, -3.81, 0)],
    "pwr": [("J3", 0.0, -2.54, 90)], "bulk": [("C1", 0.0, -1.75, 90)],
    "dec": [("C", 0.0, 0.0, 0)],
}
# 16x16 (pinwheel) boards keep the registers' outputs (pins 1-7) facing the
# zone's open end: turned the 4x4 way, the column registers' gate lines could
# not escape in the 16x16's tighter cells. The 100 nF then sits ~6 mm from
# VCC pin 16, tied to it through the +5V and GND planes (4x4: within 2 mm).
REG_WHEEL = [("U", 0.0, -1.3, 90), ("CU", 0.0, 4.2, 0)]


def cell_center(c, r):
    return ((c + 0.5) * PX["pitch_x"], (r + 0.5) * PX["pitch_y"])


def zone_center(c, r):
    x0, x1, y0, y1 = PM.CELL["left_zone"]
    cx, cy = cell_center(c, r)
    return (cx + (x0 + x1) / 2, cy + (y0 + y1) / 2)


def plan(rows, cols, strip):
    parts, nets, info = circuit.build(rows, cols)
    holes = set(PM.hole_cells(rows, cols))
    free = {(c, r) for c in range(cols) for r in range(rows)} - holes
    slot_of = {}
    W, H = cols * PX["pitch_x"], rows * PX["pitch_y"]

    def take(target, pred=lambda s: True, pool=None):
        pool = free if pool is None else pool
        cand = [s for s in pool if pred(s)]
        if not cand:
            raise RuntimeError("out of slots")
        best = min(cand, key=lambda s: (zone_center(*s)[0] - target[0]) ** 2 + (zone_center(*s)[1] - target[1]) ** 2)
        pool.discard(best)
        return best

    centers = {}
    wheel = circuit.pinwheel(rows, cols)
    for r in range(rows):
        if wheel and r >= rows // 2:
            # right edge: a row driver can tap its full-width bus in any column,
            # so step inwards past a screw-boss cell
            c = cols - 1 if (cols - 1, r) in free else cols - 2
            s = (c, r)
        else:
            s = (0, r)
        free.discard(s)
        slot_of[("row", r)] = zone_center(*s)
    for c in range(cols):
        top = wheel and c >= cols // 2
        tgt = zone_center(c, 0 if top else rows - 1)
        s = take(tgt)
        slot_of[("col", c)] = zone_center(*s)
    # strip slots (test blocks): virtual zones below the cell area
    strip_slots = set()
    if strip > 0:
        nx = int(W // 7.0)
        ny = int((strip - 1.0) // 12.4)
        for i in range(nx):
            for j in range(ny):
                strip_slots.add(("S", i, j))
    def strip_center(s):
        _, i, j = s
        nx = int(W // 7.0)
        return (W / nx * (i + 0.5), H + 0.6 + 12.4 * (j + 0.5))
    no_big = set()

    def neighbours(s):
        if s[0] == "S":
            _, i, j = s
            return {("S", i + di, j + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1)}
        c, r = s
        return {(c + di, r + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1)}

    def take_any(target, big=False):
        pool = strip_slots if strip_slots else free
        cand = [s for s in pool if not (big and s in no_big)]
        if not cand:
            raise RuntimeError("out of slots")
        ctr = strip_center if strip_slots else (lambda s: zone_center(*s))
        best = min(cand, key=lambda s: (ctr(s)[0] - target[0]) ** 2 + (ctr(s)[1] - target[1]) ** 2)
        pool.discard(best)
        if big:
            no_big.update(neighbours(best))
        return ctr(best)

    # registers next to the drivers they feed (cells or strip, whichever is nearer)
    B = info["bits"]
    per, cr = B["per_group"], B["col_regs"]
    def take_near(target):
        cands = [("cell", s, zone_center(*s)) for s in free] + [("strip", s, strip_center(s)) for s in strip_slots]
        kind, s, ctr = min(cands, key=lambda c: (c[2][0] - target[0]) ** 2 + (c[2][1] - target[1]) ** 2)
        (free if kind == "cell" else strip_slots).discard(s)
        return ctr
    for k, (kind, first) in enumerate(B["regs"]):
        if kind.startswith("col"):   # column register: drives column drivers first .. first+7
            pts = [slot_of[("col", c)] for c in range(first, min(cols, first + 8))]
        else:                        # row register
            pts = [slot_of[("row", r)] for r in range(first, min(rows, first + 8))]
        tx = sum(p[0] for p in pts) / len(pts)
        ty = sum(p[1] for p in pts) / len(pts)
        slot_of[("reg", k)] = take_near((tx, ty))
    # control cluster (connectors, buffers, gating, limiter): on small boards
    # next to the corner; on large boards a few cells in from it, so the
    # corner keeps room for the row and column drivers and registers that
    # meet there (FHX_IO_CELL="c,r" overrides)
    if circuit.pinwheel(rows, cols):
        io_c, io_r = 1, (rows * 5) // 8      # lower left edge: between the chain's ends
    else:
        io_c, io_r = (1, rows - 2) if rows * cols <= 64 else (4, rows - 5)
    if os.environ.get("FHX_IO_CELL"):
        io_c, io_r = (int(v) for v in os.environ["FHX_IO_CELL"].split(","))
    io_target = (PX["pitch_x"] * (io_c + 0.5), PX["pitch_y"] * (io_r + 0.5))
    for g in [("jin",), ("jout",), ("pwr",), ("bulk",), ("gate",), ("lim",)] + [("buf", i) for i in range(6)] + [("out", i) for i in range(5)] + [("dec", i) for i in range(16)]:
        slot_of[g] = None
    # buffers two per slot, outputs five per slot
    for g in [("jin",), ("jout",), ("pwr",), ("bulk",)]:
        slot_of[g] = take_any(io_target, big=True)
    for g in [("gate",), ("lim",)]:
        slot_of[g] = take_any(io_target)
    for i in range(0, 6, 2):
        c = take_any(io_target)
        slot_of[("buf", i)] = (c[0], c[1] - 2.6)
        slot_of[("buf", i + 1)] = (c[0], c[1] + 2.6)
    c = take_any(io_target)
    for i in range(5):
        slot_of[("out", i)] = (c[0], c[1] - 4.4 + 2.2 * i)
    ndec = len([p for p in parts if p.kind == "c10u"])
    for i in range(ndec):
        tgt = (W * (i + 0.5) / ndec, H / 2)
        slot_of[("dec", i)] = take_any(tgt)
    # assign positions
    for p in parts:
        g = p.group
        if g[0] == "pix":
            continue
        base = slot_of[g]
        kind = g[0]
        lay = REG_WHEEL if (kind == "reg" and wheel and os.environ.get("FHX_REG_WHEEL", "1") == "1") else GROUP_LAYOUT[kind]
        for (pref, dx, dy, rot) in lay:
            if re.match(pref + r"\d", p.ref) or p.ref == pref:
                p.pos = (base[0] + dx, base[1] + dy)
                p.rot = rot
                break
        if p.pos is None:
            raise RuntimeError("no layout for " + p.ref)
    return parts, nets, info, holes


# ------------------------------------------------------------- board build
def _pad(f, num):
    for pd in f.Pads():
        if pd.GetNumber() == str(num):
            return pd
    raise KeyError(num)


def _xy(item):
    p = item.GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def decap_orient(fps):
    """Turn each 100 nF so its +5V pad is the one nearest its chip's VCC pin."""
    pairs = [(r, "U" + r[2:], 16) for r in fps if re.match(r"CU\d", r)]
    pairs += [(r, "UB" + r[2:], 5) for r in fps if re.match(r"CB\d", r)]
    pairs += [("CG1", "UG1", 14)] if "CG1" in fps else []   # (CL2, the cluster's 10 uF, has no single pin)
    for cap, ic, pin in pairs:
        c, vcc = fps[cap], _xy(_pad(fps[ic], pin))
        def dist():
            x, y = _xy(_pad(c, 1))
            return math.hypot(x - vcc[0], y - vcc[1])
        d0 = dist()
        c.SetOrientationDegrees(c.GetOrientationDegrees() + 180)
        if dist() > d0:
            c.SetOrientationDegrees(c.GetOrientationDegrees() + 180)


def add_labels(b, fps, W, Ht):
    """Back-side silkscreen (the side you solder and wire on): IN/OUT on the
    two headers with every pin's signal, +5V/GND at the power terminal, and a
    title. Mirrored so it reads correctly from the back."""
    def keepout(x0, y0, x1, y1):
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetLayer(pcbnew.B_Cu)
        z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ol = z.Outline()
        ol.NewOutline()
        for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(mm(x), mm(y))
        b.Add(z)

    def text(s, x, y, size=0.8):
        # keep vias out from under the text so it stays legible (tracks are fine)
        w = 1.0 * size * len(s) + 0.3
        keepout(x - w / 2, y - size / 2 - 0.25, x + w / 2, y + size / 2 + 0.25)
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s)
        t.SetLayer(pcbnew.B_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15 if size < 1.0 else 0.2))
        t.SetMirrored(True)
        b.Add(t)
    names = {p: n.strip("{}") for p, n in circuit.HDR_PINS.items()}
    width = lambda s, size: 1.0 * size * len(s) + 0.3     # stroke-font box, generous
    for ref, title in (("J1", "J1 IN (ESP32)"), ("J2", "J2 OUT (next)")):
        f = fps[ref]
        pads = [(int(pd.GetNumber()),) + _xy(pd) for pd in f.Pads()]
        cx = sum(p[1] for p in pads) / len(pads)
        top = min(p[2] for p in pads)
        for num, x, y in pads:
            side = -1 if x < cx else 1
            # clear of the header's silk outline (1.33 mm outside the pin)
            text(names[num], x + side * (1.33 + 0.3 + width(names[num], 0.8) / 2), y)
        text(title, cx, top - 2.8, 1.0)
    # power terminal: labels beyond the ends of its pad row (outside its body)
    f = fps["J3"]
    pads = {int(pd.GetNumber()): _xy(pd) for pd in f.Pads()}
    (x1, y1), (x2, y2) = pads[1], pads[2]
    ux, uy = x2 - x1, y2 - y1
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    text("+5V", x1 - ux * 4.0, y1 - uy * 4.0, 1.0)
    text("GND", x2 + ux * 4.0, y2 + uy * 4.0, 1.0)
    text("5 V ONLY", x2 + ux * 5.7, y2 + uy * 5.7, 0.8)


def copper_layers(rows, cols):
    """4 layers with a GND plane (In1) and a +5V plane (In2) for every board
    (decisions 22 and 27: on 2 layers the 4x4 board's +5V tracks dropped ~1 V
    during a 4-coil pulse). FHX_LAYERS overrides."""
    if os.environ.get("FHX_LAYERS"):
        return int(os.environ["FHX_LAYERS"])
    return 4


def build_board(rows, cols, strip, out):
    make_coil_footprint()
    parts, nets, info, holes = plan(rows, cols, strip)
    W, H = cols * PX["pitch_x"], rows * PX["pitch_y"]
    Ht = H + strip
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    nlay = copper_layers(rows, cols)
    ds.SetCopperLayerCount(nlay)
    b.SetCopperLayerCount(nlay)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinClearance = mm(0.15)
    ds.SetBoardThickness(mm(1.6))
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(mm(0.2)); nc.SetTrackWidth(mm(0.25)); nc.SetViaDiameter(mm(VIA_D)); nc.SetViaDrill(mm(VIA_DRILL))
    # outline (0.15 mm inside the module footprint so neighbours never touch)
    e = 0.15
    pts = [(e, e), (W - e, e), (W - e, Ht - e), (e, Ht - e)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i + 1) % 4][0]), mm(pts[(i + 1) % 4][1])))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)
    netinfo = {}
    for n in nets:
        ni = pcbnew.NETINFO_ITEM(b, n)
        b.Add(ni)
        netinfo[n] = ni
    def net(n):
        if n.startswith("NC_"):
            return None
        return netinfo[n]
    # pixel placement
    fps = {}
    for p in parts:
        if p.group[0] == "pix":
            _, r, c = p.group
            cx, cy = cell_center(c, r)
            if p.kind == "coil":
                p.pos, p.rot = (cx + COIL_X, cy), 0
            elif p.ref.startswith("DS"):
                p.pos, p.rot = (cx + COIL_X, cy - D_Y), 0
            else:
                p.pos, p.rot = (cx + COIL_X, cy + D_Y), 180
        f = load_fp(p.footprint)
        f.SetReference(p.ref)
        f.SetValue(circuit.LCSC[p.kind][2].split(" ")[0])
        f.SetPosition(pcbnew.VECTOR2I(mm(p.pos[0]), mm(p.pos[1])))
        f.SetOrientationDegrees(p.rot)
        b.Add(f)
        if p.side == "B":
            f.Flip(f.GetPosition(), False)
        if p.side == "B" or p.kind in ("hdr", "term", "cbulk"):
            # centre the pad field on the slot position (THT origins are pin 1)
            xs = [pcbnew.ToMM(pd.GetPosition().x) for pd in f.Pads()]
            ys = [pcbnew.ToMM(pd.GetPosition().y) for pd in f.Pads()]
            cx_, cy_ = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            tx, ty = p.pos
            if p.group[0] in ("jin", "jout", "pwr", "bulk"):
                tx, ty = tx - GROUP_LAYOUT[p.group[0]][0][1], ty - GROUP_LAYOUT[p.group[0]][0][2]
            f.Move(pcbnew.VECTOR2I(mm(tx - cx_), mm(ty - cy_)))
        for pad in f.Pads():
            num = pad.GetNumber()
            try:
                n = p.pins.get(int(num))
            except ValueError:
                n = None
            if n and net(n):
                pad.SetNet(net(n))
        f.Reference().SetVisible(False)
        # small silk text for pixel parts would be clutter; fab layer keeps refs
        fps[p.ref] = f
        # LCSC field for JLC BOM
        lc = circuit.LCSC[p.kind][1]
        if lc:
            f.SetField("LCSC", lc) if hasattr(f, "SetField") else None
    decap_orient(fps)
    add_labels(b, fps, W, Ht)
    # mounting holes
    hx, hy = PM.CELL["hole"]
    for (c, r) in holes:
        cx, cy = cell_center(c, r)
        f = load_fp(circuit.LCSC["hole"][0])
        f.SetReference(f"H{c}_{r}")
        f.SetPosition(pcbnew.VECTOR2I(mm(cx + hx), mm(cy + hy)))
        b.Add(f)
    # pre-routed matrix (locked)
    def trk(x0, y0, x1, y1, layer, w, n):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        t.SetLayer(layer); t.SetWidth(mm(w)); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
    def via(x, y, n):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetDrill(mm(VIA_DRILL)); v.SetWidth(mm(VIA_D))
        v.SetNet(net(n)); v.SetLocked(True); b.Add(v)
    F, Bc = pcbnew.F_Cu, pcbnew.B_Cu
    for r in range(rows):
        for c in range(cols):
            cx, cy = cell_center(c, r)
            N, COL = f"N_{r}_{c}", f"COL{c}"
            p1x, p2x = cx + COIL_X - PAD_DX, cx + COIL_X + PAD_DX
            trk(p1x, cy, cx + VIA_COL[0], cy, F, W_LOC, COL)
            via(cx + VIA_COL[0], cy, COL)
            trk(cx + VIA_COL[0], cy, cx + BUS_COL_X, cy, Bc, W_LOC, COL)
            trk(p2x, cy, cx + N_X, cy, F, W_LOC, N)
            for dy in (-D_Y, 0.0, D_Y):
                via(cx + N_X, cy + dy, N)
            trk(cx + N_X, cy - D_Y, cx + N_X, cy + D_Y, Bc, W_LOC, N)
            trk(cx + N_X, cy - D_Y, cx + COIL_X + 1.65, cy - D_Y, F, W_LOC, N)
            trk(cx + N_X, cy + D_Y, cx + COIL_X + 1.65, cy + D_Y, F, W_LOC, N)
            trk(cx + COIL_X - 1.65, cy - D_Y, cx + COIL_X - 1.65, cy - BUS_Y, F, W_LOC, f"SET{r}")
            trk(cx + COIL_X - 1.65, cy + D_Y, cx + COIL_X - 1.65, cy + BUS_Y, F, W_LOC, f"RST{r}")
    # row buses (F.Cu) from the row-driver zone to the last pixel
    for r in range(rows):
        cx0, cy = cell_center(0, r)
        x0 = cx0 + COIL_X - 1.65
        x1 = cell_center(cols - 1, r)[0] + COIL_X - 1.65
        trk(x0, cy - BUS_Y, x1, cy - BUS_Y, F, W_BUS, f"SET{r}")
        trk(x0, cy + BUS_Y, x1, cy + BUS_Y, F, W_BUS, f"RST{r}")
    for c in range(cols):
        cx, _ = cell_center(c, 0)
        y0 = cell_center(c, 0)[1]
        y1 = cell_center(c, rows - 1)[1]
        trk(cx + BUS_COL_X, y0, cx + BUS_COL_X, y1, Bc, 0.6, f"COL{c}")
    # label keepouts that cover a fixed matrix via protect nothing (that via
    # sits under the text anyway) and would flag the via in DRC: drop them
    fixed = [t.GetBoundingBox() for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and any(z.GetBoundingBox().Intersects(vb) for vb in fixed):
            b.Remove(z)
    # GND stitching vias (large boards): tie the F.Cu ground pour islands in
    # each row band to the B.Cu ground plane, so GND needs no routed traces.
    if rows >= 8 and cols >= 8:
        for r in range(rows - 2):
            for c in range(2, cols):
                cx, cy = cell_center(c, r)
                via(cx + COIL_X, cy - 3.0, "GND")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    b.Save(out + ".kicad_pcb")
    return b, parts


# ------------------------------------------------------------- autoroute
IGNORED_CLASS = "POUR_ONLY"


def isolate_net(dsn, net="GND"):
    """Move a net into its own Specctra class, which run_freerouting tells the
    router to ignore (-inc). The net's pads and fixed vias stay in the design
    as obstacles; the copper pours and stitching vias connect it instead."""
    txt = open(dsn).read()
    i = txt.find("(class kicad_default")
    j = txt.find("(circuit", i)
    head = re.sub(rf"\s{re.escape(net)}(?=[\s)])", "", txt[i:j])
    depth, m = 0, i
    while True:                          # end of the kicad_default class
        if txt[m] == "(":
            depth += 1
        elif txt[m] == ")":
            depth -= 1
            if depth == 0:
                break
        m += 1
    body = txt[j:m + 1]                  # "(circuit ...)(rule ...))"
    extra = f"\n    (class {IGNORED_CLASS} {net}\n      " + body
    open(dsn, "w").write(txt[:i] + head + body + extra + txt[m + 1:])


def autoroute(board_path, passes=30, skip_gnd=None):
    b = pcbnew.LoadBoard(board_path)
    dsn = board_path.replace(".kicad_pcb", ".dsn")
    ses = board_path.replace(".kicad_pcb", ".ses")
    pcbnew.ExportSpecctraDSN(b, dsn)
    if skip_gnd is None:
        skip_gnd = len(b.GetFootprints()) > 400       # big boards: GND via pours
    if skip_gnd:
        isolate_net(dsn, "GND")
    run_freerouting(dsn, ses, passes, ignore=[IGNORED_CLASS] if skip_gnd else None)
    return ses


def tokenize(s):
    for m in re.finditer(r'\(|\)|"[^"]*"|[^\s()]+', s):
        yield m.group(0)


def parse_sexp(s):
    stack = [[]]
    for t in tokenize(s):
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop()
            stack[-1].append(x)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]


def import_ses(board_path, ses_path, out_path):
    b = pcbnew.LoadBoard(board_path)
    S = parse_sexp(open(ses_path).read())
    def find(node, key):
        return [x for x in node if isinstance(x, list) and x and x[0] == key]
    routes = find(S, "routes")[0]
    res = find(routes, "resolution")[0]
    unit, scale = res[1], float(res[2])
    to_mm = {"um": 1e-3, "mm": 1.0, "mil": 0.0254}[unit] / scale
    nets = {n.GetNetname(): n for n in b.GetNetsByName().values()} if hasattr(b, "GetNetsByName") else {}
    netmap = {}
    for code, ni in b.GetNetInfo().NetsByNetcode().items():
        netmap[ni.GetNetname()] = ni
    layer_id = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    padstacks = {}
    lib = find(routes, "library_out")
    if lib:
        for ps in find(lib[0], "padstack"):
            name = ps[1]
            dia = None
            for sh in find(ps, "shape"):
                for c in sh[1:]:
                    if isinstance(c, list) and c[0] == "circle":
                        dia = float(c[2]) * to_mm
            padstacks[name] = dia
    n_tr = n_via = 0
    for netnode in find(find(routes, "network_out")[0], "net"):
        name = netnode[1]
        ni = netmap.get(name)
        for w in find(netnode, "wire"):
            path = find(w, "path")[0]
            layer, width = path[1], float(path[2]) * to_mm
            coords = [float(v) * to_mm for v in path[3:] if not isinstance(v, list)]
            pts = [(coords[i], -coords[i + 1]) for i in range(0, len(coords) - 1, 2)]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
                t.SetLayer(layer_id[layer]); t.SetWidth(mm(width))
                if ni: t.SetNet(ni)
                b.Add(t); n_tr += 1
        for v in find(netnode, "via"):
            x, y = float(v[2]) * to_mm, -float(v[3]) * to_mm
            vv = pcbnew.PCB_VIA(b)
            vv.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            d = padstacks.get(v[1]) or VIA_D
            vv.SetWidth(mm(d)); vv.SetDrill(mm(VIA_DRILL))
            if ni: vv.SetNet(ni)
            b.Add(vv); n_via += 1
    print(f"imported {n_tr} track segments, {n_via} vias")
    add_ground(b)
    b.Save(out_path)
    return b


def unconnected(path):
    rep = path + ".drc.txt"
    subprocess.run([sys.executable, "-c",
                    "import pcbnew,sys; b=pcbnew.LoadBoard(sys.argv[1]); "
                    "pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)", path, rep], check=True)
    for line in open(rep):
        if line.startswith("** Found") and "unconnected" in line:
            return int(line.split()[2])
    return -1


def strip_zones_file(src, dst):
    """Copy a .kicad_pcb without its (zone ...) blocks. Done on the text
    because removing zones through pcbnew corrupts later SWIG calls."""
    txt = open(src).read()
    out, i = [], 0
    while True:
        j = txt.find("\n  (zone", i)
        if j < 0:
            out.append(txt[i:])
            break
        out.append(txt[i:j])
        depth, k = 0, j + 1
        while True:
            c = txt[k]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        i = k + 1
    open(dst, "w").write("".join(out))


def finish(placed, routed, passes, rounds=3):
    """Resume Freerouting from the routed board until nothing is unconnected.
    Every pcbnew step runs in a fresh interpreter (KiCad SWIG quirks)."""
    for i in range(rounds):
        n = unconnected(routed)
        print(f"finish round {i}: {n} unconnected", flush=True)
        if n == 0:
            return
        tmp = placed.replace("_placed.kicad_pcb", "_resume.kicad_pcb")
        strip_zones_file(routed, tmp)
        subprocess.run([sys.executable, __file__, "--stage", "dsn", "--board", tmp], check=True)
        dsn, ses = tmp.replace(".kicad_pcb", ".dsn"), tmp.replace(".kicad_pcb", ".ses")
        big = os.path.getsize(tmp) > 2_000_000
        if big:
            isolate_net(dsn, "GND")
        run_freerouting(dsn, ses, passes, ignore=[IGNORED_CLASS] if big else None)
        subprocess.run([sys.executable, __file__, "--stage", "import", "--ses", ses,
                        "--out", routed.replace(".kicad_pcb", "")], check=True)
    print(f"finish: {unconnected(routed)} unconnected after {rounds} rounds", flush=True)


def run_freerouting(dsn, ses, passes, ignore=None):
    """Run Freerouting with its log streamed to <dsn>.log (no time limit)."""
    cmd = [os.environ.get("JAVA25", "/usr/lib/jvm/java-25-openjdk-amd64/bin/java"), "-jar", FREEROUTING,
           "-de", dsn, "-do", ses, "-mp", str(passes), "-mt", "4", "--gui.enabled=false"]
    if ignore:
        cmd += ["-inc", ",".join(ignore)]
    if os.path.getsize(dsn) > 250_000:
        # Big boards: fanout re-rips ~600 pads per pass for up to 20 passes before
        # routing starts (hours), and these short pad stubs don't need it.
        cmd += ["--router.fanout.enabled=false"]
    print(" ".join(cmd), flush=True)
    with open(dsn + ".log", "w") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=False)


def add_ground(b):
    gnd = b.FindNet("GND")
    bb = b.GetBoardEdgesBoundingBox()
    if b.GetCopperLayerCount() >= 4:
        # solid planes: GND on In1, +5V on In2 (every GND/+5V pad gets a via)
        for layer, n in ((pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+5V")):
            z = pcbnew.ZONE(b)
            z.SetLayer(layer); z.SetNet(b.FindNet(n))
            z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            ol = z.Outline()
            ol.NewOutline()
            for (x, y) in [(bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())]:
                ol.Append(x, y)
            b.Add(z)
    for layer in (pcbnew.B_Cu, pcbnew.F_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer); z.SetNet(gnd)
        z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for (x, y) in [(bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())]:
            ol.Append(x, y)
        b.Add(z)
    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=16)
    ap.add_argument("--cols", type=int, default=16)
    ap.add_argument("--strip", type=float, default=0.0)
    ap.add_argument("--out", default=os.path.join(HERE, "..", "pcb", "module_16x16", "fliphex_module"))
    ap.add_argument("--stage", default="all", choices=["place", "route", "import", "finish", "finish_only", "dsn", "all"])
    ap.add_argument("--passes", type=int, default=30)
    ap.add_argument("--ses", default=None)
    ap.add_argument("--board", default=None)
    ap.add_argument("--router", default="auto", choices=["auto", "freerouting", "astar"],
                    help="auto: Freerouting for small boards, the A* router (finish_router.py) for large ones")
    a = ap.parse_args()
    placed = a.out + "_placed.kicad_pcb"
    if a.stage in ("place", "all"):
        build_board(a.rows, a.cols, a.strip, a.out + "_placed")
    router = a.router if a.router != "auto" else ("astar" if copper_layers(a.rows, a.cols) >= 4 else "freerouting")
    if a.stage == "all" and router == "astar":
        # Freerouting needs ~50 min per pass on the 16x16 board and leaves most of it
        # unrouted; the board's connections are short and local, which suits a
        # windowed A* with rip-up. GND comes from the pours and stitching vias.
        import shutil
        shutil.copy(placed, a.out + ".kicad_pcb")
        subprocess.run([sys.executable, "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); import pcbnew; from make_pcb import add_ground; "
                        "b = pcbnew.LoadBoard(sys.argv[2]); add_ground(b); b.Save(sys.argv[2])",
                        HERE, a.out + ".kicad_pcb"], check=True)
        subprocess.run([sys.executable, os.path.join(HERE, "finish_router.py"), a.out + ".kicad_pcb", "14"], check=True)
        sys.exit(0)
    if a.stage in ("route", "all"):
        autoroute(placed, a.passes)
    if a.stage in ("import", "all"):
        import_ses(placed, a.ses or placed.replace(".kicad_pcb", ".ses"), a.out + ".kicad_pcb")
    if a.stage in ("finish", "all"):
        subprocess.run([sys.executable, __file__, "--stage", "finish_only", "--out", a.out, "--passes", str(a.passes)], check=True) \
            if a.stage == "all" else finish(placed, a.out + ".kicad_pcb", a.passes)
    if a.stage == "finish_only":
        finish(placed, a.out + ".kicad_pcb", a.passes)
    if a.stage == "dsn":
        b = pcbnew.LoadBoard(a.board)
        pcbnew.ExportSpecctraDSN(b, a.board.replace(".kicad_pcb", ".dsn"))
