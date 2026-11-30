"""Minimal 3MF writer that Bambu Studio / PrusaSlicer / OrcaSlicer can open.

Each object may hold several parts (e.g. white + black halves of a rotor);
Bambu Studio's Metadata/model_settings.config assigns each part a filament
slot so the two-colour print needs no clicks. Slicers that ignore that file
still load the parts and ask whether to keep them as one multi-part object.
"""
import zipfile
from xml.sax.saxutils import escape

import numpy as np


def weld(vertices, triangles, decimals=4):
    """Merge vertices that are the same point (to the precision written to the
    file) and drop triangles that collapse. CadQuery tessellates each face on
    its own, so its meshes repeat every vertex on a face boundary: without this
    the slicer sees thousands of open edges (Bambu Studio then reports
    "floating regions" on parts that are sound)."""
    v = np.round(np.asarray(vertices, dtype=float), decimals) + 0.0     # + 0.0: no -0.0
    u, inv = np.unique(v, axis=0, return_inverse=True)
    t = inv.reshape(-1)[np.asarray(triangles, dtype=int)]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return u, t[keep]


def _mesh_xml(vertices, triangles):
    vertices, triangles = weld(vertices, triangles)
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in triangles)
    return f"<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>"


def write_3mf(path, objects, plate_center=(128.0, 128.0), title="flipflaps"):
    """objects: list of dict(name, parts=[dict(name, vertices, triangles, extruder)],
    offset=(x,y,z)). Meshes are in mm; offset places the object on the bed
    (plate origin is the bed corner)."""
    res, build, cfg = [], [], []
    oid = 1
    for ob in objects:
        part_ids = []
        for part in ob["parts"]:
            res.append(f'<object id="{oid}" type="model">{_mesh_xml(part["vertices"], part["triangles"])}</object>')
            part_ids.append((oid, part))
            oid += 1
        comp = "".join(f'<component objectid="{pid}"/>' for pid, _ in part_ids)
        res.append(f'<object id="{oid}" type="model"><components>{comp}</components></object>')
        ox, oy, oz = ob.get("offset", (0, 0, 0))
        build.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {ox:.4f} {oy:.4f} {oz:.4f}" printable="1"/>')
        c = [f'<object id="{oid}">', f'<metadata key="name" value="{escape(ob["name"])}"/>',
             f'<metadata key="extruder" value="{ob["parts"][0].get("extruder", 1)}"/>']
        for pid, part in part_ids:
            c.append(f'<part id="{pid}" subtype="normal_part"><metadata key="name" value="{escape(part["name"])}"/>'
                     f'<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
                     f'<metadata key="extruder" value="{part.get("extruder", 1)}"/></part>')
        c.append("</object>")
        cfg.append("".join(c))
        oid += 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{escape(title)}</metadata>'
             '<metadata name="Designer">flipflaps v2 (generated)</metadata>'
             f'<resources>{"".join(res)}</resources><build>{"".join(build)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    settings = '<?xml version="1.0" encoding="UTF-8"?>\n<config>' + "".join(cfg) + "</config>"
    # a fixed timestamp inside the zip: an unchanged part writes an identical file
    def entry(name):
        return zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in (("[Content_Types].xml", ct), ("_rels/.rels", rels),
                           ("3D/3dmodel.model", model), ("Metadata/model_settings.config", settings)):
            z.writestr(entry(name), data, compress_type=zipfile.ZIP_DEFLATED)
