import numpy as np, json
from tables import table
from dynamics import TorqueModel, simulate
from flatdot import BASE_F

def plate_inertia(s, w, t, mag_d, mag_l, rho=1240.0, rho_mag=7500.0):
    m = rho * (s * w * t) * 1e-9
    J = m * ((s * 1e-3) ** 2 + (t * 1e-3) ** 2) / 12
    mm = rho_mag * np.pi * (mag_d / 2e3) ** 2 * mag_l * 1e-3
    Jm = mm * (mag_l * 1e-3) ** 2 / 12
    return J + Jm, m + mm

thetas = list(range(0, 181, 10))
currents = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
variants = {
  "F_s12_m1.5x10": dict(BASE_F),
  "F_s12_m1.5x10_tipz-0.8": dict(BASE_F, tip_z=-0.8),
  "F_s12_m2x10": dict(BASE_F, mag_d=2.0),
}
out = {}
for name, P in variants.items():
    T = table("flatdot", P, thetas, currents)
    tm = TorqueModel(thetas, currents, T)
    J, m = plate_inertia(P["dot_s"], P["pitch_x"] - 1.0, 1.0, P["mag_d"], P["mag_l"])
    res = {"J": J, "mass_g": m * 1e3, "preload_at_0_uNm": float(-T[0][0] * 1e6), "detent_max_uNm": float(-T[0][:9].min() * 1e6)}
    print(f"\n{name}: J={J:.2e} mass={m*1e3:.2f} g preload@0={res['preload_at_0_uNm']:.1f} uNm")
    print("  tau(theta) uNm:", {I: [round(x*1e6) for x in T[k][::3]] for k, I in enumerate(currents)})
    for I in (0.5, 0.75, 1.0, 1.5):
        best = None
        for tp in (1e-3, 2e-3, 3e-3, 4e-3, 6e-3, 8e-3, 12e-3, 16e-3, 24e-3, 32e-3):
            ts, ths, ok, tt = simulate(tm, J, I, tp, 0.0, 0.0, np.pi)
            if ok:
                best = (tp, tt); break
        if best:
            E = I * I * 5.5 * best[0]
            print(f"  I={I} A: min pulse {best[0]*1e3:.0f} ms, settles {best[1]*1e3:.0f} ms, coil energy {E*1e3:.1f} mJ")
            res[f"I{I}"] = dict(pulse_ms=best[0]*1e3, settle_ms=best[1]*1e3, E_mJ=E*1e3)
        else:
            print(f"  I={I} A: no flip <= 32 ms")
    out[name] = res
json.dump(out, open("results_flat.json", "w"), indent=1)
