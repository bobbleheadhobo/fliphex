"""Build render scenes (JSON) + helper STLs, then call render.mjs.
Usage: python3 scenes.py [names...]"""
import json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad"))
import cadquery as cq
import flipflaps_cad as F

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "assets")
OUTDIR = os.path.join(HERE, "..", "renders")
EXPORT = os.path.join(HERE, "..", "export")
os.makedirs(ASSET, exist_ok=True); os.makedirs(OUTDIR, exist_ok=True)
P, D, PX, MOD, COIL = F.P, F.D, F.PX, F.MOD, F.COIL
WHITE, BLACK, FRAME, PCBC, COILC, BRASS = "#f1efe7", "#1d1d1f", "#2b2b2e", "#1f6b3a", "#5a4632", "#c9a24a"

def stl(shape, name):
    p = os.path.join(ASSET, name + ".stl")
    if not os.path.exists(p):
        cq.exporters.export(shape, p, tolerance=0.03, angularTolerance=0.15)
    return "assets/" + name + ".stl"

def assets():
    a = {}
    w, b = F.rotor()
    a["rw"], a["rb"] = stl(w, "rotor_white"), stl(b, "rotor_black")
    cx, cy, ch = COIL["body_x"], COIL["body_y"], COIL["body_h"]
    coil = (cq.Workplane("XY").rect(cx, cy).extrude(0.8)
            .union(cq.Workplane("XY").circle(1.1).extrude(ch))
            .union(cq.Workplane("XY").circle(2.6).extrude(0.7).translate((0, 0, ch - 0.7))))
    winding = cq.Workplane("XY").circle(2.4).circle(1.1).extrude(ch - 1.6).translate((0, 0, 0.85))
    a["coil"], a["wind"] = stl(coil, "coil_core"), stl(winding, "coil_winding")
    mag = cq.Workplane("XY").circle(PX["magnet_d"] / 2).extrude(PX["magnet_l"])
    a["mag"] = stl(mag, "magnet_disc")
    axle = cq.Workplane("YZ").circle(PX["axle_d"] / 2).extrude(PX["pitch_x"] * 1.2).translate((-PX["pitch_x"] * 0.1, 0, 0))
    a["axle"] = stl(axle, "axle_1cell")
    return a

def rotor_instances(rows, cols, states, x0=0.0, y0=0.0, explode=0.0):
    st = PX["stop_angle_deg"]
    inst = []
    for j in range(rows):
        for i in range(cols):
            on = states(i, j)
            th = st if on else 180 - st
            inst.append([x0 + (i + .5) * PX["pitch_x"], y0 + (j + .5) * PX["pitch_y"], explode, th, 0, 0])
    return inst

def pcb_slab(rows, cols, name):
    W, H = cols * PX["pitch_x"], rows * PX["pitch_y"]
    s = cq.Workplane("XY").box(W - 0.2, H - 0.2, MOD["pcb_t"], centered=False).translate((0.1, 0.1, D["pcb_front_z"] - MOD["pcb_t"]))
    return stl(s, name)

def coils(rows, cols, x0=0, y0=0, z=None):
    z = D["pcb_front_z"] if z is None else z
    return [[x0 + (i + .5) * PX["pitch_x"] + PX["magnet_x"], y0 + (j + .5) * PX["pitch_y"], z, 0, 0, 0]
            for j in range(rows) for i in range(cols)]

def render(name, scene):
    f = os.path.join(HERE, name + ".json")
    json.dump(scene, open(f, "w"))
    out = os.path.join(OUTDIR, name + ".png")
    subprocess.run(["node", os.path.join(HERE, "render.mjs"), f, out], check=True)
    os.remove(f)

GLYPH = {"F": ["11111", "10000", "11110", "10000", "10000"], "X": ["10001", "01010", "00100", "01010", "10001"]}

def main(which):
    a = assets()
    if "halves" in which:
        # the two-piece rotor on the bench, split faces up, each magnet lying at its tunnel entrance
        on, off = F.rotor_halves()
        on_up = on.rotate((0, 0, 0), (1, 0, 0), 180)
        h_on, h_off = stl(on_up, "half_on_up_v5"), stl(off, "half_off_up_v5")
        mx = PX["magnet_x"]
        it = [dict(stl=h_on, color=WHITE, pos=[-8.5, 0, 0]),
              dict(stl=h_off, color=BLACK, pos=[8.5, 0, 0]),
              dict(stl=a["mag"], color="#9aa0a6", metal=0.6, instances=[[-8.5 + mx - 4.2, 0, -6.25, 0, 0, 0], [8.5 + mx - 4.2, 0, -6.25, 0, 0, 0]])]
        render("rotor_halves", dict(width=1400, height=900, camera=dict(pos=[10, -48, 42], target=[0, 0, -2], fov=30),
                                    items=it, shadowSize=50))
    if "axlelock" in which:
        # the axle-lock halves (decision 34), split faces up: each owns the hub of one end cap and a ring
        # around the axle inside the other, so the axle holds them together
        on, off = F.rotor_halves("axle")
        on_up = on.rotate((0, 0, 0), (1, 0, 0), 180)
        h_on, h_off = stl(on_up, "half_on_up_axle3"), stl(off, "half_off_up_axle3")
        it = [dict(stl=h_on, color=WHITE, pos=[-8.5, 0, 0]), dict(stl=h_off, color=BLACK, pos=[8.5, 0, 0])]
        render("rotor_halves_axlelock", dict(width=1400, height=900, camera=dict(pos=[6, -30, 34], target=[0, 0, 1], fov=34),
                                             items=it, shadowSize=50))
    if "pixel" in which:
        # one pixel, exploded: rotor, magnet, axle, walls, coil, pcb
        f1 = stl(F.frame(1, 1), "frame_1x1")
        it = [dict(stl=f1, color=FRAME, opacity=0.35),
              dict(stl=a["rw"], color=WHITE, instances=rotor_instances(1, 1, lambda i, j: True, explode=14)),
              dict(stl=a["rb"], color=BLACK, instances=rotor_instances(1, 1, lambda i, j: True, explode=14)),
              dict(stl=a["coil"], color=COILC, instances=coils(1, 1, z=D["pcb_front_z"] - 6)),
              dict(stl=a["wind"], color="#b87333", metal=0.4, instances=coils(1, 1, z=D["pcb_front_z"] - 6)),
              dict(stl=pcb_slab(1, 1, "pcb_1x1"), color=PCBC, pos=[0, 0, -12])]
        render("pixel_exploded", dict(width=1400, height=1000, camera=dict(pos=[70, 45, 95], target=[7.5, 7.5, -4], fov=28), items=it, shadowSize=60))
    if "section" in which:
        # cut everything at the magnet plane x = cell centre + magnet_x
        mx = 7.5 + PX["magnet_x"]
        keep = cq.Workplane("XY").box(100, 100, 100).translate((mx - 50, 7.5, 0))
        w, b = F.rotor()
        rot = lambda s_: s_.rotate((0, 0, 0), (1, 0, 0), PX["stop_angle_deg"]).translate((7.5, 7.5, 0))
        rw = stl(rot(w).intersect(keep), "sec_rotor_w")
        rb = stl(rot(b).intersect(keep), "sec_rotor_b")
        fr = stl(F.frame(1, 1).intersect(keep), "sec_frame")
        zf = D["rotor_flat_to_flat"] / 2 - PX["shell_t"]
        th = math.radians(PX["stop_angle_deg"])
        discs = []
        for s_ in (1, -1):
            zc = s_ * (zf - PX["magnet_l"] / 2)
            # rotate (y=0, z=zc) by the rest angle about x
            discs.append([mx - 0.01, 7.5 - zc * math.sin(th), zc * math.cos(th) - PX["magnet_l"] / 2 * 0, PX["stop_angle_deg"], 0, 0])
        mag_cut = stl(cq.Workplane("XY").circle(PX["magnet_d"] / 2).extrude(PX["magnet_l"] / 2, both=True)
                      .intersect(cq.Workplane("XY").box(10, 10, 10).translate((-5, 0, 0))), "sec_disc")
        coil = (cq.Workplane("XY").rect(COIL["body_x"], COIL["body_y"]).extrude(0.8)
                .union(cq.Workplane("XY").circle(1.1).extrude(COIL["body_h"]))
                .union(cq.Workplane("XY").circle(2.6).extrude(0.7).translate((0, 0, COIL["body_h"] - 0.7))))
        coil = coil.translate((7.5 + PX["magnet_x"], 7.5, D["pcb_front_z"])).intersect(keep)
        cc = stl(coil, "sec_coil")
        wind = (cq.Workplane("XY").circle(2.4).circle(1.1).extrude(COIL["body_h"] - 1.6).translate((0, 0, 0.85))
                .translate((7.5 + PX["magnet_x"], 7.5, D["pcb_front_z"])).intersect(keep))
        wd = stl(wind, "sec_wind")
        pcb = stl(cq.Workplane("XY").box(15, 15, MOD["pcb_t"], centered=False).translate((0, 0, D["pcb_front_z"] - MOD["pcb_t"])).intersect(keep), "sec_pcb")
        it = [dict(stl=fr, color="#55555a"), dict(stl=rw, color=WHITE), dict(stl=rb, color="#3a3a3e"),
              dict(stl=cc, color=COILC), dict(stl=wd, color="#b87333", metal=0.4), dict(stl=pcb, color=PCBC),
              dict(stl=mag_cut, color="#9aa4ad", metal=0.6, rough=0.4, instances=discs)]
        render("pixel_section", dict(width=1400, height=1100, camera=dict(pos=[120, 7.5, -2], target=[mx, 7.5, -2.5], fov=13, up=[0, 1, 0]), items=it, light=[300, 300, 200], shadowSize=40))
    if "block" in which:
        fb = stl(F.frame(3, 3), "frame_3x3")
        base = stl(F.coil_base(3, 3), "coil_base_3x3")
        it = [dict(stl=fb, color=FRAME),
              dict(stl=base, color="#d8d4c8"),
              dict(stl=a["rw"], color=WHITE, instances=rotor_instances(3, 3, lambda i, j: (i + j) % 2 == 0)),
              dict(stl=a["rb"], color=BLACK, instances=rotor_instances(3, 3, lambda i, j: (i + j) % 2 == 0)),
              dict(stl=a["coil"], color=COILC, instances=coils(3, 3, z=D["pcb_front_z"] - 1.0)),
              dict(stl=a["wind"], color="#b87333", metal=0.4, instances=coils(3, 3, z=D["pcb_front_z"] - 1.0))]
        render("test_block_3x3", dict(width=1400, height=1000, camera=dict(pos=[70, 40, 120], target=[22.5, 22.5, -4], fov=28), items=it, shadowSize=80))
    if "module" in which or "wall" in which:
        fm_path = os.path.join(EXPORT, "frame_module_16x16.stl")
        if not os.path.exists(fm_path):
            cq.exporters.export(F.frame(), fm_path, tolerance=0.03, angularTolerance=0.15)
        os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
        import shutil
        shutil.copy(fm_path, os.path.join(ASSET, "frame_16x16.stl"))
        fm = "assets/frame_16x16.stl"
        pcb = pcb_slab(16, 16, "pcb_16x16")
    if "module" in which:
        pat = lambda i, j: (abs(i - 7.5) + abs(j - 7.5)) % 6 < 3
        it = [dict(stl=fm, color=FRAME), dict(stl=pcb, color=PCBC),
              dict(stl=a["rw"], color=WHITE, instances=rotor_instances(16, 16, pat)),
              dict(stl=a["rb"], color=BLACK, instances=rotor_instances(16, 16, pat))]
        render("module_front", dict(width=1400, height=1400, camera=dict(pos=[120, 120, 900], target=[120, 120, 0], fov=17), items=it, shadowSize=200))
        render("module_iso", dict(width=1600, height=1100, camera=dict(pos=[470, 330, 420], target=[120, 110, -6], fov=30),
                                  items=it + [dict(stl=a["coil"], color=COILC, instances=coils(16, 16))], shadowSize=220))
    if "wall" in which:
        rng = np.random.default_rng(3)
        life = rng.random((48, 80)) < 0.3
        for _ in range(9):
            n = sum(np.roll(np.roll(life, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - life
            life = (n == 3) | (life & (n == 2))
        items = []
        insts_w, insts_b, frames, pcbs = [], [], [], []
        for my in range(3):
            for mx in range(5):
                x0, y0 = mx * 240, my * 240
                insts = rotor_instances(16, 16, lambda i, j: bool(life[47 - (my * 16 + j), mx * 16 + i]), x0, y0)
                insts_w += insts
                frames.append([x0, y0, 0, 0, 0, 0])
        items = [dict(stl=fm, color=FRAME, instances=frames, shadow=False),
                 dict(stl=a["rw"], color=WHITE, instances=insts_w, shadow=False),
                 dict(stl=a["rb"], color=BLACK, instances=insts_w, shadow=False)]
        render("wall_5x3_life", dict(width=1800, height=1080, background="#d9d6cf", camera=dict(pos=[600, 360, 1900], target=[600, 360, 0], fov=24), items=items, shadowSize=800))

if __name__ == "__main__":
    main(sys.argv[1:] or ["pixel", "block", "module", "wall"])
