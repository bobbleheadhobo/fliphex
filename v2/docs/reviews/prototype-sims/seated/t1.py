import time, numpy as np
from seat import *
# sanity: cube on-axis field vs closed form, 5 mm cube, 2.5 mm from face
c = Cube(5.0, 1.2, (0,0,0), Rot.identity())
B = c.field_B(np.array([[0,0,5.0e-3]]))[0,2]
a=b=5.0; L=5.0; z=2.5
f=lambda z: np.arctan(a*b/(2*z*np.sqrt(4*z*z+a*a+b*b)))
print("cube Bz at 2.5 mm:", round(B,4), "closed form", round(1.2/np.pi*(f(z)-f(z+L)),4))
E=2.0
spec=[("cube",5.0, E,-5.15),("cube",5.0,-E,5.15)]
for g in (0.0, 1.0, 2.0, 4.0):
    si, coil = relay(-1.0-g); shift(si, coil, E); built(si)
    t=time.time()
    out=[]
    for I in (0.0, -0.0714, 0.0714):
        T,F = state(si, coil, spec, 0.0, 8.5, I)
        out.append((I, T*1e6, F[1]*1e3, F[2]*1e3))
    print(f"gap {g}: cells {si.n}, {time.time()-t:.1f}s", [(I, round(T), round(Fy), round(Fz)) for I,T,Fy,Fz in out])
