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
    """One list of meshes per printable object: a 3MF object's parts (e.g. its white and
    black parts), or an STL's one mesh."""
    if path.endswith(".stl"):
        return [[trimesh.load(path)]]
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
    return [[meshes[i] for i in g] for g in (groups or [[k] for k in meshes])]


def open_edges(mesh):
    """Edges used by one triangle only (holes) or by more than two (non-manifold)."""
    _, n = np.unique(np.sort(mesh.edges, axis=1), axis=0, return_counts=True)
    return int((n != 2).sum())


def _layer(meshes, z):
    """The union of every part's section at height z (parts that touch, such as a white
    and a black part, are sliced one by one and merged, as a slicer does)."""
    polys = []
    for m in meshes:
        sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is not None:
            polys += list(sec.to_2D(to_2D=np.eye(4))[0].polygons_full)
    u = unary_union(polys) if polys else None
    return [] if u is None or u.is_empty else list(getattr(u, "geoms", [u]))


def floating(meshes, lh=0.15, first=0.2):
    """Slices where a slicer would: the middle of a 0.2 mm first layer, then the middle
    of each lh layer (a plane exactly at a feature's edge, e.g. the bottom of a round
    hole, gives a degenerate section and false islands)."""
    lo = np.min([m.bounds[0] for m in meshes], axis=0)
    hi = np.max([m.bounds[1] for m in meshes], axis=0)
    found, prev = [], None
    for z in np.concatenate([[lo[2] + first / 2], np.arange(lo[2] + first + lh / 2, hi[2], lh)]):
        polys = _layer(meshes, z)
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
            obs = [[trimesh.Trimesh(m.vertices, m.faces, process=True) for m in g] for g in obs]
        leaks = sum(open_edges(m) for g in obs for m in g)
        hits = [h for m in obs for h in floating(m)]
        bad += bool(hits or leaks)
        problems = ([f"{leaks} open edges"] if leaks else []) + ([f"{len(hits)} floating region(s)"] if hits else [])
        print(f"{os.path.basename(f)}: {'ok' if not problems else ', '.join(problems)}")
        for z, a, c in hits[:6]:
            print(f"    starts at layer z {z} mm, {a} mm2, at {c}")
    sys.exit(1 if bad else 0)
