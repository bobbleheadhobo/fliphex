"""Compute torque tables tau(theta, I) for a parameter set, cached to JSON."""
import numpy as np, json, hashlib, os, sys
from multiprocessing import Pool

CACHE = os.path.join(os.path.dirname(__file__), "cache")
os.makedirs(CACHE, exist_ok=True)

def _key(model, P, thetas, currents, extra):
    s = json.dumps([model, P, list(map(float, thetas)), list(map(float, currents)), extra], sort_keys=True, default=str)
    return hashlib.sha1(s.encode()).hexdigest()[:16]

def _job(args):
    model, P, I, thetas, extra = args
    mod = __import__(model)
    si, coils = mod.make_scene(P)
    return [mod.torque(P, si, coils, th, I, **extra) for th in thetas]

def table(model, P, thetas_deg, currents, extra=None, procs=4):
    extra = extra or {}
    thetas = np.radians(thetas_deg)
    k = _key(model, P, thetas_deg, currents, extra)
    f = os.path.join(CACHE, f"{model}_{k}.json")
    if os.path.exists(f):
        d = json.load(open(f))
        return np.array(d["T"])
    with Pool(procs) as pool:
        rows = pool.map(_job, [(model, P, I, thetas, extra) for I in currents])
    T = np.array(rows)
    json.dump(dict(P=P, thetas_deg=list(map(float, thetas_deg)), currents=list(map(float, currents)), T=T.tolist(), extra=str(extra)), open(f, "w"))
    return T
