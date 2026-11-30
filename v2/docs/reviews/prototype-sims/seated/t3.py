import numpy as np
from seat import *
from multiprocessing import Pool
# real size first cut: R 7, F 6, E 1.5, skin 0.45; 3x1 discs; CD54 under the disc
F_, E, SK = 6.0, 1.5, 0.45
zc = F_ - SK - 0.5
spec=[("disc",(3.0,1.0), E,-zc),("disc",(3.0,1.0),-E,zc)]
def job(a):
    p, name, I = a          # p = solid between the flat and the drum top
    si, coil = cd54(-p, name); shift(si, coil, E); built(si)
    r=[]
    for i in (0.0, -I, I):
        T,Fv = state(si, coil, spec, 0.0, F_, i)
        r.append((T*1e6, Fv[1]*1e3, Fv[2]*1e3))
    return p, name, I, si.n, r
jobs=[(p,"CD54_1mH",I) for p in (0.0,0.4,0.8,1.5) for I in (0.8,1.7)]
with Pool(4) as pool:
    for p,name,I,n,r in pool.imap(job, jobs):
        (t0,y0,z0),(t1,y1,z1),(t2,y2,z2)=r
        print(f"plate {p} (gap disc-drum {p+SK:.2f}) I {I}: latch Fz {z0:.1f} mN T {t0:.1f} uNm | push(-I) Fz {z1:.1f} T {t1:.1f} | (+I) Fz {z2:.1f} T {t2:.1f}", flush=True)
