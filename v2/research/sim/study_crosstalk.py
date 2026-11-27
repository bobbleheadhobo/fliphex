"""Crosstalk: (a) neighbour magnets in worst-case states, (b) a neighbour's
coil firing, (c) radial (bearing) load. Prints torques on the CENTRE pixel."""
import numpy as np, json, sys
from multiprocessing import Pool
import rotor, flatdot

N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
N8 = N4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]

def run(args):
    model, P, case = args
    mod = rotor if model == "rotor" else flatdot
    P = dict(P, **({"drum_cells": [(0, 0)] + N4} if model == "rotor" else {"cells": [(0, 0)] + N4}))
    si, coils = mod.make_scene(P)
    out = {}
    ths = [0, 5, 10, 15, 20, 30, 45, 60, 90]
    if case == "detent_alone":
        out = [mod.torque(P, si, coils, np.radians(a), 0.0) for a in ths]
    elif case == "nbr_same":    # all 8 neighbours in state 0 (same as centre)
        ns = {c: 0.0 for c in N8}
        out = [mod.torque(P, si, coils, np.radians(a), 0.0, neighbour_states=ns) for a in ths]
    elif case == "nbr_opp":     # all neighbours in the other state
        ns = {c: np.pi for c in N8}
        out = [mod.torque(P, si, coils, np.radians(a), 0.0, neighbour_states=ns) for a in ths]
    elif case == "nbr_half":    # neighbours above in state 0, below in pi: asymmetric
        ns = {c: (0.0 if c[1] >= 0 else np.pi) for c in N8}
        out = [mod.torque(P, si, coils, np.radians(a), 0.0, neighbour_states=ns) for a in ths]
    elif case.startswith("fire"):  # neighbour coil fires at 1.0 A (both polarities)
        cell = {"fire_x": (1, 0), "fire_y": (0, 1)}[case]
        ns = {cell: 0.0}
        res = []
        for I in (1.0, -1.0):
            res.append([mod.torque(P, si, coils, np.radians(a), I, neighbour_states=ns, energize=cell) for a in ths])
        out = res
    elif case == "force":
        out = []
        for a, I in ((0, 0.0), (10, 0.0), (90, 0.0), (10, 1.0)):
            T, F = mod.torque(P, si, coils, np.radians(a), I, want_force=True)
            out.append([a, I, T, list(F)])
    return model, case, out

CHOSEN = dict(rotor.BASE, rotor_d=14.5, mag_l=12.0, pitch_x=15.0, pitch_y=15.0)

if __name__ == "__main__":
    cases = ["detent_alone", "nbr_same", "nbr_opp", "nbr_half", "fire_x", "fire_y", "force"]
    jobs = [("rotor", CHOSEN, c) for c in cases]
    out = {}
    with Pool(4) as p:
        res = list(p.imap_unordered(run, jobs))
    for model, case, r in res:
        out.setdefault(model, {})[case] = r
        print(model, case, np.round(np.array(r if case != "force" else [x[2] for x in r]) * 1e6, 1).tolist())
        if case == "force":
            for a, I, T, F in r:
                print(f"   theta={a} I={I}: F = {np.round(np.array(F)*1e3,1)} mN")
    json.dump(out, open("results_crosstalk.json", "w"), indent=1, default=float)
