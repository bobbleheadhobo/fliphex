"""Interference check: rotor vs frame across the rotor's travel.
Expect 0 between the stops (+stop .. 180-stop) and >0 beyond them (the stop
boss hitting the groove end). Run after changing params.yaml."""
import fliphex_cad as F

fr = F.frame(1, 1, "block")
w, b = F.rotor_halves() if F.PX.get("rotor_style") == "halves" else F.rotor()
rot = w.union(b)
print("rotor:", F.PX.get("rotor_style", "one_piece"))
px = F.PX["pitch_x"]
st = F.PX["stop_angle_deg"]
ok = True
for th in (st, 30, 60, 90, 120, 150, 180 - st, 0, 180):
    r = rot.rotate((0, 0, 0), (1, 0, 0), th).translate((px / 2, px / 2, 0))
    try:
        v = fr.intersect(r).val().Volume()
    except Exception:
        v = 0.0
    inside = st <= th <= 180 - st
    good = (v < 1e-3) if inside else (v > 1e-3)
    ok &= good
    print(f"theta {th:5.1f}: interference {v:7.3f} mm3  {'ok' if good else 'PROBLEM'}")
print("fit check passed" if ok else "fit check FAILED")
