"""Magnet choice under neighbour interaction (chosen 15 mm pitch octagon
rotor, CD54 coil). For each magnet option compute:
  detent alone, detent with all 8 neighbours parallel / antiparallel,
  and the coil torque at 0.79 A while flipping INTO the state that is
  magnetically unfavourable (all neighbours already parallel to the target).
"""
import numpy as np, json
from multiprocessing import Pool
import rotor2

N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
N8 = N4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
Rin_flat = 6.25          # inner flat of the octagon shell (params: 7.25 corner, 0.45 shell)
BASE = dict(rotor_r=7.25, gap=0.6, pitch=15.0, mag_x=3.0, drum="CD54_1mH", J=1.2, h=0.45, h_nbr=0.75,
            drum_cells=[(0, 0)] + N4)

def disc_pair(d, t):
    zc = Rin_flat - t / 2
    return [(d, t, zc), (d, t, -zc)]

VARIANTS = {
    "bar_2x12": [(2.0, 12.0, 0.0)],
    "pair_2x1": disc_pair(2.0, 1.0),
    "pair_3x1": disc_pair(3.0, 1.0),
    "pair_4x1": disc_pair(4.0, 1.0),
    "pair_3x2": disc_pair(3.0, 2.0),
    "pair_4x2": disc_pair(4.0, 2.0),
}
TH_D = [0, 10, 20, 30, 45, 60, 90]
TH_F = [10, 30, 50, 70, 90, 110, 130, 150, 170]
I_FLIP = 0.79

def job(args):
    name, case = args
    P = dict(BASE, mags=VARIANTS[name])
    si, coils = rotor2.make_scene(P)
    if case == "detent":
        r = [rotor2.torque(P, si, coils, np.radians(a), 0.0) for a in TH_D]
    elif case == "same":
        r = [rotor2.torque(P, si, coils, np.radians(a), 0.0, {c: 0.0 for c in N8}) for a in TH_D]
    elif case == "opp":
        r = [rotor2.torque(P, si, coils, np.radians(a), 0.0, {c: np.pi for c in N8}) for a in TH_D]
    elif case == "flip_free":      # coil on, no neighbour magnets
        r = [rotor2.torque(P, si, coils, np.radians(a), I_FLIP) for a in TH_F]
    elif case == "flip_hard":      # coil drives 0 -> 180 while all neighbours sit at 180 (parallel to target)
        r = [rotor2.torque(P, si, coils, np.radians(a), I_FLIP, {c: np.pi for c in N8}) for a in TH_F]
    elif case == "flip_easy":
        r = [rotor2.torque(P, si, coils, np.radians(a), I_FLIP, {c: 0.0 for c in N8}) for a in TH_F]
    return name, case, [x * 1e6 for x in r]

if __name__ == "__main__":
    import sys
    names = sys.argv[1:] or list(VARIANTS)
    cases = ["detent", "same", "opp", "flip_free", "flip_hard", "flip_easy"]
    jobs = [(n, c) for n in names for c in cases]
    out = {}
    try:
        out = json.load(open("results_magnets.json"))
    except Exception:
        pass
    with Pool(4) as p:
        for name, case, r in p.imap_unordered(job, jobs):
            out.setdefault(name, {})[case] = r
            print(name, case, [round(x, 1) for x in r], flush=True)
            json.dump(out, open("results_magnets.json", "w"), indent=1)
