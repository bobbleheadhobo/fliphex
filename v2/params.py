"""Load v2/params.yaml and add derived dimensions (one place for the maths)."""
import math, os, yaml

_HERE = os.path.dirname(os.path.abspath(__file__))

def load(path=None):
    with open(path or os.path.join(_HERE, "params.yaml")) as f:
        P = yaml.safe_load(f)
    px, m, c = P["pixel"], P["module"], P["coil"]
    d = {}
    n = px["rotor_sides"]
    d["rotor_len"] = px["pitch_x"] - m["wall_t"] - 2 * px["axial_clear"]
    d["rotor_flat_to_flat"] = 2 * px["rotor_circumradius"] * math.cos(math.pi / n)
    d["rotor_facet"] = 2 * px["rotor_circumradius"] * math.sin(math.pi / n)
    d["row_gap_visible"] = px["pitch_y"] - d["rotor_flat_to_flat"]
    d["col_gap_visible"] = px["pitch_x"] - d["rotor_len"]
    d["fill_factor"] = d["rotor_len"] * d["rotor_flat_to_flat"] / (px["pitch_x"] * px["pitch_y"])
    d["coil_top_z"] = -(px["rotor_circumradius"] + c["gap"])
    d["pcb_front_z"] = d["coil_top_z"] - c["body_h"]
    d["module_w"] = m["cols"] * px["pitch_x"]
    d["module_h"] = m["rows"] * px["pitch_y"]
    # magnet end to coil top (axial gap seen by the flux)
    inner_flat = d["rotor_flat_to_flat"] / 2 - px["shell_t"]
    if px.get("magnet_style", "rod") == "discs":
        d["magnet_face_z"] = inner_flat                       # outer face of each disc
        d["magnet_to_coil"] = -d["coil_top_z"] - inner_flat
    else:
        d["magnet_to_coil"] = -d["coil_top_z"] - px["magnet_l"] / 2
    P["derived"] = d
    return P

if __name__ == "__main__":
    import json
    print(json.dumps(load()["derived"], indent=1))


# ---------------------------------------------------------------- shared geometry rules
# Cell-local PCB layout (mm, relative to the cell centre, PCB y axis points DOWN,
# i.e. toward the bottom of the display). Used by the PCB generator and the
# frame CAD so the screw bosses land on the holes.
CELL = dict(
    left_zone=(-7.0, -1.1, -5.7, 5.7),   # x0, x1, y0, y1 free for driver parts
    hole=(-4.0, 0.0),                    # mounting/joiner hole in a cell's left zone
)


def hole_cells(rows, cols):
    """Cells whose left zone carries a 3.2 mm hole (frame boss + joiners).
    Avoids column 0 (row drivers) and the bottom row (column drivers)."""
    if rows >= 8 and cols >= 8:
        r_lo, r_hi = 2, rows - 3
        c_lo, c_hi = 4, cols - 5
        cells = {(1, r_lo), (1, r_hi), (cols - 1, r_lo), (cols - 1, r_hi),   # side joiners
                 (c_lo, 0), (c_hi, 0), (c_lo, rows - 2), (c_hi, rows - 2),     # top/bottom joiners
                 (cols // 2, rows // 2 - 1)}                                   # centre
    else:
        cells = {(1, 0), (cols - 1, 0), (cols - 1, rows - 2)}
    return sorted((c, r) for (c, r) in cells if 0 <= c < cols and 0 <= r < rows)
