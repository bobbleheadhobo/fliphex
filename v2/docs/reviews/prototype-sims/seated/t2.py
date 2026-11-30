import time, numpy as np, json, sys
from seat import *
from multiprocessing import Pool
E=2.0
spec=[("cube",5.0, E,-5.15),("cube",5.0,-E,5.15)]
def job(a):
    g, turns, yoke = a
    si, coil = relay(-1.0-g, turns=turns, yoke=yoke); shift(si, coil, E); built(si)
    r=[]
    for I in (0.0, -0.0714):
        T,F = state(si, coil, spec, 0.0, 8.5, I)
        r.append(F[2]*1e3)
    return g, turns, yoke, si.n, r
jobs=[(g,t,y) for (t,y) in ((1700,False),(2500,False),(1700,True),(2500,True)) for g in (0,2,4,6,8)]
with Pool(4) as p:
    for g,t,y,n,r in p.imap(job, jobs):
        print(f"turns {t} yoke {y} gap {g}: latch Fz {r[0]:.0f} mN, with push {r[1]:.0f} mN, coil effect {r[1]-r[0]:.0f}", flush=True)
