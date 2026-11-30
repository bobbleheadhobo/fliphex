import numpy as np
from seat import *
from multiprocessing import Pool
# horizontally magnetised variant: 3x1 disc standing on edge (moment along rotor +y)
F_, E, SK, C = 6.0, 1.5, 0.45, np.sqrt(49-36)
zc = F_ - SK - 1.5
spec=[("disc",(3.0,1.0), E,-zc,"y"),("disc",(3.0,1.0),-E,zc,"y")]
def job(a):
    p, yc = a
    si, coil = cd54(-p); shift(si, coil, yc); built(si)
    out=[]
    for i in (0.0, -0.8, 0.8, -1.7, 1.7):
        T,Fv = state(si, coil, spec, 0.0, F_, i)
        T*=1e6; Fz=Fv[2]*1e3
        out.append((i, T + C*Fz, -T + C*Fz, Fz, T))
    return p, yc, out
jobs=[(p,yc) for p in (0.0,0.4) for yc in (0.0,1.5,3.0)]
with Pool(4) as pool:
    for p,yc,out in pool.imap(job, jobs):
        s=" | ".join(f"I{i:+.1f}: Qf {qf:.0f} Qb {qb:.0f} Fz {fz:.0f} T {t:.0f}" for i,qf,qb,fz,t in out)
        print(f"[on edge] gap {p+SK:.2f} coil y {yc:+.1f}: {s}", flush=True)
