"""Flap dynamics from the torque tables: J th'' = tau(th, i) - f sign(w) - b w; base at 0 and 180 deg (restitution e)."""
import json, sys, numpy as np
THS = [0, 5, 10, 20, 30, 45, 60, 90, 120, 150, 170, 180]

def table(res, name, case):
    d = res[name][case]
    keys = sorted(d, key=lambda k: abs(float(k)))
    t0 = np.array([d[keys[0]][str(t)] for t in THS]) * 1e-6
    t1 = np.array([d[keys[1]][str(t)] for t in THS]) * 1e-6
    return t0, t1, abs(float(keys[1]))

def run(t0, t1, J, tp, f=2e-6, b=5e-9, e=0.3, tL=0.17e-3, t_end=0.3, dt=5e-6):
    th, w, t = 0.0, 0.0, 0.0
    thr = np.radians(THS)
    hits, vland, tland = 0, None, None
    while t < t_end:
        a = (1 - np.exp(-t / tL)) if t < tp else (1 - np.exp(-tp / tL)) * np.exp(-(t - tp) / tL)
        tau = np.interp(th, thr, t0) * (1 - a) + np.interp(th, thr, t1) * a
        if w == 0.0 and abs(tau) <= f:
            pass                       # static: held by friction / pressed on the base
        else:
            tau_net = tau - f * np.sign(w if w != 0 else tau) - b * w
            w += tau_net / J * dt
            th += w * dt
        if th < 0:
            th, w = 0.0, (-w * e if w < -0.5 else 0.0)
        if th > np.pi:
            if vland is None:
                vland, tland = w, t
            th, w = np.pi, (-w * e if w > 0.5 else 0.0)
            hits += 1
        t += dt
    return (th > np.pi * 0.99), tland, vland, np.degrees(th)

if __name__ == "__main__":
    fn, names = sys.argv[1], sys.argv[2:]
    res = json.load(open(fn))
    import os
    J = 5.2e-9
    F = float(os.environ.get("FRIC", "2e-6"))
    for name in names:
        for case in ("none", "nbr0", "nbr180"):
            t0, t1, I = table(res, name, case)
            row = []
            for tp in (12, 16, 20, 24, 32, 40, 50, 65, 80, 100):
                ok, tl, vl, thf = run(t0, t1, J, tp * 1e-3, f=F)
                row.append(f"{tp}ms:" + (f"ok@{tl*1e3:.0f}ms,{vl:.0f}r/s" if ok else ("no" if thf < 1 else f"STUCK@{thf:.0f}deg")))
            print(name, case, f"I={I} f={F*1e6:.0f}uNm", " ".join(row), flush=True)
