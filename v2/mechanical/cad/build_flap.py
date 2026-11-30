"""Check and export the real-size hinged flap and its Stage 0 test block (decision 42).

  python3 build_flap.py            checks, then 3MF plates in ../export/
  python3 build_flap.py --render   also ../renders/flap_*.png
"""
import json
import os
import subprocess
import sys
import tempfile

RENDER_TOO = "--render" in sys.argv
sys.argv = sys.argv[:1]                      # build.py reads its own flags

import cadquery as cq                        # noqa: E402
import numpy as np                           # noqa: E402

import build as B                            # noqa: E402
import flipflaps_cad as F                      # noqa: E402
import flap_cad as FC                        # noqa: E402
from mf3 import write_3mf                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RENDERS = os.path.join(HERE, "..", "renders")
RENDER_JS = os.path.join(HERE, "..", "render", "render.mjs")
WHITE, BLACK = 1, 2


def vol(w):
    return sum(s.Volume() for s in w.solids().vals()) if w.vals() else 0.0


def overlap(a, b):
    return vol(a.intersect(b))


def single_solid(w, what):
    assert w.val().isValid() and len(w.solids().vals()) == 1, what


def check():
    out = {}
    blk, inlay = FC.block()
    blk_all = blk.union(inlay)
    cb = FC.coil_base()
    single_solid(blk_all, "block")
    single_solid(cb, "coil base")
    for disc in FC.DISCS:
        fl = FC.flap(disc)
        single_solid(fl, f"flap {disc}")
        d, l = FC.disc_size(disc)
        dl = FC.delta(disc)
        rod = FC.ycyl(FC.ROD / 2, -FC.PITCH, FC.PITCH)
        assert overlap(fl, rod) < 1e-4, "the rod rubs in the bore"
        for xc in np.arange(FC.R_K + d / 2 + 0.3, -dl - 0.01, -0.25):       # the disc slides in from the hinge edge
            assert overlap(fl, FC.zcyl(d / 2, -l / 2, l / 2, x=xc)) < 1e-4, f"{disc}: disc catches at x {xc:.2f}"
        assert overlap(rod, FC.zcyl(d / 2, -l / 2, l / 2, x=-dl + FC.FL["disc_play"] + 0.05)) > 1e-3, \
            f"{disc}: the rod doesn't keep the disc in"
        skin = (FC.T - (l + F.PX["tunnel_clear"])) / 2
        assert skin >= 0.55, f"{disc}: {skin:.2f} mm skin over the slot"
        out[disc] = dict(delta=round(dl, 2), skin=round(skin, 2))
    assert FC.R_K - FC.BORE / 2 >= 0.6, "knuckle wall"
    fl = FC.flap()
    for th in range(0, 181, 10):                                            # swings over, lies flat both ways
        assert overlap(blk_all, FC.flap_at(fl, th, 1, 1)) < 1e-3, f"flap hits the block at {th}"
    for ta in (0, 45, 90, 135, 180):                                        # neighbours never touch
        for tb in (0, 45, 90, 135, 180):
            assert overlap(FC.flap_at(fl, ta, 0, 1), FC.flap_at(fl, tb, 1, 1)) < 1e-4, f"neighbours touch {ta}/{tb}"
    for dh in (-0.35, 0.35):                                                # every CD54 fits, tall or short
        for i, j in ((0, 0), (1, 1), (2, 2)):
            c = FC.coil_body(i, j, dh)
            assert overlap(blk_all, c) < 1e-4 and overlap(cb, c) < 1e-4, f"coil {i},{j} {dh:+}"
    assert overlap(blk_all, cb) < 1e-3, "block and coil base overlap"
    out.update(flap_length=round(FC.LF, 2), hinge_height=round(FC.ZA, 2), coil_gap=FC.COIL_GAP,
               disc_to_coil=round(FC.ZA - 0.5 + FC.COIL_GAP, 2))
    return out, blk, inlay, cb


def obj(name, parts, at):
    """parts [(part name, shape, filament)] -> one 3MF object at (x, y) from the bed centre."""
    meshes = [(pn, *B.tess(sh), ex) for pn, sh, ex in parts]
    allv = np.vstack([v for _, v, _, _ in meshes])
    lo, hi = allv.min(0), allv.max(0)
    shift = np.array([(lo[0] + hi[0]) / 2 - 128 - at[0], (lo[1] + hi[1]) / 2 - 128 - at[1], lo[2]])
    return dict(name=name, offset=(0, 0, 0),
                parts=[dict(name=pn, vertices=v - shift, triangles=t, extruder=ex) for pn, v, t, ex in meshes])


def export(blk, inlay, cb):
    for disc in FC.DISCS:
        fl = FC.flap(disc)
        w, b = (fl.intersect(FC.box(-20, 20, -20, 20, 0, 20)), fl.intersect(FC.box(-20, 20, -20, 20, -20, 0)))
        B.plate(f"flap_plate_{disc}", 4, 3, f"flap_{disc}", [("white", w, WHITE), ("black", b, BLACK)], gap=2.0)
    write_3mf(os.path.join(B.OUT, "flap_block_3x3.3mf"),
              [obj("flap_block_3x3", [("black", blk, BLACK), ("white_halves", inlay, WHITE)], (0, 0))],
              title="flap_block_3x3")
    write_3mf(os.path.join(B.OUT, "flap_coil_base_3x3.3mf"), [obj("flap_coil_base_3x3", [("base", cb, BLACK)], (0, 0))],
              title="flap_coil_base_3x3")
    shims = []
    for k, (t, n) in enumerate(((0.6, 9), (1.0, 9), (1.4, 9), (0.8, 4), (1.2, 4))):
        s = F.shim(t)
        for m in range(n):
            shims.append(obj(f"shim_{t:.1f}mm_{m + 1}", [(f"shim_{t:.1f}mm", s, BLACK)], (-60 + m * 8.5, -40 + k * 20)))
    write_3mf(os.path.join(B.OUT, "flap_shims.3mf"), shims, title="flap_shims")


def render(blk, inlay, cb):
    """An iso view of the test block (centre flap mid-flip) and a section through a cell."""
    os.makedirs(RENDERS, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="flap_render_")

    def stl(shape, name):
        cq.exporters.export(shape, os.path.join(tmp, name + ".stl"), tolerance=0.02, angularTolerance=0.1)
        return name + ".stl"

    fl = FC.flap()
    fw, fb = fl.intersect(FC.box(-20, 20, -20, 20, 0, 20)), fl.intersect(FC.box(-20, 20, -20, 20, -20, 0))
    d, l = FC.disc_size()
    disc = FC.zcyl(d / 2, -l / 2, l / 2, x=-FC.delta())
    ch = F.COIL["body_h"]
    core = (cq.Workplane("XY").rect(F.COIL["body_x"], F.COIL["body_y"]).extrude(0.8)
            .union(cq.Workplane("XY").circle(1.1).extrude(ch))
            .union(cq.Workplane("XY").circle(2.6).extrude(0.7).translate((0, 0, ch - 0.7))))
    wind = cq.Workplane("XY").circle(2.4).circle(1.1).extrude(ch - 1.6).translate((0, 0, 0.85))
    rod = FC.ycyl(FC.ROD / 2, -FC.MARGIN + 1, 3 * FC.PITCH + FC.MARGIN - 1)
    W, Bk, BR, GREY = "#f1efe7", "#1d1d1f", "#c9a24a", "#9aa0a6"
    states = {(i, j): (0 if (i + j) % 2 == 0 else 180) for i in range(3) for j in range(3)}
    states[(1, 1)] = 70

    def flaps(cut=None):
        it = []
        for (i, j), th in states.items():
            for part, col, nm in ((fw, W, "w"), (fb, Bk, "b"), (disc, GREY, "d")):
                s = FC.flap_at(part, th, i, j)
                if cut is not None:
                    s = s.intersect(cut)
                    if not s.vals():
                        continue
                it.append(dict(stl=stl(s, f"{nm}{i}{j}{'c' if cut is not None else ''}"), color=col,
                               metal=0.6 if nm == "d" else 0))
        return it

    coil_inst = [[(i + 0.5) * FC.PITCH, (j + 0.5) * FC.PITCH, FC.ZP, 0, 0, 0] for i in range(3) for j in range(3)]
    items = [dict(stl=stl(blk, "blk"), color="#2b2b2e"), dict(stl=stl(inlay, "inl"), color=W),
             dict(stl=stl(cb, "cb"), color="#d8d4c8"),
             dict(stl=stl(core, "core"), color="#5a4632", instances=coil_inst),
             dict(stl=stl(wind, "wind"), color="#b87333", metal=0.4, instances=coil_inst)]
    items += [dict(stl=stl(rod.translate(((i + 0.5) * FC.PITCH, 0, FC.ZA)), f"rod{i}"), color=BR, metal=0.5)
              for i in range(3)]
    _render(tmp, "flap_block_3x3", items + flaps(), dict(pos=[95, -75, 110], target=[22.5, 22.5, -1], fov=30, up=[0, 0, 1]))
    # section: cut at the middle of row 1, looking along +y
    keep = FC.box(-20, 80, 1.5 * FC.PITCH, 80, -30, 30)
    cy = 1.5 * FC.PITCH
    sec = [dict(stl=stl(blk.intersect(keep), "blk_s"), color="#55555a"), dict(stl=stl(inlay.intersect(keep), "inl_s"), color=W),
           dict(stl=stl(cb.intersect(keep), "cb_s"), color="#d8d4c8")]
    for i in range(3):
        cx = (i + 0.5) * FC.PITCH
        sec.append(dict(stl=stl(core.translate((cx, cy, FC.ZP)).intersect(keep), f"core_s{i}"), color="#5a4632"))
        sec.append(dict(stl=stl(wind.translate((cx, cy, FC.ZP)).intersect(keep), f"wind_s{i}"), color="#b87333", metal=0.4))
        sec.append(dict(stl=stl(rod.translate((cx, 0, FC.ZA)).intersect(keep), f"rod_s{i}"), color=BR, metal=0.5))
    states.update({(0, 1): 0, (1, 1): 0, (2, 1): 180})
    sec += [it for it in flaps(keep) if it["stl"][1:3] in ("01", "11", "21")]
    _render(tmp, "flap_section", sec, dict(pos=[22.5, -160, 2], target=[22.5, cy, -2.5], fov=13, up=[0, 0, 1]))


def _render(tmp, name, items, cam):
    scene = dict(width=1400, height=1000, camera=cam, items=items, light=[-200, -400, 600], shadowSize=80)
    f = os.path.join(tmp, name + ".json")
    json.dump(scene, open(f, "w"))
    subprocess.run(["node", RENDER_JS, f, os.path.join(RENDERS, name + ".png")], check=True)


def main():
    info, blk, inlay, cb = check()
    print("flap checks passed:", json.dumps(info))
    export(blk, inlay, cb)
    print("written: flap_plate_3x1/2x1, flap_block_3x3, flap_coil_base_3x3, flap_shims (.3mf) in", os.path.abspath(B.OUT))
    if RENDER_TOO:
        render(blk, inlay, cb)


if __name__ == "__main__":
    main()
