"""Fabrication outputs for a generated board (KiCad 7 CLI + pcbnew):
gerbers + drill (zipped for JLCPCB), JLC BOM and CPL, layer images.

  /usr/bin/python3.12 fab.py ../pcb/block_4x4/fliphex_block.kicad_pcb
"""
import csv, glob, os, subprocess, sys, zipfile
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import circuit  # noqa: E402

# KiCad -> JLC rotation corrections for the packages used here (JLC's CPL
# convention differs for some packages; check the 3D preview at order time).
ROT_FIX = {"SOT-23": 180, "SOT-23-5": 180, "TSSOP-16": 270, "TSSOP-14": 270}


def main(path):
    d = os.path.dirname(os.path.abspath(path))
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(d, "fab")
    os.makedirs(out, exist_ok=True)
    g = os.path.join(out, "gerbers")
    os.makedirs(g, exist_ok=True)
    inner = ",In1.Cu,In2.Cu" if pcbnew.LoadBoard(path).GetCopperLayerCount() >= 4 else ""
    layers = "F.Cu,B.Cu" + inner + ",F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
                    "--no-x2", "-o", g + "/", path], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
                    "--excellon-separate-th", "-o", g + "/", path], check=True)
    zf = os.path.join(out, f"{name}_gerbers.zip")
    with zipfile.ZipFile(zf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(g + "/*")):
            z.write(f, os.path.basename(f))
    # BOM + CPL from the board (factory parts only: top side SMD with an LCSC number)
    b = pcbnew.LoadBoard(path)
    kinds = {}
    parts, _, _ = circuit.build(*board_size(b))
    for p in parts:
        kinds[p.ref] = p.kind
    bom = defaultdict(list)
    cpl = []
    hand = defaultdict(list)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        k = kinds.get(ref)
        if not k or k == "hole":
            continue
        fpname, lcsc, desc = circuit.LCSC[k]
        if lcsc is None or lcsc == "hand" or fp.GetLayer() != pcbnew.F_Cu:
            hand[(desc, fpname)].append(ref)
            continue
        bom[(desc, fpname, lcsc)].append(ref)
        pos = fp.GetPosition()
        pkg = fpname.split(":")[1].split("_")[0]
        rot = (fp.GetOrientationDegrees() + ROT_FIX.get(pkg, 0)) % 360
        cpl.append([ref, f"{pcbnew.ToMM(pos.x):.3f}mm", f"{-pcbnew.ToMM(pos.y):.3f}mm", "Top", f"{rot:.0f}"])
    with open(os.path.join(out, f"{name}_bom_jlc.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (desc, fpn, lc), refs in sorted(bom.items()):
            w.writerow([desc, ",".join(sorted(refs)), fpn.split(":")[1], lc])
    with open(os.path.join(out, f"{name}_cpl_jlc.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(sorted(cpl))
    # the same order with the coil positions left empty, for when the coil value
    # is still being chosen: you solder the coils yourself (2 joints each)
    coil_refs = {r for r, k in kinds.items() if k == "coil"}
    with open(os.path.join(out, f"{name}_bom_jlc_no_coils.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (desc, fpn, lc), refs in sorted(bom.items()):
            keep = sorted(r for r in refs if r not in coil_refs)
            if keep:
                w.writerow([desc, ",".join(keep), fpn.split(":")[1], lc])
    with open(os.path.join(out, f"{name}_cpl_jlc_no_coils.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(sorted(r for r in cpl if r[0] not in coil_refs))
    with open(os.path.join(out, f"{name}_hand_solder.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Part", "Footprint", "Designators", "Qty"])
        for (desc, fpn), refs in sorted(hand.items()):
            w.writerow([desc, fpn.split(":")[1], ",".join(sorted(refs)), len(refs)])
    joints = sum(len(fp.Pads()) for fp in b.GetFootprints() if kinds.get(fp.GetReference()) and circuit.LCSC[kinds[fp.GetReference()]][1] not in (None, "hand") and fp.GetLayer() == pcbnew.F_Cu)
    print(f"{name}: {sum(len(v) for v in bom.values())} SMT parts, {len(bom)} line items, {joints} SMT joints; "
          f"hand: {sum(len(v) for v in hand.values())} parts")
    # images
    for lay, fn in (("F.Cu,F.Silkscreen,Edge.Cuts", "front"), ("B.Cu,B.Silkscreen,Edge.Cuts", "back")):
        svg = os.path.join(out, f"{name}_{fn}.svg")
        subprocess.run(["kicad-cli", "pcb", "export", "svg", "--layers", lay, "--page-size-mode", "2",
                        "--exclude-drawing-sheet", "-o", svg, path], check=True)
        subprocess.run(["node", os.path.join(HERE, "svg2png.mjs"), svg, svg.replace(".svg", ".png"), "1400"], check=True)
        os.remove(svg)   # PNG is enough for the repo; regenerate SVGs with kicad-cli if needed
    # DRC summary in a child process (KiCad's DRC disturbs later SWIG calls)
    rep = os.path.join(out, "drc_report.txt")
    subprocess.run([sys.executable, "-c", "import pcbnew,sys; b=pcbnew.LoadBoard(sys.argv[1]); "
                    "pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)", path, rep], check=True)
    counts = defaultdict(int)
    for line in open(rep):
        if line.startswith("["):
            counts[line.split("]")[0] + "]"] += 1
    summ = [l.strip() for l in open(rep) if l.startswith("** Found")]
    with open(os.path.join(out, "drc_summary.txt"), "w") as f:
        f.write("\n".join(summ) + "\n")
        for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
            f.write(f"{v:5d} {k}\n")
        # power track widths: the drivers' +5V carries the coil pulses
        widths = defaultdict(float)
        for t in b.GetTracks():
            if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "+5V":
                widths[round(pcbnew.ToMM(t.GetWidth()), 2)] += pcbnew.ToMM(t.GetLength())
        if widths:
            f.write("\n+5V track length by width: " +
                    ", ".join(f"{w} mm: {L:.0f} mm" for w, L in sorted(widths.items(), reverse=True)) + "\n")
        f.write("\nNotes: lib_footprint_issues = no fp-lib-table in this headless setup (harmless);\n"
                "silk_* = silkscreen clipped at the board edge or overlapping (cosmetic);\n"
                "starved_thermal = a GND pad with fewer pour spokes than asked (GND still connected);\n"
                "track_dangling / via_dangling = a stub ending in the GND pour or a leftover end.\n")
    print(open(os.path.join(out, "drc_summary.txt")).read())


def board_size(b):
    rows = cols = 0
    for fp in b.GetFootprints():
        r = fp.GetReference()
        if r.startswith("L") and len(r) == 5 and r[1:].isdigit():
            rows = max(rows, int(r[1:3]) + 1)
            cols = max(cols, int(r[3:5]) + 1)
    return rows, cols


if __name__ == "__main__":
    main(sys.argv[1])
