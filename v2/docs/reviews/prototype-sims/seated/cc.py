import numpy as np
from seat import *
# force on the back cube from the front cube, both magnetised +z, rotor frame; vary the back cube's x
def force(dx, same=True, Jr=1.2):
    a = Cube(5.0, Jr, (0, -2.0, 5.15), Rot.identity())
    b = Cube(5.0, Jr if same else -Jr, (dx, 2.0, -5.15), Rot.identity())
    p, m = b.dipoles(4)
    _, F = torque_on(p, m, a.field_B, np.zeros(3), np.array([1.0,0,0]))
    return F*1e3
for dx in (0.0, -1.0, -2.0, -4.0, -7.9):
    print(f"back cube shifted {dx:+.1f} mm along the tunnel: force on it (mN) parallel {np.round(force(dx),0)} | reversed {np.round(force(dx,False),0)}")
