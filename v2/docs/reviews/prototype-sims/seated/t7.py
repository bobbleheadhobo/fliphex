import numpy as np
from seat import *
from multiprocessing import Pool
F_, E, SK, C = 6.0, 1.5, 0.45, np.sqrt(49-36)
zc = F_ - SK - 0.5
spec=[("disc",(3.0,1.0), E,-zc),("disc",(3.0,1.0),-E,zc)]
def job(p):
    si, coil = cd54(-p); shift(si, coil, E); built(si)
    out=[]
    for i in (0.0, -0.8, -1.2, -1.7):
        T,Fv = state(si, coil, spec, 0.0, F_, i)
        out.append(Fv[2]*1e3)
    return p, out
with Pool(3) as pool:
    for p,out in pool.imap(job, (1.5, 2.05, 2.55)):
        print(f"gap {p+SK:.2f}: Fz at I=0, -0.8, -1.2, -1.7 A: {[round(x,1) for x in out]} mN", flush=True)
