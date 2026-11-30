"""Interference check: rotor vs frame across the rotor's travel.
Expect 0 between the stops (+stop .. 180-stop) and >0 beyond them (the stop
boss hitting the groove end). Then the same with the rotor shifted toward the
coil by its bore play plus the rod's play in the wall (the coil-side magnet
pulls it there). Run after changing params.yaml."""
import flipflaps_cad as F

fr = F.frame(2, 1)          # two cells: the rotor in cell 0 meets an interior wall and its boss
w, b = F.rotor_halves() if F.PX.get("rotor_style") == "halves" else F.rotor()
rot = w.union(b)
print("rotor:", F.PX.get("rotor_style", "one_piece"))
px = F.PX["pitch_x"]
st = F.PX["stop_angle_deg"]
ok = True
shift = (F.PX.get("axle_clear_split", F.PX["axle_clear_rotor"]) + F.PX["axle_clear_wall"]) / 2
cases = [(th, 0.0) for th in (st, 30, 60, 90, 120, 150, 180 - st, 0, 180)]
# shifted: through the swing, 5 deg short of each stop (at the stop, the boss
# rests on the groove's end; shifted, the rotor just meets it ~0.2 deg sooner)
cases += [(th, shift) for th in (st + 5, 30, 60, 90, 120, 150, 175 - st)]
for th, dz in cases:
    r = rot.rotate((0, 0, 0), (1, 0, 0), th).translate((px / 2, px / 2, -dz))
    try:
        v = fr.intersect(r).val().Volume()
    except Exception:
        v = 0.0
    inside = st <= th <= 180 - st
    good = (v < 1e-3) if inside else (v > 1e-3)
    ok &= good
    tag = f"  (shifted {dz:.3f} mm toward the coil)" if dz else ""
    print(f"theta {th:5.1f}: interference {v:7.3f} mm3  {'ok' if good else 'PROBLEM'}{tag}")
print("fit check passed" if ok else "fit check FAILED")
