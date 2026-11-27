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
    def __init__(self, board):
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = to_mm(bb.GetLeft()), to_mm(bb.GetTop())
        self.nx = int((to_mm(bb.GetRight()) - self.x0) / RES) + 1
        self.ny = int((to_mm(bb.GetBottom()) - self.y0) / RES) + 1
        self.board = board

    def cell(self, x, y):
        return int(round((x - self.x0) / RES)), int(round((y - self.y0) / RES))

    def build(self, netname):
        blk = np.zeros((2, self.ny, self.nx), bool)
        X = self.x0 + np.arange(self.nx) * RES
        Y = self.y0 + np.arange(self.ny) * RES
        infl = CLEAR + W_TRACK / 2

        def seg(layer, ax, ay, bx, by, r):
            r += infl
            i0, i1 = max(0, int((min(ax, bx) - r - self.x0) / RES)), min(self.nx, int((max(ax, bx) + r - self.x0) / RES) + 2)
            j0, j1 = max(0, int((min(ay, by) - r - self.y0) / RES)), min(self.ny, int((max(ay, by) + r - self.y0) / RES) + 2)
            if i0 >= i1 or j0 >= j1:
                return
            xx, yy = np.meshgrid(X[i0:i1], Y[j0:j1])
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
            d2 = (xx - (ax + t * dx)) ** 2 + (yy - (ay + t * dy)) ** 2
            for l in ([layer] if layer in (0, 1) else [0, 1]):
                blk[l, j0:j1, i0:i1] |= d2 <= r * r

        def box(layers, xa, ya, xb, yb):
            i0, i1 = max(0, int((xa - infl - self.x0) / RES)), min(self.nx, int((xb + infl - self.x0) / RES) + 2)
            j0, j1 = max(0, int((ya - infl - self.y0) / RES)), min(self.ny, int((yb + infl - self.y0) / RES) + 2)
            for l in layers:
                blk[l, j0:j1, i0:i1] = True

        for t in self.board.GetTracks():
            if t.GetNetname() == netname:
                continue
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                seg(2, to_mm(p.x), to_mm(p.y), to_mm(p.x), to_mm(p.y), to_mm(t.GetWidth()) / 2)
            else:
                l = 0 if t.GetLayer() == pcbnew.F_Cu else 1
                seg(l, to_mm(t.GetStart().x), to_mm(t.GetStart().y), to_mm(t.GetEnd().x), to_mm(t.GetEnd().y), to_mm(t.GetWidth()) / 2)
        for fp in self.board.GetFootprints():
            for pad in fp.Pads():
                same = pad.GetNetname() == netname and netname != ""
                bbx = pad.GetBoundingBox()
                layers = []
                if pad.IsOnLayer(pcbnew.F_Cu): layers.append(0)
                if pad.IsOnLayer(pcbnew.B_Cu): layers.append(1)
                if pad.GetDrillSizeX() > 0 and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    layers = [0, 1]
                if same:
                    continue
                box(layers, to_mm(bbx.GetLeft()), to_mm(bbx.GetTop()), to_mm(bbx.GetRight()), to_mm(bbx.GetBottom()))
        e = int(round((EDGE + W_TRACK / 2) / RES))
        blk[:, :e, :] = blk[:, -e:, :] = True
        blk[:, :, :e] = blk[:, :, -e:] = True
        # via sites need clearance on both layers
        vr = int(math.ceil((VIA_D / 2 + CLEAR - W_TRACK / 2) / RES))
        both = blk[0] | blk[1]
        yy, xx = np.mgrid[-vr:vr + 1, -vr:vr + 1]
        viabad = binary_dilation(both, structure=(xx * xx + yy * yy) <= vr * vr)
        return blk, viabad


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


def item_cells(grid, blk, x, y, layers, rad=3):
    ci, cj = grid.cell(x, y)
    out = []
    for l in layers:
        for dj in range(-rad, rad + 1):
            for di in range(-rad, rad + 1):
                j, i = cj + dj, ci + di
                if 0 <= j < grid.ny and 0 <= i < grid.nx:
                    out.append((l, j, i))
    return out


def add_path(board, grid, path, netname):
    ni = board.FindNet(netname)
    pts = [(grid.x0 + i * RES, grid.y0 + j * RES, l) for l, j, i in path]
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
            t.SetLayer(pcbnew.F_Cu if a[2] == 0 else pcbnew.B_Cu); t.SetWidth(mm(W_TRACK)); t.SetNet(ni)
            board.Add(t)
    for p in pts[1:]:
        if p[2] != run[-1][2]:
            if len(run) > 1:
                flush(run)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(ni)
            board.Add(v)
            run = [p]
        else:
            run.append(p)
    if len(run) > 1:
        flush(run)


def main(path):
    board = pcbnew.LoadBoard(path)
    pairs = drc_unconnected(board, path)
    print(f"{len(pairs)} unconnected pairs")
    grid = Grid(board)       # zones stay; they are refilled after routing
    done = 0
    for net, (a, b) in pairs:
        if net == "GND":
            continue          # the pours connect GND
        blk, viabad = grid.build(net)
        s = item_cells(grid, blk, *a)
        g = item_cells(grid, blk, *b)
        p = astar(blk, viabad, s, g)
        print(net, "routed" if p else "FAILED", len(p) if p else "")
        if p:
            add_path(board, grid, p, net)
            done += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(path)
    left = drc_unconnected(None, path)
    print(f"routed {done}; remaining unconnected: {len(left)}")


if __name__ == "__main__":
    main(sys.argv[1])
