import json, sys, numpy as np
res=json.load(open(sys.argv[1]))
mg = float(sys.argv[2]) if len(sys.argv)>2 else 0.0   # mN, 0 = wall orientation
for kind, d in res.items():
    print("==", kind, "mg", mg)
    if "lift" in d:
        L=sorted(d["lift"]); print(" lift at theta 0 (z, T uNm, Fz mN):", [(z, round(t), round(f,1)) for z,t,f in L])
        Fr=sorted(d["free"]); print(" free at slot top (theta, T, Fz):", [(a, round(t), round(f,1)) for a,t,f in Fr])
        W_lift = np.trapezoid([f-mg for z,t,f in L],[z for z,t,f in L])  # mN*mm = uJ
        W_free = np.trapezoid([t for a,t,f in Fr],[np.radians(a) for a,t,f in Fr])  # uNm*rad = uJ
        print(f" work: lift {W_lift:.1f} uJ, free 0-90 {W_free:.1f} uJ")
    C=sorted(d["contact"])
    print(" theta   h     h'    T     Fz   Q=T+Fz h'-mg h'  N   mu_needed=Q/(N h)")
    th=[];Q=[];NH=[]
    for a,t,f,h,dh in C:
        q = t + f*dh - mg*dh
        N = -f + mg
        th.append(np.radians(a)); Q.append(q); NH.append(max(N,0)*h)
        print(f" {a:5.0f} {h:6.3f} {dh:6.2f} {t:7.0f} {f:7.1f} {q:8.0f} {N:7.1f} {q/(N*h) if N>0 else float('nan'):6.2f}")
    th=np.array(th);Q=np.array(Q);NH=np.array(NH)
    for mu in (0.2,0.3,0.4):
        net = Q - mu*NH
        W = np.concatenate([[0],np.cumsum(0.5*(net[1:]+net[:-1])*np.diff(th))])
        print(f" mu {mu}: work 90->180 {W[-1]:.0f} uJ; min cumulative {W.min():.0f} uJ at {np.degrees(th[W.argmin()]):.0f} deg")
