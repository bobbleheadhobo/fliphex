import numpy as np
from seat import *
# octagon check: axle 7.85 above drum top, discs at +-5.75, coil under axle; magnetisation toward coil at theta 0
spec=[("disc",(3.0,1.0),0.0,-5.75),("disc",(3.0,1.0),0.0,5.75)]
si, coil = cd54(0.0); built(si)
for th in (0,10,20,30):
    T0,F0 = state(si, coil, spec, np.radians(th), 7.85, 0.0)
    Tp,Fp = state(si, coil, spec, np.radians(th), 7.85, -0.79)
    Tm,Fm = state(si, coil, spec, np.radians(th), 7.85, 0.79)
    print(f"th {th}: detent {T0*1e6:.1f} uNm (Fz {F0[2]*1e3:.0f} mN) | coil -0.79: {Tp*1e6:.1f} (Fz {Fp[2]*1e3:.0f}) | +0.79: {Tm*1e6:.1f} (Fz {Fm[2]*1e3:.0f})")
