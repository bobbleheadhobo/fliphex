import numpy as np
from seat import *
from multiprocessing import Pool
F_, E, SK, C = 6.0, 1.5, 0.45, np.sqrt(49-36)
zc = F_ - SK - 0.5
spec=[("disc",(3.0,1.0), E,-zc),("disc",(3.0,1.0),-E,zc)]
def job(a):
    p, yc = a
    si, coil = cd54(-p); shift(si, coil, yc); built(si)
    out=[]
    for i in (0.0, -0.8, 0.8, -1.7, 1.7):
        T,Fv = state(si, coil, spec, 0.0, F_, i)
        T*=1e6; Fz=Fv[2]*1e3
        out.append((i, T + C*Fz, -T + C*Fz, Fz))   # Q_fwd, Q_back (uN m), Fz (mN)
    return p, yc, out
jobs=[(p,yc) for p in (0.0,0.4) for yc in (-3.0,-1.5,0.0,1.5,3.0,4.5)]
with Pool(4) as pool:
    for p,yc,out in pool.imap(job, jobs):
        s=" | ".join(f"I{i:+.1f}: Qf {qf:.0f} Qb {qb:.0f} Fz {fz:.0f}" for i,qf,qb,fz in out)
        print(f"gap {p+SK:.2f} coil y {yc:+.1f}: {s}", flush=True)
