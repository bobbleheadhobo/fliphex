import json, sys, numpy as np
from prof import profile_pts, support
f=sys.argv[1]; mg=float(sys.argv[2]); R_,F_ = (7.0,6.0) if "t11_" in f else (10.0,8.5)
P=profile_pts(R_,F_); res=json.load(open(f)); d=np.radians(0.5)
th=np.radians([r[0] for r in res]); dth=-np.diff(th)
rb=np.array([(support(np.radians(r[0])-d,P)[0]-support(np.radians(r[0]),P)[0])/d for r in res])
h=np.array([r[1] for r in res])
Ton=np.array([r[3] for r in res]); Fon=np.array([r[4] for r in res]); Toff=np.array([r[5] for r in res]); Foff=np.array([r[6] for r in res])
for off in (30,40,45,60,90,180):
    k=np.abs(np.degrees(th))<=off
    T=np.where(k,Ton,Toff); Fz=np.where(k,Fon,Foff)
    Q=-T+Fz*rb-mg*rb; N=np.maximum(-Fz+mg,0)
    out=[]
    for mu in (0.0,0.2,0.3,0.4):
        net=Q-mu*N*h; W=np.concatenate([[0],np.cumsum(0.5*(net[1:]+net[:-1])*dth)])
        # if W goes negative the rotor stops there
        stop = np.where(W<0)[0]
        out.append(f"mu {mu}: {'completes, KE at 178 %.0f uJ'%W[-1] if len(stop)==0 or stop[0]==0 and W[1:].min()>=0 else 'stops near %.0f deg'%np.degrees(th[stop[0] if stop[0]>0 else stop[1]])}")
    print(f"coil off after {off:3d} deg: " + "; ".join(out))
