import numpy as np, json, sys
from seat import *
from prof import profile_pts, support
from multiprocessing import Pool
E=2.0
spec=[("cube",5.0, E,-5.15,"y"),("cube",5.0,-E,5.15,"y")]
P=profile_pts()
def hd(th):
    d=np.radians(0.25)
    return support(th,P)[0], (support(th+d,P)[0]-support(th-d,P)[0])/(2*d)
g = float(sys.argv[1]); yc = float(sys.argv[2])
ths = [0,-3,-6,-10,-15,-20,-25,-30,-35,-40,-45,-50,-60,-70,-80,-90,-100,-110,-120,-130,-135,-140,-145,-150,-155,-160,-165,-170,-175,-178]
def job(chunk):
    si, coil = relay(-1.0-g, turns=1700); shift(si, coil, yc); built(si)
    out=[]
    for a in chunk:
        h,dh = hd(np.radians(a))
        r=[a,h,dh]
        for I in (-0.0714, 0.0):
            T,Fv = state(si, coil, spec, np.radians(a), h, I); r += [T*1e6, Fv[2]*1e3]
        out.append(r)
    return out
chunks=[ths[i::4] for i in range(4)]
res=[]
with Pool(4) as pool:
    for o in pool.imap(job, chunks): res+=o
res.sort(key=lambda r:-r[0])
json.dump(res, open(f"t10_g{g}_y{yc}.json","w"))
