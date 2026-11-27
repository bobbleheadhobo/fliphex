"""Drum-core inductor models (geometry ASSUMED from typical package drawings;
measure a real part with calipers and update)."""
import numpy as np
from magsim import SoftIron, voxel_cylinder, Coil, MU0

# name: flange_d, flange_t_top, flange_t_bot, post_d, winding_h, turns, dcr
# turns estimated from DCR + window fill (see README); ferrite mu/Bsat assumed.
DRUMS = {
    # CD54-102 (1 mH): LCSC C2826674 lists DCR 5.5 ohm, 150 mA rated.
    "CD54_1mH": dict(fd=5.2, ft_top=0.8, ft_bot=0.8, pd=2.2, wh=2.9, turns=268, dcr=5.5, Lnom=1.0e-3),
    # CD75 (1 mH class): bigger drum, assumed
    "CD75_1mH": dict(fd=7.0, ft_top=0.9, ft_bot=0.9, pd=3.0, wh=3.2, turns=230, dcr=2.6, Lnom=1.0e-3),
    # radial TH drum 8x10 mm 10 mH (concept B), assumed
    "R0810_10mH": dict(fd=8.0, ft_top=1.0, ft_bot=1.0, pd=3.5, wh=7.6, turns=900, dcr=24.0, Lnom=10e-3),
}
FERRITE = dict(chi0=500.0, Ms=0.32 / MU0)   # NiZn-ish drum ferrite, ASSUMED


def add_drum(si, name, top_center_mm, axis="z", sign=+1, h=0.45, tag="drum"):
    """Add drum ferrite cells. top_center = centre of the top (dot-facing)
    flange's outer face. axis = coil axis; sign=+1 means the drum extends
    toward -axis from the top face."""
    p = DRUMS[name]
    ax = {"x": 0, "y": 1, "z": 2}[axis]
    e = np.zeros(3); e[ax] = 1.0
    tc = np.asarray(top_center_mm, float)
    cells = []
    # top flange
    c, d = voxel_cylinder(tc - sign * e * p["ft_top"] / 2, p["fd"] / 2, p["ft_top"], axis, h)
    si.add_cells(c, d, FERRITE["chi0"], FERRITE["Ms"], tag + ":top")
    # post
    zc = p["ft_top"] + p["wh"] / 2
    c, d = voxel_cylinder(tc - sign * e * zc, p["pd"] / 2, p["wh"], axis, h)
    si.add_cells(c, d, FERRITE["chi0"], FERRITE["Ms"], tag + ":post")
    # bottom flange
    zb = p["ft_top"] + p["wh"] + p["ft_bot"] / 2
    c, d = voxel_cylinder(tc - sign * e * zb, p["fd"] / 2, p["ft_bot"], axis, h)
    si.add_cells(c, d, FERRITE["chi0"], FERRITE["Ms"], tag + ":bot")
    # winding (as loops), centred on the post
    from scipy.spatial.transform import Rotation as R
    rot = {"z": R.identity(), "x": R.from_euler("y", 90, degrees=True),
           "y": R.from_euler("x", -90, degrees=True)}[axis]
    coil = Coil(p["pd"] / 2 + 0.05, p["fd"] / 2 - 0.1, p["wh"], p["turns"],
                tc - sign * e * zc, rot)
    coil.sign = sign
    return coil
