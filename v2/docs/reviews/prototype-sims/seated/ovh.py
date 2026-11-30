import sys, numpy as np
sys.argv=[sys.argv[0]]
import bp, build as B
rot = bp.rotor()
v, t = B.tess(rot)
v=np.asarray(v); t=np.asarray(t)
a,b,c = v[t[:,0]],v[t[:,1]],v[t[:,2]]
n = np.cross(b-a,c-a); area=np.linalg.norm(n,axis=1)/2; n/= (2*area[:,None]+1e-12)
zc=(a[:,2]+b[:,2]+c[:,2])/3
down = n[:,2] < -1e-6
ang = np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))   # 0 = facing straight down
ovh = 90-ang                                         # overhang from vertical
bed = down & (zc < -bp.F+0.01)
for lo,hi in ((89.5,91),(60,89.5),(50,60),(45,50),(0,45)):
    k = down & ~bed & (ovh>=lo) & (ovh<hi)
    print(f"overhang {lo}-{hi} deg from vertical: {area[k].sum():7.1f} mm2  z range {zc[k].min() if k.any() else 0:.2f}..{zc[k].max() if k.any() else 0:.2f} (bed at {-bp.F})")
