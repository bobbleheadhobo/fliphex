import numpy as np, sys, json
from seat import *
from prof import profile_pts, support
from multiprocessing import Pool
E=2.0; F_=8.5; LIFT=10.3
spec=[("cube",5.0, E,-5.15),("cube",5.0,-E,5.15)]
P = profile_pts()
def hd(th):
    d=np.radians(0.25)
    return support(th,P)[0], (support(th+d,P)[0]-support(th-d,P)[0])/(2*d)
def scene(kind):
    if kind=="relay6":
        si, coil = relay(-1.0-6.0, turns=1700); shift(si, coil, E); I=-0.0714
    elif kind=="relay6_2500":
        si, coil = relay(-1.0-6.0, turns=2500, yoke=True); shift(si, coil, E); I=-0.0714
    elif kind=="washer":
        si, coil = washer(-1.0); shift(si, coil, E); I=0.0
    built(si); return si, coil, I
def job(a):
    kind, part, pts = a
    si, coil, I = scene(kind)
    out=[]
    for x in pts:
        if part=="lift":
            T,Fv = state(si, coil, spec, 0.0, x, I); out.append((x, T*1e6, Fv[2]*1e3))
        elif part=="free":
            T,Fv = state(si, coil, spec, np.radians(x), LIFT, I); out.append((x, T*1e6, Fv[2]*1e3))
        else:
            h,dh = hd(np.radians(x))
            T,Fv = state(si, coil, spec, np.radians(x), h, I); out.append((x, T*1e6, Fv[2]*1e3, h, dh))
    return kind, part, out
second = [90,100,110,115,120,125,130,132,135,138,140,145,148,150,155,160,165,170,175,178]
jobs=[]
for kind in sys.argv[1:]:
    if kind!="washer":
        jobs += [(kind,"lift",[8.5,9.0,9.5,10.0,10.3]), (kind,"free",[0,10,20,30,45,60,75,90])]
    jobs += [(kind,"contact",second[:10]), (kind,"contact",second[10:])]
res={}
with Pool(4) as pool:
    for kind, part, out in pool.imap(job, jobs):
        res.setdefault(kind,{}).setdefault(part,[]).extend(out)
        print(kind, part, "done", flush=True)
json.dump(res, open("t8_"+"_".join(sys.argv[1:])+".json","w"))
