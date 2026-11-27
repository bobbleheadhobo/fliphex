import numpy as np, json, sys
from tables import table
from dynamics import TorqueModel, simulate, rotor_inertia
from rotor import BASE

thetas = list(range(0, 181, 10))
currents = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
variants = {
  "D12_m2x10": dict(BASE),
  "D10_m2x8": dict(BASE, rotor_d=10.0, mag_l=8.0, pitch_x=11.0, pitch_y=10.6),
  "D12_m1.5x10": dict(BASE, mag_d=1.5),
  "D12_m2x10_gap1.0": dict(BASE, gap=1.0),
}
out = {}
for name, P in variants.items():
    T = table("rotor", P, thetas, currents)
    tm = TorqueModel(thetas, currents, T)
    J, m = rotor_inertia(P["rotor_d"], P["rotor_d"], 0.45, P["mag_d"], P["mag_l"])
    det = T[0]
    res = {"J": J, "mass_g": m * 1e3, "detent_max_uNm": float(-det[:10].min() * 1e6)}
    print(f"\n{name}: J={J:.2e} kg m2 mass={m*1e3:.2f} g detent max={res['detent_max_uNm']:.1f} uNm")
    print("  tau(theta) uNm:", {I: [round(x*1e6) for x in T[k][::3]] for k, I in enumerate(currents)})
    d = np.radians(12)
    for I in (0.5, 0.75, 1.0, 1.5):
        best = None
        for tp in (2e-3, 4e-3, 6e-3, 8e-3, 12e-3, 16e-3, 24e-3, 32e-3, 48e-3, 64e-3):
            ts, ths, ok, tt = simulate(tm, J, I, tp, d, d, np.pi - d)
            if ok:
                best = (tp, tt); break
        if best:
            E = I * I * 5.5 * best[0]
            print(f"  I={I} A: min pulse {best[0]*1e3:.0f} ms, settles at {best[1]*1e3:.0f} ms, coil energy {E*1e3:.1f} mJ")
            res[f"I{I}"] = dict(pulse_ms=best[0]*1e3, settle_ms=best[1]*1e3, E_mJ=E*1e3)
        else:
            print(f"  I={I} A: no flip with pulses <= 64 ms")
    out[name] = res
json.dump(out, open("results_rotor.json", "w"), indent=1)
