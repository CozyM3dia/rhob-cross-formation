"""Validation ladder figure from results/validation_naive_vs_spatial.csv (exploratory analysis)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import rhob_lib as L

SCHEMES = [("random_rows", "Random rows"), ("leave_one_well", "Leave one well out"), ("cluster_blocked", "Cluster blocked"), ("cross_formation", "Other formation")]
COL = {"ridge": "#0072B2", "hgb": "#D55E00"}
NAME = {"ridge": "Ridge", "hgb": "HGB"}


def main():
    d = pd.read_csv(L.OUT / "validation_naive_vs_spatial.csv")
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    rng = np.random.default_rng(1)
    for j, m in enumerate(["ridge", "hgb"]):
        for i, (key, _) in enumerate(SCHEMES):
            v = d[(d.model == m) & (d.scheme == key)].mae.to_numpy()
            x = i + (-0.17 if j == 0 else 0.17)
            ax.scatter(x + rng.uniform(-0.07, 0.07, len(v)), v, s=11, alpha=0.45, color=COL[m], edgecolor="none")
            med = np.median(v)
            ax.hlines(med, x - 0.14, x + 0.14, color="black", lw=1.8, zorder=3)
            ax.text(x, 0.365, f"{med:.3f}", ha="center", va="bottom", fontsize=8, color=COL[m])
    ax.set_xticks(range(len(SCHEMES)), [s for _, s in SCHEMES], fontsize=9)
    ax.set_ylabel("MAE per test unit (g/cm$^3$)")
    ax.set_ylim(0, 0.40)
    for m in COL:
        ax.scatter([], [], color=COL[m], label=NAME[m], s=18)
    ax.plot([], [], color="black", lw=1.8, label="Median")
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.58), fontsize=8.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    out = L.OUT / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "F13_validation_ladder.png", dpi=300)
    fig.savefig(out / "F13_validation_ladder.pdf")
    print("n per cell:", d.groupby(["model", "scheme"]).size().to_dict(), "max mae", d.mae.max())


if __name__ == "__main__":
    main()
