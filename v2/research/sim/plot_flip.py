"""Figure: torque on the rotor vs angle (pair of 3x1 discs, CD54 1 mH).
Colours: validated categorical slots 1-4 of the dataviz reference palette;
line styles + direct labels as secondary encoding."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("results_flip.json"))["pair_3x1_CD54"]
th = list(range(0, 181, 10))
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, I in zip(axes, ("0.8", "1.25")):
    series = [("magnetic detent (coil off)", d["free"]["0.0"]["T"], C[0], "-"),
              (f"coil on {I} A, neighbours neutral", d["free"][I]["T"], C[1], "-"),
              (f"coil on, 8 neighbours resist", d["hard"][I]["T"], C[2], "--"),
              (f"coil on, 8 neighbours help", d["easy"][I]["T"], C[3], ":")]
    for name, T, col, ls in series:
        y = [t * 1e6 for t in T]
        ax.plot(th, y, color=col, lw=2, ls=ls, label=name)
    ax.axhline(0, color="#9c9c9c", lw=1)
    ax.axvspan(0, 10, color="#e6e6e6"); ax.axvspan(170, 180, color="#e6e6e6")
    ax.set_title(f"coil current {I} A ({float(I) * 268:.0f} ampere-turns)", fontsize=11)
    ax.set_xlabel("rotor angle (deg)  - grey: beyond the end stops")
    ax.grid(axis="y", color="#eeeeee"); ax.set_xlim(0, 180)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
axes[0].set_ylabel("torque toward the flip (uN m)")
axes[1].legend(frameon=False, fontsize=9, loc="upper left")
fig.suptitle("Simulated torque on one rotor (two 3x1 mm N35 discs, CD54 1 mH, 15 mm pitch)", fontsize=12)
fig.tight_layout()
out = os.path.join("..", "figures"); os.makedirs(out, exist_ok=True)
fig.savefig(os.path.join(out, "torque_vs_angle.png"), dpi=130)
print("ok")
