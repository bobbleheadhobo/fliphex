"""Export all printable parts: STL (per part / per colour), STEP, and
Bambu-ready 3MF plates. Usage: python3 build.py [--quick]"""
import json
import math
import os
import sys

import cadquery as cq
import numpy as np

import fliphex_cad as F
from mf3 import write_3mf

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export")
os.makedirs(OUT, exist_ok=True)
P, D, PX, MOD, COIL = F.P, F.D, F.PX, F.MOD, F.COIL
TOL, ATOL = 0.02, 0.1


def tess(shape):
    """CadQuery Workplane -> (vertices, triangles) numpy arrays."""
    vs, ts = shape.val().tessellate(TOL, ATOL)
    return np.array([(v.x, v.y, v.z) for v in vs]), np.array(ts)


def stl(shape, name):
    cq.exporters.export(shape, os.path.join(OUT, name + ".stl"), tolerance=TOL, angularTolerance=ATOL)


def step(shape, name):
    cq.exporters.export(shape, os.path.join(OUT, name + ".step"))


def to_bed(v):
    """Shift vertices so the part sits on z=0 centred on the origin (xy)."""
    lo, hi = v.min(0), v.max(0)
    return v - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])


def rotor_print_orientation(shape):
    # white (local +z) face down on the plate: rotate 180 deg about x
    return shape.rotate((0, 0, 0), (1, 0, 0), 180)


def plate_of_rotors(nx, ny, name, gap=1.2):
    w, b = F.rotor()
    w, b = rotor_print_orientation(w), rotor_print_orientation(b)
    vw, tw = tess(w)
    vb, tb = tess(b)
    allv = np.vstack([vw, vb])
    lo, hi = allv.min(0), allv.max(0)
    shift = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    vw, vb = vw - shift, vb - shift
    sx, sy = hi[0] - lo[0] + gap, hi[1] - lo[1] + gap
    objs = []
    for i in range(nx):
        for j in range(ny):
            ox = 128 + (i - (nx - 1) / 2) * sx
            oy = 128 + (j - (ny - 1) / 2) * sy
            objs.append(dict(name=f"rotor_{i:02d}_{j:02d}", offset=(ox, oy, 0),
                             parts=[dict(name="white (ON face)", vertices=vw, triangles=tw, extruder=1),
                                    dict(name="black (OFF face)", vertices=vb, triangles=tb, extruder=2)]))
    write_3mf(os.path.join(OUT, name + ".3mf"), objs, title=name)
    footprint = (nx * sx, ny * sy)
    return footprint, hi[2] - lo[2]


def half_print_orientation(on_half, off_half, which):
    """Each half prints face-down on the plate: the ON half turned over (its
    face is local +z), the OFF half as it is (its face is local -z)."""
    return on_half.rotate((0, 0, 0), (1, 0, 0), 180) if which == "on" else off_half


def plate_of_halves(nx, ny, name, which, gap=1.2):
    """A plate of one kind of rotor half (single colour: pick any filament)."""
    on, off = F.rotor_halves()
    v, t = tess(half_print_orientation(on, off, which))
    lo, hi = v.min(0), v.max(0)
    v = v - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    sx, sy = hi[0] - lo[0] + gap, hi[1] - lo[1] + gap
    objs = []
    for i in range(nx):
        for j in range(ny):
            objs.append(dict(name=f"{which}_half_{i:02d}_{j:02d}",
                             offset=(128 + (i - (nx - 1) / 2) * sx, 128 + (j - (ny - 1) / 2) * sy, 0),
                             parts=[dict(name=f"{which.upper()} face half", vertices=v, triangles=t, extruder=1)]))
    write_3mf(os.path.join(OUT, name + ".3mf"), objs, title=name)
    return (nx * sx, ny * sy), hi[2] - lo[2]


def halves_plates(info, quick):
    """Two-piece rotor plates (decision 30): ON halves and OFF halves on
    separate plates, any colour each, no pauses."""
    info["rotor_halves"] = dict(
        plates={}, magnets=("ON halves: a drop of CA glue in the pocket, then the disc MARKED FACE DOWN. "
                            "OFF halves: glue, then the disc MARKED FACE UP. Check: a loose disc held marked face "
                            "down over the split face is pulled by every ON half and pushed by every OFF half."))
    sets = [(3, 3, "3x3_test"), (4, 4, "4x4_block")] + ([] if quick else [(16, 8, "16x8_half_module")])
    for nx, ny, tag in sets:
        for which in ("on", "off"):
            fp, h = plate_of_halves(nx, ny, f"plate_halves_{which}_{tag}", which)
            info["rotor_halves"]["plates"][f"{which}_{tag}"] = dict(footprint_mm=fp, height_mm=round(h, 2))
    if PX.get("magnet_style") == "discs" and PX["magnet_d"] != 2.0:
        d0, PX["magnet_d"] = PX["magnet_d"], 2.0
        try:
            for nx, ny, tag in sets[:2]:
                for which in ("on", "off"):
                    plate_of_halves(nx, ny, f"plate_halves_{which}_{tag}_2x1mm", which)
        finally:
            PX["magnet_d"] = d0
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
    stl(shape, name)


def frame_gap_variants(info, gaps=(0.4, 0.8)):
    """4x4 frames for other rotor-to-coil gaps (test 1.8 on the 4x4 board, if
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
            single(F.frame(4, 4, "block"), name)
            info["frame_gap_variants"].append(name)
    finally:
        COIL["gap"], D["coil_top_z"], D["pcb_front_z"] = g0, z0, p0


def main(quick=False):
    info = {}
    # rotor ---------------------------------------------------------------
    w, b = F.rotor()
    stl(w, "rotor_white_half")
    stl(b, "rotor_black_half")
    step(w.union(b), "rotor")
    fp, h = plate_of_rotors(3, 3, "plate_rotors_3x3_test")
    info["rotor_plate_3x3"] = dict(footprint_mm=fp, height_mm=h)
    # 16 rotors for the 4x4 board (first dots and density block)
    fp, h = plate_of_rotors(4, 4, "plate_rotors_4x4_block")
    info["rotor_plate_4x4"] = dict(footprint_mm=fp, height_mm=h)
    # test R10 (rig) / 1.10 (board): the same rotor with pockets for 2 x 1 mm discs
    if PX.get("magnet_style") == "discs" and PX["magnet_d"] != 2.0:
        d0, PX["magnet_d"] = PX["magnet_d"], 2.0
        try:
            plate_of_rotors(3, 3, "plate_rotors_3x3_test_2x1mm")
            plate_of_rotors(4, 4, "plate_rotors_4x4_block_2x1mm")
        finally:
            PX["magnet_d"] = d0
    if not quick:
        fp, h = plate_of_rotors(16, 8, "plate_rotors_16x8_half_module")
        info["rotor_plate_16x8"] = dict(footprint_mm=fp, height_mm=h)
    halves_plates(info, quick)
    # one-piece rotor (fallback): pause heights for magnets (print orientation: white face down, z from the bed)
    ff = D["rotor_flat_to_flat"]
    if PX.get("magnet_style") == "discs":
        pocket_h = PX["magnet_l"] + 0.1
        info["magnet_pause_z_mm"] = [round(PX["shell_t"] + pocket_h, 2),            # bottom (white-side) disc
                                     round(ff - PX["shell_t"], 2)]                    # top (black-side) disc
        info["magnet_note"] = ("Pause 1: drop a disc into every lower pocket. Pause 2: drop a disc into "
                               "every upper pocket. Same marked face UP both times, a drop of CA glue first.")
        # Bambu Studio pauses BEFORE printing the layer you select, so select the
        # first layer that covers the pockets (0.15 mm layers, 0.20 mm first layer)
        first, lh = 0.20, 0.15
        info["magnet_pause_layer_z_mm"] = [round(first + (math.floor((z - first) / lh + 1e-6) + 1) * lh, 2)
                                           for z in info["magnet_pause_z_mm"]]
    else:
        info["magnet_pause_z_mm"] = [round(ff / 2 + PX["magnet_l"] / 2 + 0.25, 2)]
    # frames --------------------------------------------------------------
    f3 = F.frame(3, 3, "block")
    single(f3.rotate((0, 0, 0), (1, 0, 0), 0), "frame_test_block_3x3")
    step(f3, "frame_test_block_3x3")
    f4 = F.frame(4, 4, "block")
    single(f4, "frame_density_block_4x4")
    step(f4, "frame_density_block_4x4")
    frame_gap_variants(info)
    if not quick:
        fm = F.frame()
        single(fm, "frame_module_16x16")
        step(fm, "frame_module_16x16")
    # fixtures & hardware ---------------------------------------------------
    single(F.coil_base(3, 3), "coil_base_test_block_3x3")
    for t in (0.6, 0.8, 1.0, 1.2, 1.4):
        stl(F.shim(t), f"shim_{t:.1f}mm")
    single(F.fit_coupon(), "fit_coupon")
    single(F.joiner(), "joiner")
    # both are 2.5D profiles along x: print them standing on the profile (x up)
    single(F.hanger(), "hanger", rotate=((0, 1, 0), 90))
    single(F.cleat(), "cleat_240mm_printable", rotate=((1, 0, 0), 180))
    json.dump(info, open(os.path.join(OUT, "build_info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
