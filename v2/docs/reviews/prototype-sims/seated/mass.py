import sys, math
sys.argv=[sys.argv[0]]
import bp
import cadquery as cq
rot = bp.rotor()
V = sum(s.Volume() for s in rot.solids().vals())
A = sum(f.Area() for f in rot.faces().vals())
# printed mass: 2 walls (0.8 mm) shell + 4 top/bottom-ish layers -> approximate shell 0.8 mm everywhere, 15% infill inside
shell = min(V, A*0.8)
m_pla = (shell + 0.15*(V-shell))*1.24e-3
m_solid = V*1.24e-3
m_cube = 0.125*7.5
print(f"rotor volume {V:.0f} mm3, area {A:.0f} mm2; PLA printed ~{m_pla:.2f} g (solid {m_solid:.2f} g); cubes 2x{m_cube:.2f} g")
m = m_pla + 2*m_cube
print(f"total ~{m:.2f} g, weight {m*9.81:.1f} mN")
# inertia about axle (x): solid body scaled by printed fraction + cubes
props = cq.Shape.computeMass  # not used
import OCP
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
g = GProp_GProps(); BRepGProp.VolumeProperties_s(rot.val().wrapped, g)
Ixx = g.MatrixOfInertia().Value(1,1)  # mm^5 (density 1)
print("Ixx solid (mm^5):", round(Ixx), " CoM:", [round(v,3) for v in (g.CentreOfMass().X(), g.CentreOfMass().Y(), g.CentreOfMass().Z())])
frac = m_pla/m_solid
# shell-weighted approx: most mass at outside -> use solid Ixx * frac as lower bound, and shell-ring estimate
J_pla = Ixx*1.24e-3*frac*1e-9  # g mm^2 -> kg m^2: g*mm^2 = 1e-3 kg *1e-6 m^2
J_pla = Ixx*1.24e-3*frac*1e-3*1e-6
r2 = 2.0**2+5.15**2 + 5.0**2/6
J_cubes = 2*m_cube*1e-3*r2*1e-6
print(f"J ~ {J_pla+J_cubes:.2e} kg m2 (PLA {J_pla:.2e} lower bound, cubes {J_cubes:.2e})")
