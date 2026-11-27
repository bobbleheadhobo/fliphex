"""Rotor size / coil / magnet study at the candidate pitches."""
import numpy as np, json
from tables import table
from dynamics import TorqueModel, simulate, rotor_inertia
from rotor import BASE

thetas = list(range(0, 181, 10))
currents = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
V = 5.0
variants = {
  # name: (params, coil DCR ohm)
  "p13_D12_CD54_m2x10": (dict(BASE), 5.5),
  "p15_D14.5_CD54_m2x12": (dict(BASE, rotor_d=14.5, mag_l=12.0, pitch_x=15.0, pitch_y=15.0), 5.5),
  "p15_D14.5_CD75_m2x12": (dict(BASE, rotor_d=14.5, mag_l=12.0, pitch_x=15.0, pitch_y=15.0, drum="CD75_1mH"), 3.5),
  "p15_D14.5_CD75_m3x12": (dict(BASE, rotor_d=14.5, mag_d=3.0, mag_l=12.0, pitch_x=15.0, pitch_y=15.0, drum="CD75_1mH"), 3.5),
}
out = {}
for name, (P, dcr) in variants.items():
    T = table("rotor", P, thetas, currents)
    tm = TorqueModel(thetas, currents, T)
    L = P["pitch_x"] - 1.4
    J, m = rotor_inertia(P["rotor_d"], L, 0.42, P["mag_d"], P["mag_l"])
    res = dict(J=J, mass_g=m * 1e3, detent_max_uNm=float(-T[0][:10].min() * 1e6), dcr=dcr,
               tau=T.tolist())
    i5 = (V - 0.5 - 0.15) / dcr   # 5 V supply, Schottky + 2 FETs
    print(f"\n{name}: J={J:.2e} m={m*1e3:.2f} g detent={res['detent_max_uNm']:.0f} uNm, I@5V={i5:.2f} A")
    for d_deg in (8, 12, 16):
        d = np.radians(d_deg)
        row = []
        for I in (0.5, 0.75, 1.0, round(i5, 2)):
            best = None
            for tp in (4e-3, 6e-3, 8e-3, 10e-3, 12e-3, 14e-3, 16e-3, 20e-3, 24e-3, 32e-3, 48e-3):
                ts, ths, ok, tt = simulate(tm, J, I, tp, d, d, np.pi - d)
                if ok:
                    best = (tp, tt); break
            if best:
                E = V * I * best[0]
                row.append(f"I={I}: {best[0]*1e3:.0f}ms/{E*1e3:.0f}mJ")
                res[f"d{d_deg}_I{I}"] = dict(pulse_ms=best[0]*1e3, settle_ms=best[1]*1e3, E_supply_mJ=E*1e3)
            else:
                row.append(f"I={I}: none")
        print(f"  stop {d_deg} deg:", " | ".join(row))
    out[name] = res
json.dump(out, open("results_pitch.json", "w"), indent=1)
