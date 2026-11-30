import numpy as np
def profile_pts(R=10.0, F=8.5, chamfer=True, n=4000):
    """Boundary points of circle R cut by flats |z|<=F and (optionally) the diamond |y|+|z|<=C+F."""
    C = np.sqrt(R*R-F*F)
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    pts = np.c_[R*np.sin(a), -R*np.cos(a)]          # y, z
    pts[:,1] = np.clip(pts[:,1], -F, F)
    if chamfer:
        lim = C+F
        s = np.abs(pts[:,0])+np.abs(pts[:,1])
        k = s > lim
        pts[k] *= (lim/s[k])[:,None]                  # pull onto the diamond (radially; fine for a support fn)
    # add the flat corners and chamfer vertices densely
    return pts
def support(theta, pts):
    """axle height when resting on the plate after turning theta (rad, about x): max of -z of rotated pts.
    Rotation (y,z)->(y cos - z sin, y sin + z cos). Also returns contact y."""
    c, s = np.cos(theta), np.sin(theta)
    z = pts[:,0]*s + pts[:,1]*c
    i = np.argmin(z)
    y = pts[i,0]*c - pts[i,1]*s
    return -z[i], y
if __name__ == "__main__":
    P = profile_pts()
    for d in (0,10,20,30,31.8,40,45,50,58.2,70,90,110,121.8,130,135,140,148.2,150,160,170,175,180):
        h,y = support(np.radians(d), P)
        print(f"{d:6.1f}: h {h:.3f}  contact y {y:+.2f}")
