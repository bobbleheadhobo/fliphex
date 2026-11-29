"""Floating-region check for the print files: slice every object as it sits on
the plate (0.15 mm layers) and list islands that start in mid-air, i.e. don't
overlap anything in the layer below. Bambu Studio warns about these as
"floating regions". Needs: pip install trimesh shapely networkx rtree

    python3 cad/check_print.py                 # every file in export/
    python3 cad/check_print.py export/x.3mf    # just these
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import trimesh
from shapely.ops import unary_union

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def objects(path):
    """One mesh per printable object (a 3MF object = all its parts; an STL = one)."""
    if path.endswith(".stl"):
        return [trimesh.load(path)]
    root = ET.fromstring(zipfile.ZipFile(path).read("3D/3dmodel.model"))
    meshes, groups = {}, []
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is not None:
            v = np.array([[float(e.get(k)) for k in "xyz"] for e in mesh.iter(NS + "vertex")])
            t = np.array([[int(e.get(k)) for k in ("v1", "v2", "v3")] for e in mesh.iter(NS + "triangle")])
            meshes[o.get("id")] = trimesh.Trimesh(v, t, process=False)
        comps = o.find(NS + "components")
        if comps is not None:
            groups.append([c.get("objectid") for c in comps.iter(NS + "component")])
    return [trimesh.util.concatenate([meshes[i] for i in g]) for g in (groups or [[k] for k in meshes])]


def floating(mesh, lh=0.15):
    lo, hi = mesh.bounds
    found, prev = [], None
    for z in np.arange(lo[2] + 0.1, hi[2], lh):
        sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        polys = list(sec.to_2D(to_2D=np.eye(4))[0].polygons_full) if sec is not None else []
        if prev is not None:
            for p in polys:
                if p.area > 1e-3 and not p.buffer(0.01).intersects(prev):
                    found.append((round(z - lo[2], 2), round(p.area, 3), (round(p.centroid.x, 2), round(p.centroid.y, 2))))
        prev = unary_union(polys) if polys else None
    return found


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(here, "..", "export", "*.3mf"))
                                   + glob.glob(os.path.join(here, "..", "export", "*.stl")))
    bad = 0
    for f in files:
        hits = [h for m in objects(f) for h in floating(m)]
        bad += bool(hits)
        print(f"{os.path.basename(f)}: {'ok' if not hits else f'{len(hits)} floating region(s)'}")
        for z, a, c in hits[:6]:
            print(f"    starts at layer z {z} mm, {a} mm2, at {c}")
    sys.exit(1 if bad else 0)
