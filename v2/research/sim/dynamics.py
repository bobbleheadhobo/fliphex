"""Rotor/dot dynamics: integrate I*th'' = tau(th, i(t)) - b*th' with end stops.
tau table from tables.py (theta 0..180 deg, symmetric: tau(-th) = -tau(th),
tau(180+x) = tau(x) by symmetry of a 2-pole rotor in a symmetric scene)."""
import numpy as np

class TorqueModel:
    def __init__(self, thetas_deg, currents, T):
        self.th = np.radians(np.asarray(thetas_deg, float))
        self.I = np.asarray(currents, float)
        self.T = np.asarray(T, float)   # (nI, nth) for theta in [0, pi]

    def __call__(self, theta, i):
        # map theta into [0, pi]: rotor has 2-fold symmetry about the axle
        t = np.mod(theta, 2 * np.pi)
        sign = 1.0
        if t > np.pi:
            t = 2 * np.pi - t
            sign = -1.0
        # interpolate in current (clip, linear) then in theta
        ii = np.clip(abs(i), self.I[0], self.I[-1])
        col = np.array([np.interp(ii, self.I, self.T[:, k]) for k in range(self.T.shape[1])])
        tau = np.interp(t, self.th, col)
        if i < 0:   # reversed current: tau(th,-I) = -tau(pi-th, I)
            tau = -np.interp(np.pi - t, self.th,
                             np.array([np.interp(ii, self.I, self.T[:, k]) for k in range(self.T.shape[1])]))
            # detent part is symmetric so this is consistent
        return sign * tau

def simulate(tm, J, i_amp, t_pulse, th0, th_stop_lo, th_stop_hi, b=None,
             e_rest=0.3, tL=0.2e-3, t_end=0.25, dt=2e-5, friction=0.5e-6):
    """Return (t, theta, success_time or None). Coil current is i_amp for
    t<t_pulse with first-order rise tL. Stops at th_stop_lo/hi (rad)."""
    th, w, t = th0, 0.0, 0.0
    if b is None:
        b = 2e-8  # N m s/rad, air + bearing damping (ASSUMED)
    target = th_stop_hi if i_amp > 0 else th_stop_lo
    ts, ths = [], []
    settled_at = None
    while t < t_end:
        if t < t_pulse:
            i = i_amp * (1 - np.exp(-t / tL))
        else:
            i = i_amp * (1 - np.exp(-t_pulse / tL)) * np.exp(-(t - t_pulse) / tL)
        tau = tm(th, i) - b * w - np.sign(w) * friction
        w += tau / J * dt
        th += w * dt
        if th < th_stop_lo:
            th = th_stop_lo; w = -w * e_rest
        if th > th_stop_hi:
            th = th_stop_hi; w = -w * e_rest
        ts.append(t); ths.append(th)
        t += dt
    ths = np.array(ths)
    # success = ends in the target half (the other detent well), at rest
    mid = 0.5 * (th_stop_lo + th_stop_hi)
    ok = (ths[-1] > mid) if i_amp > 0 else (ths[-1] < mid)
    final = ths[-1]
    tt = None
    if ok:
        far = np.where(abs(ths - final) > np.radians(5))[0]
        tt = ts[far[-1] + 1] if len(far) else 0.0
    return np.array(ts), ths, ok, tt

def rotor_inertia(D, L, wall, mag_d, mag_l, rho=1240.0, rho_mag=7500.0,
                  cap_fill=0.6, cap_t=None):
    """Hollow cylinder rotor: side wall (thickness `wall`), two end caps
    (spoked, `cap_fill` of a full disc), a tube around the rod magnet across
    the diameter, plus the magnet. mm in, kg m^2 out."""
    Rm = D / 2e3
    Lm = L / 1e3
    w = wall / 1e3
    ct = (cap_t if cap_t else wall) / 1e3
    m_side = rho * 2 * np.pi * Rm * Lm * w
    I_side = m_side * Rm ** 2
    m_cap = rho * np.pi * Rm ** 2 * ct * cap_fill
    I_caps = 2 * 0.5 * m_cap * Rm ** 2
    # tube around the magnet, OD = mag_d + 2*wall, spanning the diameter
    ro, ri = (mag_d / 2 + wall) / 1e3, (mag_d / 2) / 1e3
    m_web = rho * np.pi * (ro ** 2 - ri ** 2) * (D / 1e3)
    I_web = m_web * (D / 1e3) ** 2 / 12
    m_mag = rho_mag * np.pi * (mag_d / 2e3) ** 2 * (mag_l / 1e3)
    I_mag = m_mag * (mag_l / 1e3) ** 2 / 12
    return I_side + I_caps + I_web + I_mag, m_side + 2 * m_cap + m_web + m_mag
