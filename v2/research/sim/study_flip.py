"""Flip feasibility with neighbour magnets, friction and coil choice.
Torque tables tau(theta, I) for the centre rotor with all 8 neighbours either
parallel to the TARGET state (hard) or to the START state (easy), then the
rotor ODE with axle friction finds the shortest pulse that flips."""
import json, sys
import numpy as np
from multiprocessing import Pool
import rotor2
from study_magnets import BASE, VARIANTS, N8, disc_pair
from dynamics import simulate, TorqueModel

THETAS = list(range(0, 181, 10))
OPTS = {
    "pair_3x1_CD54": dict(mags=disc_pair(3.0, 1.0), drum="CD54_1mH", dcr=5.5),
    "pair_3x1_CD75": dict(mags=disc_pair(3.0, 1.0), drum="CD75_1mH", dcr=3.5),
    "pair_3x2_CD75": dict(mags=disc_pair(3.0, 2.0), drum="CD75_1mH", dcr=3.5),
    "pair_2x1_CD54": dict(mags=disc_pair(2.0, 1.0), drum="CD54_1mH", dcr=5.5),
}
CURRENTS = [0.0, 0.5, 0.8, 1.25, 1.8]

def job(args):
    name, case, I = args
    o = OPTS[name]
    P = dict(BASE, mags=o["mags"], drum=o["drum"])
    si, coils = rotor2.make_scene(P)
    ns = None
    if case == "hard":
        ns = {c: np.pi for c in N8}
    elif case == "easy":
        ns = {c: 0.0 for c in N8}
    T, Fz = [], []
    for a in THETAS:
        t, f = rotor2.torque(P, si, coils, np.radians(a), I, ns, want_force=True)
        T.append(t); Fz.append(float(np.hypot(f[1], f[2])))
    return name, case, I, T, Fz

if __name__ == "__main__":
    names = sys.argv[1:] or list(OPTS)
    out = {}
    try:
        out = json.load(open("results_flip.json"))
    except Exception:
        pass
    jobs = [(n, c, I) for n in names for c in ("free", "hard", "easy") for I in CURRENTS
            if str(I) not in out.get(n, {}).get(c, {})]
    with Pool(3) as p:
        for name, case, I, T, Fz in p.imap_unordered(job, jobs):
            out.setdefault(name, {}).setdefault(case, {})[str(I)] = dict(T=T, F=Fz)
            json.dump(out, open("results_flip.json", "w"))
            print(name, case, I, [round(x * 1e6) for x in T[::3]], "max |F| mN", round(max(Fz) * 1e3, 1), flush=True)
