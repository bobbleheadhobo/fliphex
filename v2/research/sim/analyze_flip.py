"""Turn results_flip.json into flip-time / energy tables and a torque plot.
Friction: tau_f = mu * |F_radial| * r_axle (Coulomb), F from the field model."""
import json, sys
import numpy as np
from dynamics import TorqueModel, simulate

MU, R_AXLE = 0.3, 0.5e-3          # PLA on brass, 1.0 mm axle   [assumed - measure]
J_PLASTIC = 2.31e-8               # two-piece rotor, from the CAD (decisions 35, 37)  [calc]
VSUP = 5.0
STOP = np.radians(10)

def j_total(mags):
    # discs at the rotor faces: m r^2 (+ small own term)
    return J_PLASTIC + sum(7.5e3 * np.pi * (d / 2e3) ** 2 * (l / 1e3) * (zc / 1e3) ** 2 for d, l, zc in mags)

def run(name, case, dcr, mags, out):
    d = json.load(open("results_flip.json"))[name][case]
    cur = sorted(float(k) for k in d)
    th = list(range(0, 181, 10))
    T = np.array([d[str(c) if str(c) in d else repr(c)]["T"] for c in cur])
    Fr = np.array([d[str(c) if str(c) in d else repr(c)]["F"] for c in cur])
    J = j_total(mags)
    rows = []
    for k, I in enumerate(cur):
        if I == 0:
            continue
        for mu in (0.0, MU):
            # friction as an angle-dependent loss: fold into a reduced table
            fr = mu * Fr[k] * R_AXLE
            Tm = TorqueModel(th, cur, T)
            def tau(theta, i, _k=k):
                base = Tm(theta, i)
                f = np.interp(np.degrees(theta) % 180, th, fr) if i > 0.05 else np.interp(np.degrees(theta) % 180, th, mu * Fr[0] * R_AXLE)
                return base, f
            best = None
            for tp in (2e-3, 3e-3, 4e-3, 6e-3, 8e-3, 10e-3, 12e-3, 16e-3, 20e-3, 25e-3, 30e-3, 40e-3):
                ok, tt = sim_fric(Tm, J, I, tp, fr, Fr[0] * mu * R_AXLE, th)
                if ok:
                    best = (tp, tt); break
            rows.append(dict(variant=name, case=case, I=I, mu=mu,
                             pulse_ms=None if not best else best[0] * 1e3,
                             settle_ms=None if not best else round(best[1] * 1e3),
                             E_mJ=None if not best else round(VSUP * I * best[0] * 1e3, 1),
                             V_needed=round(I * (dcr + 0.25) + 0.45, 2)))
    out += rows
    return rows

def sim_fric(Tm, J, I, tp, fr_on, fr_off, th, dt=2e-5, t_end=0.25, tL=0.2e-3):
    x, w, t = STOP, 0.0, 0.0
    while t < t_end:
        i = I * (1 - np.exp(-t / tL)) if t < tp else I * (1 - np.exp(-tp / tL)) * np.exp(-(t - tp) / tL)
        tau = Tm(x, i)
        frs = np.interp(np.degrees(x), th, fr_on if i > 0.05 * I else fr_off)
        tau -= 2e-8 * w
        if abs(w) > 1e-3:
            tau -= np.sign(w) * frs
        elif abs(tau) <= frs:
            tau, w = 0.0, 0.0
        else:
            tau -= np.sign(tau) * frs
        w += tau / J * dt
        x += w * dt
        if x < STOP: x, w = STOP, -0.3 * w
        if x > np.pi - STOP: x, w = np.pi - STOP, -0.3 * w
        t += dt
    ok = x > np.pi / 2
    return ok, t_end if ok else None

if __name__ == "__main__":
    from study_magnets import disc_pair
    V = {"pair_3x1_CD54": (5.5, disc_pair(3.0, 1.0)), "pair_3x1_CD75": (3.5, disc_pair(3.0, 1.0)),
         "pair_3x2_CD75": (3.5, disc_pair(3.0, 2.0)), "pair_2x1_CD54": (5.5, disc_pair(2.0, 1.0))}
    data = json.load(open("results_flip.json"))
    out = []
    for name, (dcr, mags) in V.items():
        for case in ("free", "hard", "easy"):
            if name in data and case in data[name] and len(data[name][case]) >= 5:
                run(name, case, dcr, mags, out)
    json.dump(out, open("results_flip_dynamics.json", "w"), indent=1)
    print(f"{'variant':16} {'case':5} {'I A':>5} {'mu':>4} {'pulse ms':>9} {'E mJ':>6} {'V needed':>8}")
    for r in out:
        print(f"{r['variant']:16} {r['case']:5} {r['I']:5.2f} {r['mu']:4.1f} {str(r['pulse_ms']):>9} {str(r['E_mJ']):>6} {r['V_needed']:8.2f}")
