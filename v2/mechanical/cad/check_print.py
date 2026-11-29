"""Print-file check: every object must be a closed surface (no open edges: a
leaky mesh makes Bambu Studio report "floating regions" and "open edges"), and,
sliced as it sits on the plate (0.15 mm layers), no island may start in
mid-air, i.e. without overlapping anything in the layer below.
Needs: pip install trimesh shapely networkx rtree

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


def open_edges(mesh):
    """Edges used by one triangle only (holes) or by more than two (non-manifold)."""
    _, n = np.unique(np.sort(mesh.edges, axis=1), axis=0, return_counts=True)
    return int((n != 2).sum())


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
        obs = objects(f)
        if f.endswith(".stl"):          # STL is always a triangle soup; slicers weld it on load
            obs = [trimesh.Trimesh(m.vertices, m.faces, process=True) for m in obs]
        leaks = sum(open_edges(m) for m in obs)
        hits = [h for m in obs for h in floating(m)]
        bad += bool(hits or leaks)
        problems = ([f"{leaks} open edges"] if leaks else []) + ([f"{len(hits)} floating region(s)"] if hits else [])
        print(f"{os.path.basename(f)}: {'ok' if not problems else ', '.join(problems)}")
        for z, a, c in hits[:6]:
            print(f"    starts at layer z {z} mm, {a} mm2, at {c}")
    sys.exit(1 if bad else 0)
