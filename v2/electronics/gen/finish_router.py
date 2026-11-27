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
W_TRACK = 0.25
CLEAR = 0.2
VIA_D, VIA_DRILL = 0.6, 0.3
EDGE = 0.5
HOLE_GAP = 0.3       # hole-to-hole (board rule 0.25) plus grid margin
MARGIN = 0.05        # extra clearance: a diagonal grid step cuts ~0.035 mm closer
VIA_GAP = 8          # cells between two layer changes of one route
NET_WIDTH = {"+5V": 0.6}   # power: wider where it fits, else W_TRACK
mm = pcbnew.FromMM
to_mm = pcbnew.ToMM


def run_drc(path):
    """KiCad's DRC corrupts SWIG type info for later calls in the same
    process, so it always runs in a child interpreter."""
    import subprocess
    rep = path + ".drc.txt"
    subprocess.run([sys.executable, "-c",
                    "import pcbnew,sys; b=pcbnew.LoadBoard(sys.argv[1]); "
                    "pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)", path, rep], check=True)
    return rep


def drc_unconnected(board, path):
    txt = open(run_drc(path)).read()
    pairs = []
    for block in txt.split("[unconnected_items]")[1:]:
        pts = re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", block)[:2]
        if len(pts) < 2:
            continue
        net = re.search(r"\[([^\]]+)\]", pts[0][2]).group(1)
        items = []
        for x, y, desc in pts:
            layers = []
            if "F.Cu" in desc: layers.append(0)
            if "B.Cu" in desc: layers.append(1)
            if "PTH" in desc or not layers: layers = [0, 1]
            items.append((float(x), float(y), layers))
        pairs.append((net, items))
    return pairs


class Grid:
    """Obstacle counts for the whole board, built once. Each cell counts the
    inflated copper items over it; a net's own items are subtracted inside the
    search window, and new routes are added as they are made."""

    def __init__(self, board):
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = to_mm(bb.GetLeft()), to_mm(bb.GetTop())
        self.nx = int((to_mm(bb.GetRight()) - self.x0) / RES) + 1
        self.ny = int((to_mm(bb.GetBottom()) - self.y0) / RES) + 1
        self.board = board
        self.cnt = np.zeros((2, self.ny, self.nx), np.int16)
        self.items = {}                  # net -> list of shapes
        self.holes = []                  # (x, y, drill) of every via and plated hole, any net
        for t in board.GetTracks():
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

    def cell(self, x, y):
        return int(round((x - self.x0) / RES)), int(round((y - self.y0) / RES))

    def add(self, net, sh):
        self.items.setdefault(net, []).append(sh)
        self.draw(self.cnt, sh, 1, 0, 0)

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
            i0 = max(0, int((xa - infl - self.x0) / RES) - i_off)
            i1 = min(nx, int((xb + infl - self.x0) / RES) + 2 - i_off)
            j0 = max(0, int((ya - infl - self.y0) / RES) - j_off)
            j1 = min(ny, int((yb + infl - self.y0) / RES) + 2 - j_off)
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
        e = int(round((EDGE + W_TRACK / 2) / RES))
        if j0 < e: blk[:, :e - j0, :] = True
        if i0 < e: blk[:, :, :e - i0] = True
        if j1 > self.ny - e: blk[:, (self.ny - e) - j0:, :] = True
        if i1 > self.nx - e: blk[:, :, (self.nx - e) - i0:] = True
        vr = int(math.ceil((VIA_D / 2 + CLEAR - W_TRACK / 2) / RES))
        yy, xx = np.mgrid[-vr:vr + 1, -vr:vr + 1]
        viabad = binary_dilation(blk[0] | blk[1], structure=(xx * xx + yy * yy) <= vr * vr)
        # hole-to-hole spacing applies to every net, own vias included
        X = self.x0 + (np.arange(i0, i1)) * RES
        Y = self.y0 + (np.arange(j0, j1)) * RES
        for hx, hy, hd in self.holes:
            r = hd / 2 + VIA_DRILL / 2 + HOLE_GAP
            if X[0] - r <= hx <= X[-1] + r and Y[0] - r <= hy <= Y[-1] + r:
                ia, ib = np.searchsorted(X, hx - r), np.searchsorted(X, hx + r)
                ja, jb = np.searchsorted(Y, hy - r), np.searchsorted(Y, hy + r)
                xx2, yy2 = np.meshgrid(X[ia:ib], Y[ja:jb])
                viabad[ja:jb, ia:ib] |= (xx2 - hx) ** 2 + (yy2 - hy) ** 2 <= r * r
        return blk, viabad, j0, i0


def astar(blk, viabad, starts, goals):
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
        if n > 4_000_000:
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
            if nc < cost.get(t, 1e18):
                cost[t] = nc
                came[t] = s
                heapq.heappush(openq, (nc + h(t), nc, t))
    return None


def item_cells(grid, x, y, layers, j0, i0, shape, rad=3):
    ci, cj = grid.cell(x, y)
    out = []
    for l in layers:
        for dj in range(-rad, rad + 1):
            for di in range(-rad, rad + 1):
                j, i = cj + dj - j0, ci + di - i0
                if 0 <= j < shape[1] and 0 <= i < shape[2]:
                    out.append((l, j, i))
    return out


def add_path(board, grid, path, netname, j0=0, i0=0, a=None, b=None, w=W_TRACK):
    ni = board.FindNet(netname)
    pts = [(grid.x0 + (i + i0) * RES, grid.y0 + (j + j0) * RES, l) for l, j, i in path]
    # start and end exactly on the two items (thin stubs, so a wide power
    # track never crowds a small pad), so the copper overlaps them
    for anchor, end in ((a, pts[0]), (b, pts[-1])):
        if anchor is not None and math.hypot(anchor[0] - end[0], anchor[1] - end[1]) > 1e-6:
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(mm(anchor[0]), mm(anchor[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(end[0]), mm(end[1])))
            t.SetLayer(pcbnew.F_Cu if end[2] == 0 else pcbnew.B_Cu); t.SetWidth(mm(W_TRACK)); t.SetNet(ni)
            board.Add(t)
            grid.add(netname, ("seg", end[2], anchor[0], anchor[1], end[0], end[1], W_TRACK / 2))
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
            grid.add(netname, ("seg", a[2], a[0], a[1], b[0], b[1], w / 2))
    for p in pts[1:]:
        if p[2] != run[-1][2]:
            if len(run) > 1:
                flush(run)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
            board.Add(v)
            grid.add(netname, ("seg", 2, p[0], p[1], p[0], p[1], VIA_D / 2))
            grid.holes.append((p[0], p[1], VIA_DRILL))
            run = [p]
        else:
            run.append(p)
    if len(run) > 1:
        flush(run)


def widen(blk, w):
    """Blocked map for a track of width w (the grid is inflated for W_TRACK)."""
    k = int(math.ceil((w - W_TRACK) / 2 / RES))
    if k <= 0:
        return blk
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    st = (xx * xx + yy * yy) <= k * k
    return np.stack([binary_dilation(blk[l], structure=st) for l in range(2)])


def route_pair(board, grid, net, a, b):
    widths = [NET_WIDTH[net], W_TRACK] if net in NET_WIDTH else [W_TRACK]
    for margin in (6.0, 20.0, 80.0):
        blk0, viabad, j0, i0 = grid.window(net, a[0], a[1], b[0], b[1], margin)
        for w in widths:
            blk = widen(blk0, w)
            s = item_cells(grid, *a, j0, i0, blk.shape)
            g = item_cells(grid, *b, j0, i0, blk.shape)
            p = astar(blk, viabad, s, g)
            if p:
                add_path(board, grid, p, net, j0, i0, a, b, w)
                return True
    return False


def drc_violators(path):
    """Unlocked tracks/vias named in clearance-type DRC errors (from the last report)."""
    txt = open(path + ".drc.txt").read()
    hits = []
    for kind in ("clearance", "hole_clearance", "hole_near_hole", "shorting_items", "tracks_crossing"):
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
                board.Remove(t)
                gone += 1
                break
    return gone


def main(path, rounds=4):
    board = pcbnew.LoadBoard(path)
    run_drc(path)
    if remove_violators(board, path):
        board.Save(path)
    grid = Grid(board)       # zones stay; they are refilled after routing
    for rnd in range(rounds):
        pairs = drc_unconnected(board, path)
        print(f"round {rnd + 1}: {len(pairs)} unconnected pairs", flush=True)
        if not pairs:
            break
        done = 0
        for net, (a, b) in pairs:
            ok = route_pair(board, grid, net, a, b)
            print(net, "routed" if ok else "FAILED", flush=True)
            done += ok
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)
        if done == 0:
            break
    left = drc_unconnected(None, path)
    print(f"remaining unconnected: {len(left)}; clearance-type errors: {len(drc_violators(path))}")


if __name__ == "__main__":
    main(sys.argv[1])
