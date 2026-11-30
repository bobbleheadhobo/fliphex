import numpy as np
from seat import *
from multiprocessing import Pool
E=2.0; C=np.sqrt(100-72.25)
specs = {"axial": [("cube",5.0, E,-5.15),("cube",5.0,-E,5.15)],
         "on_edge": [("cube",5.0, E,-5.15,"y"),("cube",5.0,-E,5.15,"y")]}
def job(a):
    name, g, yc = a
    si, coil = relay(-1.0-g, turns=1700); shift(si, coil, yc); built(si)
    out=[]
    for I in (0.0, -0.0714, 0.0714):
        T,Fv = state(si, coil, specs[name], 0.0, 8.5, I)
        T*=1e6; Fz=Fv[2]*1e3
        out.append((I, T + C*Fz, -T + C*Fz, Fz))
    return name, g, yc, out
jobs=[("on_edge",g,yc) for g in (0,1,2,4) for yc in (E,0.0)]
with Pool(4) as pool:
    for name,g,yc,out in pool.imap(job, jobs):
        s=" | ".join(f"I{i*1000:+.0f}mA: Qf {qf:.0f} Qb {qb:.0f} Fz {fz:.0f}" for i,qf,qb,fz in out)
        print(f"{name} gap {g} coil y {yc}: {s}", flush=True)
