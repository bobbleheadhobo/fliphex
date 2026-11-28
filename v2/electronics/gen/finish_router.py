"""Route the last few connections Freerouting leaves behind (grid A* on
F.Cu/B.Cu with vias), then re-pour GND and write a DRC report.

  /usr/bin/python3.12 finish_router.py board.kicad_pcb
"""
import heapq, math, os, re, sys

import pcbnew  # import before numpy/scipy: KiCad's SWIG types break otherwise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_pcb import add_ground  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import binary_dilation  # noqa: E402

RES = 0.1            # mm per grid cell
W_TRACK = float(os.environ.get("FHX_WTRACK", 0.15))  # signal tracks (board minimum 0.15)
CLEAR = 0.2
VIA_D, VIA_DRILL = 0.6, 0.3
EDGE = 0.5
HOLE_GAP = 0.3       # hole-to-hole (board rule 0.25) plus grid margin
MARGIN = 0.01        # grid steps along straight obstacle edges never cut closer than their
                     # end cells; 0.05 here closed every TSSOP pin escape (0/12 vs 12/12)
VIA_GAP = 8          # cells between two layer changes of one route
LOCAL = float(os.environ.get("FHX_LOCAL", 8.0))   # mm: shorter connections go first, shortest first
RIP_PENALTY = 30.0   # rip-up: extra cost per cell crossing a movable route (3 mm of detour)
HIST_INC = 8.0       # added to a cell's history each time a rip-up path fights over it
                     # (PathFinder-style: contested cells get dearer for every later route)
NET_WIDTH = {"+5V": [float(w) for w in os.environ.get("FHX_PWR_WIDTHS", "0.6,0.4,0.3").split(",") if w]}
                     # power: widest that fits, W_TRACK as a last resort
RIP_MARGINS = [float(m) for m in os.environ.get("FHX_RIP_MARGINS", "6,20").split(",")]
mm = pcbnew.FromMM
GRAVEYARD = []       # removed board items, kept alive (see rip_and_route)
to_mm = pcbnew.ToMM


def disk(d):
    """Structuring element that grows a sampled obstacle map by at least d mm
    in every direction. The +0.75 cell covers the gap between a blocked
    sample and the true obstacle edge (up to half a cell diagonal) and the
    lumpy reach of a small discrete disk."""
    r = d / RES + 0.75
    k = int(math.ceil(r))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return (xx * xx + yy * yy) <= r * r


def run_drc(path):
    """KiCad's DRC corrupts SWIG type info for later calls in the same
    process, so it always runs in a child interpreter."""
    import subprocess
    rep = path + ".drc.txt"
    subprocess.run([sys.executable, "-c",
                    "import pcbnew,sys; b=pcbnew.LoadBoard(sys.argv[1]); "
                    "pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)", path, rep], check=True)
    return rep


def closest_on_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return ax + t * dx, ay + t * dy


def refine_pair(board_tracks, net, items, descs):
    """KiCad's DRC report gives a track's start point as its position. A
    225 mm column bus is reported at its top end even when the missing
    connection is at its bottom, so each track end of a pair is moved to the
    point on that track closest to the other end (twice, for two tracks)."""
    segs = []
    for (x, y, layers), desc in zip(items, descs):
        seg = None
        if desc.startswith("Track"):
            m = re.search(r"length ([\d.]+) mm", desc)
            L = float(m.group(1)) if m else None
            for t in board_tracks.get(net, ()):
                sx, sy, ex, ey, lay = t
                if abs(sx - x) < 2e-3 and abs(sy - y) < 2e-3 and lay in layers:
                    if L is None or abs(math.hypot(ex - sx, ey - sy) - L) < 0.01:
                        seg = (sx, sy, ex, ey)
                        break
        segs.append(seg)
    pts = [[x, y] for x, y, _ in items]
    for _ in range(2):
        for k in (0, 1):
            if segs[k]:
                pts[k] = list(closest_on_seg(pts[1 - k][0], pts[1 - k][1], *segs[k]))
    return [(pts[k][0], pts[k][1], items[k][2]) for k in (0, 1)]


def drc_unconnected(board, path):
    txt = open(run_drc(path)).read()
    pairs = []
    board_tracks = {}
    if board is not None:
        for t in board.GetTracks():
            if t.GetClass() == "PCB_TRACK":
                board_tracks.setdefault(t.GetNetname(), []).append(
                    (to_mm(t.GetStart().x), to_mm(t.GetStart().y), to_mm(t.GetEnd().x), to_mm(t.GetEnd().y),
                     0 if t.GetLayer() == pcbnew.F_Cu else 1))
    for block in txt.split("[unconnected_items]")[1:]:
        pts = re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", block)[:2]
        if len(pts) < 2:
            continue
        net = re.search(r"\[([^\]]+)\]", pts[0][2]).group(1)
        if any(desc.startswith("Zone") for _, _, desc in pts):
            continue          # KiCad reports a zone at its outline origin; stitch_gnd handles islands
        items = []
        for x, y, desc in pts:
            layers = []
            if "F.Cu" in desc: layers.append(0)
            if "B.Cu" in desc: layers.append(1)
            if "PTH" in desc or not layers: layers = [0, 1]
            items.append((float(x), float(y), layers))
        if board is not None:
            items = refine_pair(board_tracks, net, items, [d for _, _, d in pts])
        pairs.append((net, items))
    return pairs


class Grid:
    """Obstacle counts for the whole board, built once. Each cell counts the
    inflated copper items over it; a net's own items are subtracted inside the
    search window, and new routes are added as they are made."""

    def __init__(self, board, fixed_only=False):
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = to_mm(bb.GetLeft()), to_mm(bb.GetTop())
        self.nx = int((to_mm(bb.GetRight()) - self.x0) / RES) + 1
        self.ny = int((to_mm(bb.GetBottom()) - self.y0) / RES) + 1
        self.board = board
        self.cnt = np.zeros((2, self.ny, self.nx), np.int16)
        self.items = {}                  # net -> list of shapes
        self.holes = []                  # (x, y, drill) of every via and plated hole, any net
        self.hist = np.zeros((2, self.ny, self.nx), np.float32)   # negotiated-congestion history
        self.routes = {}                 # route id -> [(board item, net, shape)] for routes added here
        self.route_of = {}               # shape key -> route id
        for t in board.GetTracks():
            if fixed_only and not t.IsLocked():
                continue
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                self.holes.append((to_mm(p.x), to_mm(p.y), to_mm(t.GetDrillValue())))
                sh = ("seg", 2, to_mm(p.x), to_mm(p.y), to_mm(p.x), to_mm(p.y), to_mm(t.GetWidth()) / 2)
            else:
                l = 0 if t.GetLayer() == pcbnew.F_Cu else 1
                sh = ("seg", l, to_mm(t.GetStart().x), to_mm(t.GetStart().y),
                      to_mm(t.GetEnd().x), to_mm(t.GetEnd().y), to_mm(t.GetWidth()) / 2)
            self.add(t.GetNetname(), sh)
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                bbx = pad.GetBoundingBox()
                layers = []
                if pad.IsOnLayer(pcbnew.F_Cu): layers.append(0)
                if pad.IsOnLayer(pcbnew.B_Cu): layers.append(1)
                if pad.GetDrillSizeX() > 0 and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    layers = [0, 1]
                if pad.GetDrillSizeX() > 0:
                    pp = pad.GetPosition()
                    self.holes.append((to_mm(pp.x), to_mm(pp.y), to_mm(max(pad.GetDrillSizeX(), pad.GetDrillSizeY()))))
                self.add(pad.GetNetname(), ("box", tuple(layers), to_mm(bbx.GetLeft()), to_mm(bbx.GetTop()),
                                            to_mm(bbx.GetRight()), to_mm(bbx.GetBottom())))
        # via keepouts (rule areas over the back-side labels): tracks may pass
        # under the text, vias may not (their holes would eat the letters)
        self.via_keepouts = []
        for z in board.Zones():
            if z.GetIsRuleArea() and z.GetDoNotAllowVias():
                bbx = z.GetBoundingBox()
                self.via_keepouts.append((to_mm(bbx.GetLeft()), to_mm(bbx.GetTop()),
                                          to_mm(bbx.GetRight()), to_mm(bbx.GetBottom())))

        if not fixed_only:
            self.rebuild_routes(board)

    def rebuild_routes(self, board):
        """Group movable (unlocked) copper already on the board into routes:
        tracks and vias of one net joined end to end. Rip-up then removes a
        whole group, as for routes added in this run (so a resumed run never
        leaves fragments)."""
        parent = {}

        def find(k):
            while parent[k] != k:
                parent[k] = parent[parent[k]]
                k = parent[k]
            return k

        # routes start and end on pads; two routes that meet at a pad are
        # separate routes, so a point on a pad never joins tracks
        padboxes = {}
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                padboxes.setdefault(pad.GetNetname(), []).append(
                    (to_mm(bb.GetLeft()), to_mm(bb.GetTop()), to_mm(bb.GetRight()), to_mm(bb.GetBottom())))

        def on_pad(net, x, y):
            return any(xa - 1e-3 <= x <= xb + 1e-3 and ya - 1e-3 <= y <= yb + 1e-3
                       for xa, ya, xb, yb in padboxes.get(net, ()))

        ends = {}
        items = []
        for t in board.GetTracks():
            if t.IsLocked():
                continue
            k = len(items)
            items.append(t)
            parent[k] = k
            if t.GetClass() == "PCB_VIA":
                pts = [t.GetPosition()]
            else:
                pts = [t.GetStart(), t.GetEnd()]
            for p in pts:
                key = (t.GetNetname(), round(to_mm(p.x), 3), round(to_mm(p.y), 3))
                if t.GetClass() != "PCB_VIA" and on_pad(*key):
                    continue
                if key in ends:
                    parent[find(k)] = find(ends[key])
                else:
                    ends[key] = k
        groups = {}
        for k, t in enumerate(items):
            groups.setdefault(find(k), []).append(t)
        for members in groups.values():
            self.next_rid = getattr(self, "next_rid", 0) + 1
            rid = self.next_rid
            self.routes[rid] = []
            for t in members:
                sh = track_shape(t)
                self.routes[rid].append((t, t.GetNetname(), sh))
                self.route_of[Grid.key(t.GetNetname(), sh)] = rid

    def cell(self, x, y):
        return int(round((x - self.x0) / RES)), int(round((y - self.y0) / RES))

    def via_edge_ok(self, x, y):
        """A via's copper stays EDGE (+ a little) inside the board outline."""
        m = EDGE + VIA_D / 2 + 0.1
        bb = self.board.GetBoardEdgesBoundingBox()
        return (to_mm(bb.GetLeft()) + m <= x <= to_mm(bb.GetRight()) - m and
                to_mm(bb.GetTop()) + m <= y <= to_mm(bb.GetBottom()) - m)

    def add(self, net, sh):
        self.items.setdefault(net, []).append(sh)
        self.draw(self.cnt, sh, 1, 0, 0)

    @staticmethod
    def key(net, sh):
        return (net, sh[0], sh[1]) + tuple(round(v, 4) for v in sh[2:])

    def remove(self, net, sh):
        lst = self.items.get(net, [])
        for k, o in enumerate(lst):
            if o[0] == sh[0] and o[1] == sh[1] and np.allclose(o[2:], sh[2:], atol=1e-4):
                del lst[k]
                self.draw(self.cnt, o, -1, 0, 0)
                return True
        return False

    def draw(self, arr, sh, val, j_off, i_off):
        """Add val to arr (a window starting at cell j_off, i_off) over shape sh."""
        infl = CLEAR + MARGIN + W_TRACK / 2
        _, ny, nx = arr.shape
        if sh[0] == "seg":
            _, layer, ax, ay, bx, by, r = sh
            r += infl
            i0 = max(0, int((min(ax, bx) - r - self.x0) / RES) - i_off)
            i1 = min(nx, int((max(ax, bx) + r - self.x0) / RES) + 2 - i_off)
            j0 = max(0, int((min(ay, by) - r - self.y0) / RES) - j_off)
            j1 = min(ny, int((max(ay, by) + r - self.y0) / RES) + 2 - j_off)
            if i0 >= i1 or j0 >= j1:
                return
            X = self.x0 + (np.arange(i0, i1) + i_off) * RES
            Y = self.y0 + (np.arange(j0, j1) + j_off) * RES
            xx, yy = np.meshgrid(X, Y)
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
            m = ((xx - (ax + t * dx)) ** 2 + (yy - (ay + t * dy)) ** 2 <= r * r).astype(np.int16) * val
            for l in ([layer] if layer in (0, 1) else [0, 1]):
                arr[l, j0:j1, i0:i1] += m
        else:
            _, layers, xa, ya, xb, yb = sh
            # exactly the cells whose centres lie within the inflated box
            # (int()+2 here used to add up to 0.2 mm on the right/bottom
            # sides, which sealed every TSSOP pin exit)
            i0 = max(0, math.ceil((xa - infl - self.x0) / RES - 1e-9) - i_off)
            i1 = min(nx, math.floor((xb + infl - self.x0) / RES + 1e-9) + 1 - i_off)
            j0 = max(0, math.ceil((ya - infl - self.y0) / RES - 1e-9) - j_off)
            j1 = min(ny, math.floor((yb + infl - self.y0) / RES + 1e-9) + 1 - j_off)
            if i0 >= i1 or j0 >= j1:
                return
            for l in layers:
                arr[l, j0:j1, i0:i1] += val

    def window(self, netname, xa, ya, xb, yb, margin):
        """Blocked map and via map for one net inside a window (mm)."""
        i0 = max(0, int((min(xa, xb) - margin - self.x0) / RES))
        i1 = min(self.nx, int((max(xa, xb) + margin - self.x0) / RES) + 1)
        j0 = max(0, int((min(ya, yb) - margin - self.y0) / RES))
        j1 = min(self.ny, int((max(ya, yb) + margin - self.y0) / RES) + 1)
        win = self.cnt[:, j0:j1, i0:i1].copy()
        if netname:
            for sh in self.items.get(netname, []):
                self.draw(win, sh, -1, j0, i0)
        blk = win > 0
        # cells whose track would come within EDGE of the outline (the grid starts
        # at the outside of the 0.1 mm Edge.Cuts line, its centre is 0.05 in)
        e = int(math.ceil((EDGE + W_TRACK / 2 + 0.05) / RES - 1e-9))
        if j0 < e: blk[:, :e - j0, :] = True
        if i0 < e: blk[:, :, :e - i0] = True
        if j1 > self.ny - e: blk[:, (self.ny - e) - j0:, :] = True
        if i1 > self.nx - e: blk[:, :, (self.nx - e) - i0:] = True
        # blocked cells already carry clearance + half a track; a via needs
        # only the extra radius beyond a track
        viabad = binary_dilation(blk[0] | blk[1], structure=disk(VIA_D / 2 - W_TRACK / 2))
        # hole-to-hole spacing applies to every net, own vias included
        self.mark_holes(viabad, j0, i0)
        return blk, viabad, j0, i0

    def mark_holes(self, viabad, j0, i0):
        X = self.x0 + (np.arange(i0, i0 + viabad.shape[1])) * RES
        Y = self.y0 + (np.arange(j0, j0 + viabad.shape[0])) * RES
        for hx, hy, hd in self.holes:
            r = hd / 2 + VIA_DRILL / 2 + HOLE_GAP
            if X[0] - r <= hx <= X[-1] + r and Y[0] - r <= hy <= Y[-1] + r:
                ia, ib = np.searchsorted(X, hx - r), np.searchsorted(X, hx + r)
                ja, jb = np.searchsorted(Y, hy - r), np.searchsorted(Y, hy + r)
                xx2, yy2 = np.meshgrid(X[ia:ib], Y[ja:jb])
                viabad[ja:jb, ia:ib] |= (xx2 - hx) ** 2 + (yy2 - hy) ** 2 <= r * r
        r = VIA_D / 2 + CLEAR
        for xa, ya, xb, yb in getattr(self, "via_keepouts", ()):
            ia, ib = np.searchsorted(X, xa - r), np.searchsorted(X, xb + r)
            ja, jb = np.searchsorted(Y, ya - r), np.searchsorted(Y, yb + r)
            viabad[ja:jb, ia:ib] = True


def astar(blk, viabad, starts, goals, limit=4_000_000, pen=None):
    goalset = set(goals)
    gx = np.mean([g[2] for g in goals]); gy = np.mean([g[1] for g in goals])
    h = lambda s: math.hypot(s[2] - gx, s[1] - gy)
    openq, came, cost = [], {}, {}
    for s in starts:
        cost[s] = 0
        heapq.heappush(openq, (h(s), 0, s))
    moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    L, NY, NX = blk.shape
    n = 0
    while openq:
        _, c, s = heapq.heappop(openq)
        if s in goalset:
            path = [s]
            while path[-1] in came:
                path.append(came[path[-1]])
            return path[::-1]
        n += 1
        if n > limit:
            return None
        l, j, i = s
        nb = [((l, j + dj, i + di), w) for di, dj, w in moves]
        if not viabad[j, i]:
            k, q, ok = 0, s, True
            while ok and k < VIA_GAP and q in came:
                pq = came[q]
                ok = pq[0] == q[0]
                q, k = pq, k + 1
            if ok:
                nb.append(((1 - l, j, i), 25.0))
        for t, w in nb:
            tl, tj, ti = t
            if not (0 <= tj < NY and 0 <= ti < NX):
                continue
            if blk[tl, tj, ti] and t not in goalset:
                continue
            nc = c + w
            if pen is not None:
                nc += pen[tl, tj, ti]
            if nc < cost.get(t, 1e18):
                cost[t] = nc
                came[t] = s
                heapq.heappush(openq, (nc + h(t), nc, t))
    return None


def item_cells(grid, x, y, layers, j0, i0, shape, rad=3, blk=None):
    """Grid cells within rad cells of an item point, on its layers. With blk,
    only free cells (a route must never start inside another net's copper);
    all of them if none is free."""
    ci, cj = grid.cell(x, y)
    out = []
    for l in layers:
        for dj in range(-rad, rad + 1):
            for di in range(-rad, rad + 1):
                j, i = cj + dj - j0, ci + di - i0
                if 0 <= j < shape[1] and 0 <= i < shape[2]:
                    out.append((l, j, i))
    if blk is not None:
        free = [c for c in out if not blk[c]]
        if free:
            return free
    return out


def add_path(board, grid, path, netname, j0=0, i0=0, a=None, b=None, w=W_TRACK):
    ni = board.FindNet(netname)
    grid.next_rid = getattr(grid, "next_rid", 0) + 1     # never reuse an id after a rip-up
    rid = grid.next_rid
    grid.routes[rid] = []

    def reg(item, sh):
        grid.add(netname, sh)
        grid.routes[rid].append((item, netname, sh))
        grid.route_of[Grid.key(netname, sh)] = rid
    pts = [(grid.x0 + (i + i0) * RES, grid.y0 + (j + j0) * RES, l) for l, j, i in path]
    # start and end exactly on the two items (thin stubs, so a wide power
    # track never crowds a small pad), so the copper overlaps them
    for anchor, end in ((a, pts[0]), (b, pts[-1])):
        if anchor is not None and math.hypot(anchor[0] - end[0], anchor[1] - end[1]) > 1e-6:
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(mm(anchor[0]), mm(anchor[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(end[0]), mm(end[1])))
            t.SetLayer(pcbnew.F_Cu if end[2] == 0 else pcbnew.B_Cu); t.SetWidth(mm(W_TRACK)); t.SetNet(ni)
            board.Add(t)
            reg(t, ("seg", end[2], anchor[0], anchor[1], end[0], end[1], W_TRACK / 2))
    run = [pts[0]]
    def flush(run):
        # simplify collinear points
        simp = [run[0]]
        for k in range(1, len(run) - 1):
            a, b, c = simp[-1], run[k], run[k + 1]
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 1e-6:
                simp.append(b)
        simp.append(run[-1])
        for a, b in zip(simp, simp[1:]):
            if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
            t.SetLayer(pcbnew.F_Cu if a[2] == 0 else pcbnew.B_Cu); t.SetWidth(mm(w)); t.SetNet(ni)
            board.Add(t)
            reg(t, ("seg", a[2], a[0], a[1], b[0], b[1], w / 2))
    for p in pts[1:]:
        if p[2] != run[-1][2]:
            if len(run) > 1:
                flush(run)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
            board.Add(v)
            reg(v, ("seg", 2, p[0], p[1], p[0], p[1], VIA_D / 2))
            grid.holes.append((p[0], p[1], VIA_DRILL))
            run = [p]
        else:
            run.append(p)
    if len(run) > 1:
        flush(run)


def widen(blk, w):
    """Blocked map for a track of width w (the grid is inflated for W_TRACK)."""
    if w <= W_TRACK:
        return blk
    st = disk((w - W_TRACK) / 2)
    return np.stack([binary_dilation(blk[l], structure=st) for l in range(2)])


def route_pair(board, grid, net, a, b):
    widths = NET_WIDTH.get(net, []) + [W_TRACK]
    for margin in (6.0, 20.0, 80.0):
        blk0, viabad, j0, i0 = grid.window(net, a[0], a[1], b[0], b[1], margin)
        for w in widths:
            blk = widen(blk0, w)
            s = item_cells(grid, *a, j0, i0, blk.shape, blk=blk)
            g = item_cells(grid, *b, j0, i0, blk.shape, blk=blk)
            h = grid.hist[:, j0:j0 + blk.shape[1], i0:i0 + blk.shape[2]]
            p = astar(blk, viabad, s, g, limit=min(4_000_000, blk.size), pen=h if h.any() else None)
            if p:
                add_path(board, grid, p, net, j0, i0, a, b, w)
                return True
    return False


def drc_violators(path):
    """Unlocked tracks/vias named in clearance-type DRC errors (from the last report)."""
    txt = open(path + ".drc.txt").read()
    hits = []
    for kind in ("clearance", "hole_clearance", "hole_near_hole", "shorting_items", "tracks_crossing",
                 "copper_edge_clearance"):
        for block in txt.split(f"[{kind}]")[1:]:
            for x, y, desc in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", block)[:2]:
                if desc.startswith(("Track", "Via")):
                    hits.append((float(x), float(y), re.search(r"\[([^\]]+)\]", desc).group(1)))
    return hits


def remove_violators(board, path):
    """Delete the routed (unlocked) items named in clearance errors, so the
    next round re-routes them with the current margins."""
    hits = drc_violators(path)
    gone = 0
    for x, y, net in hits:
        p = pcbnew.VECTOR2I(mm(x), mm(y))
        for t in list(board.GetTracks()):
            if t.IsLocked() or t.GetNetname() != net:
                continue
            if t.HitTest(p, mm(0.01)):
                GRAVEYARD.append(t)
                board.Remove(t)
                gone += 1
                break
    return gone


def track_shape(t):
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        return ("seg", 2, to_mm(p.x), to_mm(p.y), to_mm(p.x), to_mm(p.y), to_mm(t.GetWidth()) / 2)
    l = 0 if t.GetLayer() == pcbnew.F_Cu else 1
    return ("seg", l, to_mm(t.GetStart().x), to_mm(t.GetStart().y),
            to_mm(t.GetEnd().x), to_mm(t.GetEnd().y), to_mm(t.GetWidth()) / 2)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def rip_and_route(board, grid, fixed, net, a, b):
    """Route against fixed copper only, then remove the movable routes of
    other nets that the new path hits. They come back as unconnected pairs
    and are re-routed in the next round."""
    for margin in RIP_MARGINS:
        blk, viabad, j0, i0 = fixed.window(net, a[0], a[1], b[0], b[1], margin)
        full, _, _, _ = grid.window(net, a[0], a[1], b[0], b[1], margin)
        contested = full & ~blk           # cells only movable routes occupy: allowed, at a cost
        grid.mark_holes(viabad, j0, i0)   # same-net vias are never ripped, so keep hole spacing to them
        h = grid.hist[:, j0:j0 + blk.shape[1], i0:i0 + blk.shape[2]]
        pen = contested * np.float32(RIP_PENALTY) + h
        s = item_cells(fixed, *a, j0, i0, blk.shape, blk=full)
        g = item_cells(fixed, *b, j0, i0, blk.shape, blk=full)
        p = astar(blk, viabad, s, g, limit=min(2_000_000, blk.size), pen=pen)
        if not p:
            continue
        for l, j, i in p:                 # remember the fight: these cells cost more from now on
            if contested[l, j, i]:
                grid.hist[l, j + j0, i + i0] += HIST_INC
        P = np.array([(fixed.x0 + (i + i0) * RES, fixed.y0 + (j + j0) * RES, l) for l, j, i in p])
        lay_change = {k for k in range(1, len(p)) if p[k][0] != p[k - 1][0]}
        need = CLEAR + MARGIN + W_TRACK / 2
        ripped = 0

        removed = set()

        def drop(item, inet, sh):
            # keep a reference: SWIG frees a removed item when its last Python
            # proxy dies, while the track list below may still hold it
            GRAVEYARD.append(item)
            removed.add(int(item.this))
            grid.remove(inet, sh)
            if sh[1] == 2:
                grid.holes = [h for h in grid.holes if math.hypot(h[0] - sh[2], h[1] - sh[3]) > 1e-3]
            board.Remove(item)

        for t in list(board.GetTracks()):
            if int(t.this) in removed:
                continue
            if t.IsLocked() or t.GetNetname() == net:
                continue
            sh = track_shape(t)
            _, l, ax, ay, bx, by, r = sh
            sel = np.ones(len(P), bool) if l == 2 else (P[:, 2] == l)
            for k in lay_change:          # a via is on both layers
                sel[k] = True
            if not sel.any():
                continue
            lim = np.full(len(P), r + need)
            for k in lay_change:          # a via is wider than the track
                lim[k] = r + CLEAR + MARGIN + VIA_D / 2
            d = seg_dist(P[sel, 0], P[sel, 1], ax, ay, bx, by)
            if (d <= lim[sel]).any():
                rid = grid.route_of.get(Grid.key(t.GetNetname(), sh))
                if rid and rid in grid.routes:          # a route added here: remove all of it
                    for item, inet, ish in grid.routes.pop(rid):
                        grid.route_of.pop(Grid.key(inet, ish), None)
                        drop(item, inet, ish)
                        ripped += 1
                elif not rid:
                    drop(t, t.GetNetname(), sh)
                    ripped += 1
        add_path(board, grid, p, net, j0, i0, a, b)
        return ripped
    return None


def prune_dangling(board, path, passes=6):
    """Remove unlocked tracks/vias that DRC reports as dangling (left over
    from rip-up), repeatedly, since removing one can expose the next."""
    total = 0
    for _ in range(passes):
        board.Save(path)
        txt = open(run_drc(path)).read()
        pts = []
        for kind in ("track_dangling", "via_dangling"):
            for block in txt.split(f"[{kind}]")[1:]:
                m = re.search(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (Track|Via) \[([^\]]+)\]", block)
                if m:
                    pts.append((float(m.group(1)), float(m.group(2)), m.group(4)))
        gone = 0
        for x, y, net in pts:
            pp = pcbnew.VECTOR2I(mm(x), mm(y))
            for t in list(board.GetTracks()):
                if not t.IsLocked() and t.GetNetname() == net and t.HitTest(pp, mm(0.01)):
                    board.Remove(t)
                    gone += 1
                    break
        total += gone
        if gone == 0:
            break
    board.Save(path)
    return total


def stitch_gnd(board, grid, net="GND", dense=False):
    """Give every filled island of the GND pours that holds no GND via or
    plated hole one stitching via, at a legal via site inside it, so it ties
    to the pour on the other layer. dense=True (end of routing) instead puts
    vias on a 3 mm lattice over every island, so islands that only reach an
    isolated island on the other layer get tied in too."""
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    anchors = [(to_mm(t.GetPosition().x), to_mm(t.GetPosition().y)) for t in board.GetTracks()
               if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
    anchors += [(to_mm(p.GetPosition().x), to_mm(p.GetPosition().y)) for fp in board.GetFootprints()
                for p in fp.Pads() if p.GetNetname() == net and p.GetDrillSizeX() > 0]
    ni = board.FindNet(net)
    added = 0
    for z in board.Zones():
        if z.GetNetname() != net:
            continue
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not z.IsOnLayer(layer):
                continue
            polys = z.GetFilledPolysList(layer)
            for k in range(polys.OutlineCount()):
                ol = polys.Outline(k)
                bb = ol.BBox()
                xa, ya, xb, yb = to_mm(bb.GetLeft()), to_mm(bb.GetTop()), to_mm(bb.GetRight()), to_mm(bb.GetBottom())
                if (xb - xa) * (yb - ya) < 1.0:
                    continue
                if not dense and any(xa <= x <= xb and ya <= y <= yb and ol.PointInside(pcbnew.VECTOR2I(mm(x), mm(y)))
                                     for x, y in anchors):
                    continue
                blk, viabad, j0, i0 = grid.window(net, xa, ya, xb, yb, 0.0)
                cx, cy = (xa + xb) / 2, (ya + yb) / 2
                js, is_ = np.nonzero(~viabad)
                if len(js) == 0:
                    continue
                X = grid.x0 + (is_ + i0) * RES
                Y = grid.y0 + (js + j0) * RES
                if dense:
                    # lattice points: candidates nearest to each 3 mm grid node
                    order, seen = [], set()
                    for q in np.argsort((X % 3.0 - 1.5) ** 2 + (Y % 3.0 - 1.5) ** 2):
                        key = (int(X[q] // 3.0), int(Y[q] // 3.0))
                        if key not in seen:
                            seen.add(key)
                            order.append(q)
                else:
                    order = np.argsort((X - cx) ** 2 + (Y - cy) ** 2)[:400]
                placed_here = 0
                for q in order:
                    qx, qy = float(X[q]), float(Y[q])
                    pt = pcbnew.VECTOR2I(mm(qx), mm(qy))
                    # well inside the island, so the via lands in copper on this layer
                    if dense and any(math.hypot(qx - x, qy - y) < 2.0 for x, y in anchors):
                        continue
                    if not grid.via_edge_ok(qx, qy):
                        continue
                    if ol.PointInside(pt) and all(ol.PointInside(pcbnew.VECTOR2I(mm(qx + dx), mm(qy + dy)))
                                                  for dx, dy in ((0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4))):
                        # the via site may have been taken by a via added just now
                        if any(math.hypot(qx - x, qy - y) < VIA_D + 0.3 for x, y, _ in grid.holes[-50:]):
                            continue
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(pt); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
                        board.Add(v)
                        grid.add(net, ("seg", 2, qx, qy, qx, qy, VIA_D / 2))
                        grid.holes.append((qx, qy, VIA_DRILL))
                        anchors.append((qx, qy))
                        added += 1
                        placed_here += 1
                        if not dense or placed_here >= 60:
                            break
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    return added


def fanout_pad(board, grid, x, y, lay, net="GND", lock=False):
    """Short track from a pad to the nearest legal via site, and a via there."""
    ni = board.FindNet(net)
    for margin in (1.5, 3.0, 6.0):
        blk, viabad, j0, i0 = grid.window(net, x, y, x, y, margin)
        starts = item_cells(grid, x, y, [lay], j0, i0, blk.shape, rad=2, blk=blk)
        js, is_ = np.nonzero(~viabad)
        goals = [(lay, int(j), int(i)) for j, i in zip(js, is_) if not blk[lay, j, i]
                 and grid.via_edge_ok(grid.x0 + (int(i) + i0) * RES, grid.y0 + (int(j) + j0) * RES)]
        if not goals:
            continue
        p = astar(blk, viabad, starts, goals, limit=blk.size)
        if not p:
            continue
        rid = getattr(grid, "next_rid", 0) + 1
        add_path(board, grid, p, net, j0, i0, (x, y, [lay]), None)
        l, j, i = p[-1]
        vx, vy = float(grid.x0 + (int(i) + i0) * RES), float(grid.y0 + (int(j) + j0) * RES)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
        board.Add(v)
        grid.add(net, ("seg", 2, vx, vy, vx, vy, VIA_D / 2))
        grid.holes.append((vx, vy, VIA_DRILL))
        if lock:   # part of the fixed copper: never ripped
            v.SetLocked(True)
            for item, _, _ in grid.routes.pop(rid, []):
                item.SetLocked(True)
        return True
    return False


def plane_nets(board):
    """Nets that reach every pad through a via: GND always (pours + vias), and
    on 4-layer boards +5V too (inner planes)."""
    return ["GND", "+5V"] if board.GetCopperLayerCount() >= 4 else ["GND"]


def prefan_gnd(board, grid, net="GND"):
    """Before routing: every surface GND pad gets its own locked via, so
    ground never depends on the pour reaching a pad between routed tracks.
    (Also used for +5V on boards with a +5V plane.)"""
    vias = [(to_mm(t.GetPosition().x), to_mm(t.GetPosition().y)) for t in board.GetTracks()
            if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
    done = failed = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != net or pad.GetDrillSizeX() > 0:
                continue
            x, y = to_mm(pad.GetPosition().x), to_mm(pad.GetPosition().y)
            if any(math.hypot(x - vx, y - vy) < 1.6 for vx, vy in vias):
                continue
            lay = 0 if pad.IsOnLayer(pcbnew.F_Cu) else 1
            if fanout_pad(board, grid, x, y, lay, net, lock=True):
                vias.append((x, y))
                done += 1
            else:
                failed += 1
    return done, failed


def gnd_pad_fanout(board, grid, path, net="GND"):
    """A GND pad that the pour cannot reach (enclosed by tracks, no room for
    thermal spokes) gets a short track to the nearest legal via site and a
    via there, into the pour on the other layer."""
    txt = open(run_drc(path)).read()
    pads = []
    for block in txt.split("[unconnected_items]")[1:]:
        pts = re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", block)[:2]
        for x, y, desc in pts:
            if desc.startswith("Pad") and f"[{net}]" in desc and any(d.startswith("Zone") for _, _, d in pts):
                lay = 1 if "B.Cu" in desc and "F.Cu" not in desc else 0
                pads.append((float(x), float(y), lay))
    ni = board.FindNet(net)
    done = 0
    for x, y, lay in pads:
        for margin in (1.5, 3.0, 6.0):
            blk, viabad, j0, i0 = grid.window(net, x, y, x, y, margin)
            starts = item_cells(grid, x, y, [lay], j0, i0, blk.shape, rad=2, blk=blk)
            js, is_ = np.nonzero(~viabad)
            goals = [(lay, int(j), int(i)) for j, i in zip(js, is_) if not blk[lay, j, i]
                     and grid.via_edge_ok(grid.x0 + (int(i) + i0) * RES, grid.y0 + (int(j) + j0) * RES)]
            if not goals:
                continue
            p = astar(blk, viabad, starts, goals, limit=blk.size)
            if not p:
                continue
            add_path(board, grid, p, net, j0, i0, (x, y, [lay]), None)
            l, j, i = p[-1]
            vx, vy = grid.x0 + (i + i0) * RES, grid.y0 + (j + j0) * RES
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
            board.Add(v)
            grid.add(net, ("seg", 2, vx, vy, vx, vy, VIA_D / 2))
            grid.holes.append((vx, vy, VIA_DRILL))
            done += 1
            break
    return done


def gnd_components(board, grid, net="GND"):
    """Connected pieces of the GND copper: both pours (fill polygons with their
    holes, thermal spokes included), GND pads, tracks and vias, joined across
    layers by vias and plated holes. Returns (label grid (2, ny, nx), sizes)."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import label
    ny, nx = grid.ny, grid.nx
    occ = np.zeros((2, ny, nx), bool)

    def pix(p):
        return ((to_mm(p.x) - grid.x0) / RES, (to_mm(p.y) - grid.y0) / RES)

    for z in board.Zones():
        if z.GetNetname() != net:
            continue
        for li, layer in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)):
            if not z.IsOnLayer(layer):
                continue
            polys = z.GetFilledPolysList(layer)
            img = Image.new("1", (nx, ny), 0)
            d = ImageDraw.Draw(img)
            for k in range(polys.OutlineCount()):
                ol = polys.COutline(k)
                d.polygon([pix(ol.CPoint(i)) for i in range(ol.PointCount())], fill=1)
                for h in range(polys.HoleCount(k)):
                    hl = polys.CHole(k, h)
                    d.polygon([pix(hl.CPoint(i)) for i in range(hl.PointCount())], fill=0)
            occ[li] |= np.array(img, dtype=bool)
    tmp = np.zeros((2, ny, nx), np.int16)
    links = []
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        sh = track_shape(t)
        # exact copper, no clearance: draw with the inflation cancelled
        r = sh[6] - (CLEAR + MARGIN + W_TRACK / 2)
        grid.draw(tmp, sh[:6] + (r,), 1, 0, 0)
        if sh[1] == 2:
            links.append(grid.cell(sh[2], sh[3]))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != net:
                continue
            bb = pad.GetBoundingBox()
            xa, ya, xb, yb = to_mm(bb.GetLeft()), to_mm(bb.GetTop()), to_mm(bb.GetRight()), to_mm(bb.GetBottom())
            i0, i1 = int(math.ceil((xa - grid.x0) / RES)), int(math.floor((xb - grid.x0) / RES)) + 1
            j0, j1 = int(math.ceil((ya - grid.y0) / RES)), int(math.floor((yb - grid.y0) / RES)) + 1
            for li, layer in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)):
                if pad.IsOnLayer(layer):
                    occ[li, max(0, j0):j1, max(0, i0):i1] = True
            if pad.GetDrillSizeX() > 0:
                links.append(grid.cell(to_mm(pad.GetPosition().x), to_mm(pad.GetPosition().y)))
    occ |= tmp > 0
    st = np.ones((3, 3), bool)
    lab0, n0 = label(occ[0], structure=st)
    lab1, n1 = label(occ[1], structure=st)
    lab1 = np.where(lab1 > 0, lab1 + n0, 0)
    parent = list(range(n0 + n1 + 1))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for ci, cj in links:
        if 0 <= cj < ny and 0 <= ci < nx and lab0[cj, ci] and lab1[cj, ci]:
            parent[find(lab0[cj, ci])] = find(lab1[cj, ci])
    roots = np.array([find(k) for k in range(n0 + n1 + 1)])
    comp = np.stack([roots[lab0], roots[lab1]])
    comp[~occ] = 0
    ids, counts = np.unique(comp[comp > 0], return_counts=True)
    return comp, dict(zip(ids.tolist(), counts.tolist()))


def gnd_connect(board, grid, fixed=None, net="GND", rip=True):
    """Connect every GND piece to the largest one at their closest points."""
    from scipy.ndimage import distance_transform_edt
    comp, sizes = gnd_components(board, grid, net)
    if len(sizes) <= 1:
        return 0, 0
    main_id = max(sizes, key=sizes.get)
    dts = [distance_transform_edt(comp[l] != main_id, return_indices=True) for l in (0, 1)]
    done = failed = 0
    for cid in sorted(sizes, key=sizes.get, reverse=True):
        if cid == main_id:
            continue
        best = None
        for l in (0, 1):
            js, is_ = np.nonzero(comp[l] == cid)
            if len(js) == 0:
                continue
            d = dts[l][0][js, is_]
            k = int(np.argmin(d))
            if best is None or d[k] < best[0]:
                tj, ti = dts[l][1][0][js[k], is_[k]], dts[l][1][1][js[k], is_[k]]
                best = (d[k], l, (js[k], is_[k]), (tj, ti))
        if best is None:
            continue
        _, l, (ja, ia), (jb, ib) = best
        a = (float(grid.x0 + int(ia) * RES), float(grid.y0 + int(ja) * RES), [int(l)])
        b = (float(grid.x0 + int(ib) * RES), float(grid.y0 + int(jb) * RES), [int(l)])
        ok = route_pair(board, grid, net, a, b)
        if not ok and rip:
            fixed = fixed or Grid(board, fixed_only=True)
            ok = rip_and_route(board, grid, fixed, net, a, b) is not None
        done += bool(ok)
        failed += not ok
    return done, failed


def ground_endgame(board, grid, path):
    n = gnd_pad_fanout(board, grid, path)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n2 = stitch_gnd(board, grid, dense=True)
    board.Save(path)
    print(f"GND: fanned out {n} pads, {n2} stitching vias", flush=True)
    for it in range(4):
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        ok, bad = gnd_connect(board, grid)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)
        pairs = drc_unconnected(board, path)     # whatever rip-up displaced
        print(f"GND pass {it + 1}: joined {ok} pieces, {bad} failed; {len(pairs)} other pairs open", flush=True)
        if not pairs and not bad:
            break
        fixed = Grid(board, fixed_only=True)
        L = lambda p: math.hypot(p[1][0][0] - p[1][1][0], p[1][0][1] - p[1][1][1])
        for net, (a, b) in sorted(pairs, key=L):
            if not route_pair(board, grid, net, a, b):
                rip_and_route(board, grid, fixed, net, a, b)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)


def main(path, rounds=4, max_rips=60):
    board = pcbnew.LoadBoard(path)
    run_drc(path)
    if remove_violators(board, path):
        board.Save(path)
    grid = Grid(board)       # zones stay; they are refilled after routing
    planes = board.GetCopperLayerCount() >= 4
    for pn in plane_nets(board):
        ok, bad = prefan_gnd(board, grid, pn)
        if ok or bad:
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
            board.Save(path)
            print(f"{pn} pre-fanout: {ok} pads, {bad} without a via site", flush=True)
    for rnd in range(rounds):
        n = stitch_gnd(board, grid)
        board.Save(path)
        print(f"stitched {n} GND pour islands", flush=True)
        pairs = drc_unconnected(board, path)
        print(f"round {rnd + 1}: {len(pairs)} unconnected pairs", flush=True)
        if not pairs:
            break
        done = 0
        # shortest first: local hops inside a driver cluster must not be
        # walled in by long power and gate routes
        # ... then the longest: long buses need corridors, medium routes can detour
        L = lambda p: math.hypot(p[1][0][0] - p[1][1][0], p[1][0][1] - p[1][1][1])
        pairs.sort(key=lambda p: (0, L(p)) if L(p) < LOCAL else (1, -L(p)))
        failed = []
        for net, (a, b) in pairs:
            ok = route_pair(board, grid, net, a, b)
            print(net, "routed" if ok else "FAILED", flush=True)
            done += ok
            if not ok:
                failed.append((net, a, b))
        if failed and rnd < rounds - 1:
            fixed = Grid(board, fixed_only=True)
            for net, a, b in failed[:max_rips]:
                r = rip_and_route(board, grid, fixed, net, a, b)
                print(net, "rip-up:", "no path" if r is None else f"routed, {r} items ripped", flush=True)
                done += r is not None
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)
        if done == 0:
            break
    # ground endgame (2-layer boards; a GND plane makes it unnecessary): fan
    # out GND pads the pour cannot reach, then stitch every pour island densely
    board.Save(path)
    if planes:
        pass
    else:
        ground_endgame(board, grid, path)
    for _ in range(2):                    # repair: clearance errors -> remove and re-route
        board.Save(path)
        run_drc(path)
        if not drc_violators(path):
            break
        n = remove_violators(board, path)
        print(f"repair: removed {n} items in clearance errors", flush=True)
        grid = Grid(board)
        for net, (a, b) in sorted(drc_unconnected(board, (board.Save(path), path)[1]),
                                  key=lambda p: math.hypot(p[1][0][0] - p[1][1][0], p[1][0][1] - p[1][1][1])):
            print(net, "routed" if route_pair(board, grid, net, a, b) else "FAILED", flush=True)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)
    left = drc_unconnected(None, path)
    print(f"remaining unconnected: {len(left)}; clearance-type errors: {len(drc_violators(path))}")


if __name__ == "__main__":
    main(sys.argv[1], rounds=int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    sys.stdout.flush()
    os._exit(0)      # KiCad's SWIG objects can segfault in interpreter teardown
