"""Export the printable parts as Bambu-ready 3MF plates (plus the rotor-half
STLs and an assembled rotor STEP).

  python3 build.py            what a build needs (Stages 0-3)
  python3 build.py --extras   also the variants a test result may call for:
                              one-piece rotors at every size, 2x1 mm plates for
                              the 4x4, 4x4 frames at other gaps, 0.6/1.4 mm shims,
                              STL and STEP copies of the single parts
  python3 build.py --quick    skip the slow 16x16 frame and 128-rotor plates"""
import json
import math
import os
import re
import sys
from contextlib import contextmanager

import cadquery as cq
import numpy as np

import flipflaps_cad as F
from mf3 import write_3mf

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export")
os.makedirs(OUT, exist_ok=True)
P, D, PX, MOD, COIL = F.P, F.D, F.PX, F.MOD, F.COIL
TOL, ATOL = 0.02, 0.1
EXTRAS = "--extras" in sys.argv


def tess(shape):
    """CadQuery Workplane -> (vertices, triangles) numpy arrays."""
    vs, ts = shape.val().tessellate(TOL, ATOL)
    return np.array([(v.x, v.y, v.z) for v in vs]), np.array(ts)


def stl(shape, name):
    cq.exporters.export(shape, os.path.join(OUT, name + ".stl"), tolerance=TOL, angularTolerance=ATOL)


def step(shape, name):
    p = os.path.join(OUT, name + ".step")
    cq.exporters.export(shape, p)
    # a fixed header time, so an unchanged part rebuilds to an identical file (as the 3MFs)
    txt = re.sub(r"(FILE_NAME\('[^']*',)'[^']*'", r"\1'2026-01-01T00:00:00'", open(p).read(), count=1)
    open(p, "w").write(txt)


def to_bed(v):
    """Shift vertices so the part sits on z=0 centred on the origin (xy)."""
    lo, hi = v.min(0), v.max(0)
    return v - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])


@contextmanager
def magnet_d(d):
    """Build with another disc diameter (the 2x1 mm test plates)."""
    d0, PX["magnet_d"] = PX["magnet_d"], d
    try:
        yield
    finally:
        PX["magnet_d"] = d0


def plate(name, nx, ny, label, parts, gap=1.2):
    """An nx x ny grid of one object made of parts [(part name, shape,
    extruder)], centred on the 256 mm bed. Returns (footprint, height)."""
    meshes = [(pname, *tess(shape), ex) for pname, shape, ex in parts]
    allv = np.vstack([v for _, v, _, _ in meshes])
    lo, hi = allv.min(0), allv.max(0)
    shift = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    mesh_parts = [dict(name=pname, vertices=v - shift, triangles=t, extruder=ex) for pname, v, t, ex in meshes]
    sx, sy = hi[0] - lo[0] + gap, hi[1] - lo[1] + gap
    objs = [dict(name=f"{label}_{i:02d}_{j:02d}", offset=(128 + (i - (nx - 1) / 2) * sx, 128 + (j - (ny - 1) / 2) * sy, 0),
                 parts=mesh_parts)
            for i in range(nx) for j in range(ny)]
    write_3mf(os.path.join(OUT, name + ".3mf"), objs, title=name)
    return (nx * sx, ny * sy), hi[2] - lo[2]


def plate_of_rotors(nx, ny, name):
    """One-piece rotors (fallback), white face down: two parts per rotor for the AMS."""
    # white (local +z) face down on the plate: rotate 180 deg about x
    w, b = (s.rotate((0, 0, 0), (1, 0, 0), 180) for s in F.rotor())
    return plate(name, nx, ny, "rotor", [("white (ON face)", w, 1), ("black (OFF face)", b, 2)])


def half_print_orientation(on_half, off_half, which):
    """Each half prints face-down on the plate: the ON half turned over (its
    face is local +z), the OFF half as it is (its face is local -z)."""
    return on_half.rotate((0, 0, 0), (1, 0, 0), 180) if which == "on" else off_half


def plate_of_halves(nx, ny, name, which, join=None):
    """A plate of one kind of rotor half (single colour: pick any filament)."""
    on, off = F.rotor_halves(join)
    return plate(name, nx, ny, f"{which}_half", [(f"{which.upper()} face half", half_print_orientation(on, off, which), 1)])


def halves_plates(info, quick):
    """Two-piece rotor plates (decision 30): ON halves and OFF halves on
    separate plates, any colour each, no pauses."""
    info["rotor_halves"] = dict(
        plates={}, join=PX.get("rotor_join", "pins"),
        magnets=("Slide each disc along its half's tunnel to the closed end: ON halves MARKED FACE DOWN, "
                 "OFF halves MARKED FACE UP (glue optional). Check: a loose disc held marked face down over "
                 "the split face is pulled by every ON half and pushed by every OFF half."),
        axlelock=("The _axlelock plates (decision 34, on trial): the axle holds the halves together, so they "
                  "need no glue. Close the halves straight together; they come apart once the axle is out."))
    sets = [(3, 3, "3x3_test"), (4, 4, "4x4_block")] + ([] if quick else [(16, 8, "16x8_half_module")])
    for nx, ny, tag in sets:
        for which in ("on", "off"):
            fp, h = plate_of_halves(nx, ny, f"plate_halves_{which}_{tag}", which)
            info["rotor_halves"]["plates"][f"{which}_{tag}"] = dict(footprint_mm=fp, height_mm=round(h, 2))
    other = "axle" if PX.get("rotor_join", "pins") == "pins" else "pins"
    for nx, ny, tag in sets[:2 if EXTRAS else 1]:  # the other join, for test 0.4 (decision 34)
        for which in ("on", "off"):
            plate_of_halves(nx, ny, f"plate_halves_{which}_{tag}_{'axlelock' if other == 'axle' else 'pins'}", which, other)
    if PX["magnet_d"] != 2.0:                     # test R10 (and 1.10 on the board: --extras)
        with magnet_d(2.0):
            for nx, ny, tag in sets[:2 if EXTRAS else 1]:
                for which in ("on", "off"):
                    plate_of_halves(nx, ny, f"plate_halves_{which}_{tag}_2x1mm", which)
    on, off = F.rotor_halves()
    stl(half_print_orientation(on, off, "on"), "rotor_half_on")
    stl(half_print_orientation(on, off, "off"), "rotor_half_off")
    step(on.union(off), "rotor_halves_assembled")


def single(shape, name, extruder=1, rotate=None):
    if rotate:
        shape = shape.rotate((0, 0, 0), rotate[0], rotate[1])
    v, t = tess(shape)
    v = to_bed(v) + np.array([128, 128, 0])
    write_3mf(os.path.join(OUT, name + ".3mf"),
              [dict(name=name, offset=(0, 0, 0), parts=[dict(name=name, vertices=v, triangles=t, extruder=extruder)])],
              title=name)
    if EXTRAS:
        stl(shape, name)


def frame_gap_variants(info, gaps=(0.4, 0.8)):
    """4x4 frames for other rotor-to-coil gaps (on the 4x4 board, if
    Stage 0 left the gap open). On a
    board the coils stand at a fixed height, so the frame's height sets the gap."""
    g0, z0, p0 = COIL["gap"], D["coil_top_z"], D["pcb_front_z"]
    info["frame_gap_variants"] = []
    try:
        for g in gaps:
            COIL["gap"] = g
            D["coil_top_z"] = -(PX["rotor_circumradius"] + g)
            D["pcb_front_z"] = D["coil_top_z"] - COIL["body_h"]
            name = f"frame_density_block_4x4_gap{g:.1f}"
            single(F.frame(4, 4), name)
            info["frame_gap_variants"].append(name)
    finally:
        COIL["gap"], D["coil_top_z"], D["pcb_front_z"] = g0, z0, p0


def main(quick=False):
    info = {}
    # rotor: two halves (decisions 30-31) ---------------------------------
    halves_plates(info, quick)
    # one-piece rotor (fallback, magnets at two print pauses): the 3x3 plate;
    # every other size with --extras
    plate_of_rotors(3, 3, "plate_rotors_3x3_test")
    if EXTRAS:
        w, b = F.rotor()
        stl(w, "rotor_white_half")
        stl(b, "rotor_black_half")
        step(w.union(b), "rotor")
        plate_of_rotors(4, 4, "plate_rotors_4x4_block")
        if PX["magnet_d"] != 2.0:
            with magnet_d(2.0):
                plate_of_rotors(3, 3, "plate_rotors_3x3_test_2x1mm")
                plate_of_rotors(4, 4, "plate_rotors_4x4_block_2x1mm")
        if not quick:
            plate_of_rotors(16, 8, "plate_rotors_16x8_half_module")
    ff = D["rotor_flat_to_flat"]
    pocket_h = PX["magnet_l"] + 0.1
    info["one_piece_magnet_pause_z_mm"] = [round(PX["shell_t"] + pocket_h, 2), round(ff - PX["shell_t"], 2)]
    # Bambu Studio pauses BEFORE printing the layer you select, so select the
    # first layer that covers the pockets (0.15 mm layers, 0.20 mm first layer)
    first, lh = 0.20, 0.15
    info["one_piece_pause_layer_z_mm"] = [round(first + (math.floor((z - first) / lh + 1e-6) + 1) * lh, 2)
                                          for z in info["one_piece_magnet_pause_z_mm"]]
    # frames --------------------------------------------------------------
    frames = [(3, 3, "frame_test_block_3x3"), (4, 4, "frame_density_block_4x4")] + ([] if quick else [(16, 16, "frame_module_16x16")])
    for r, c, name in frames:
        f = F.frame(r, c)
        single(f, name)
        if EXTRAS:
            step(f, name)
    if EXTRAS:
        frame_gap_variants(info)
    # fixtures & hardware ---------------------------------------------------
    single(F.coil_base(3, 3), "coil_base_test_block_3x3")
    for t in ((0.6, 0.8, 1.0, 1.2, 1.4) if EXTRAS else (0.8, 1.0, 1.2)):
        stl(F.shim(t), f"shim_{t:.1f}mm")
    single(F.fit_coupon(), "fit_coupon")
    single(F.joiner(), "joiner")
    # both are 2.5D profiles along x: print them standing on the profile (x up)
    single(F.hanger(), "hanger", rotate=((0, 1, 0), 90))
    single(F.standoff(), "standoff", rotate=((0, 1, 0), 90))
    single(F.cleat(), "cleat_240mm_printable", rotate=((1, 0, 0), 180))
    json.dump(info, open(os.path.join(OUT, "build_info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
