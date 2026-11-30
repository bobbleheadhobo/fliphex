import json, sys, numpy as np
from prof import profile_pts, support
import os
P=profile_pts(*( (7.0,6.0) if "t11_" in sys.argv[1] else (10.0,8.5) ))
res=json.load(open(sys.argv[1])); mg=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
d=np.radians(0.5)
def rise_b(a):   # dh per radian of BACKWARD rotation (theta decreasing), one-sided
    t=np.radians(a); return (support(t-d,P)[0]-support(t,P)[0])/d
th=np.radians([r[0] for r in res])
def series(k):
    Q=[];NH=[]
    for r in res:
        a,h,_,Ton,Fon,Toff,Foff = r
        T,Fz = (Ton,Fon) if k=="on" else (Toff,Foff)
        rb = rise_b(a)
        Q.append(-T + Fz*rb - mg*rb)
        NH.append(max(-Fz+mg,0)*h)
    return np.array(Q), np.array(NH)
Qon,NHon=series("on"); Qoff,NHoff=series("off")
print(" theta   h   Qb_on  N_on  Qb_off N_off   (uNm, mN)")
for r,q1,n1,q2,n2 in zip(res,Qon,NHon,Qoff,NHoff):
    print(f" {r[0]:5.0f} {r[1]:6.3f} {q1:7.0f} {n1/r[1]:6.1f} {q2:7.0f} {n2/r[1]:6.1f}")
dth=-np.diff(th)
k = np.abs(np.degrees(th))<=90
for mu in (0.2,0.3,0.4):
    for label,Q,NH in (("coil on",Qon,NHon),("coil off after 90",np.where(k,Qon,Qoff),np.where(k,NHon,NHoff))):
        net = Q - mu*NH
        W = np.concatenate([[0],np.cumsum(0.5*(net[1:]+net[:-1])*dth)])
        print(f" mu {mu} {label}: start net {net[0]:.0f} uNm; work to 178 {W[-1]:.0f} uJ; min cum {W.min():.0f} at {np.degrees(th[W.argmin()]):.0f}")
