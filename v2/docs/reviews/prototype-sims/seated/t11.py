import numpy as np, json, sys
from seat import *
from prof import profile_pts, support
from multiprocessing import Pool
# real size, on-edge 3x1 discs; args: mode(edge|axial) plate yc I
mode=sys.argv[1]; p=float(sys.argv[2]); yc=float(sys.argv[3]); I=float(sys.argv[4])
R_,F_,E,SK=7.0,6.0,(float(sys.argv[5]) if len(sys.argv)>5 else 1.5),0.45
if mode=="edge":
    zc=F_-SK-1.5; spec=[("disc",(3.0,1.0),E,-zc,"y"),("disc",(3.0,1.0),-E,zc,"y")]
else:
    zc=F_-SK-0.5; spec=[("disc",(3.0,1.0),E,-zc),("disc",(3.0,1.0),-E,zc)]
P=profile_pts(R_,F_)
ths=[0,-3,-6,-10,-15,-20,-25,-30,-35,-40,-45,-50,-60,-70,-80,-90,-100,-110,-120,-130,-135,-140,-145,-150,-155,-160,-165,-170,-175,-178]
def job(chunk):
    si, coil = cd54(-p); shift(si, coil, yc); built(si)
    out=[]
    for a in chunk:
        h=support(np.radians(a),P)[0]
        r=[a,h,0.0]
        for i in (I, 0.0):
            T,Fv = state(si, coil, spec, np.radians(a), h, i); r += [T*1e6, Fv[2]*1e3]
        out.append(r)
    return out
chunks=[ths[i::4] for i in range(4)]
res=[]
with Pool(4) as pool:
    for o in pool.imap(job, chunks): res+=o
res.sort(key=lambda r:-r[0])
fn=f"t11_{mode}_p{p}_y{yc}_I{I}_E{E}.json"; json.dump(res, open(fn,"w")); print(fn)
