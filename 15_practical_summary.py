"""Practical summary from existing outputs (does not retrain models).

Reads metrics_primary.csv, metrics_broad.csv, and metrics_confirmation.csv and writes
results/practical_error_budget.csv and results/practical_paired_contrasts.csv. All
analyses here are exploratory (not registered in FROZEN_PROTOCOL.md).

1. Error budget: median and IQR of per-unit MAE within and across formations, plus
   quartz-equivalent porosity error (MAE / 1.65 in percentage points).
2. Paired cross-formation comparisons between Ridge and each other model, using a
   hierarchical bootstrap ((formation, cluster), then unit — consistent with
   03_run_statistics.py and 13_hierarchical_ci_sensitivity.py).
"""
import os

import numpy as np
import pandas as pd

import rhob_lib as L

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
RHO_RANGE = 2.65 - 1.00  # denominator of PHIT = (2.65 - rho)/1.65, frozen in protocol
B = 2000
SEED = 12345
MODELS = ["gardner", "ridge", "hgb", "rf", "mlp"]


def load(name):
    if name == "primary":
        d = pd.read_csv(os.path.join(RESULTS, "metrics_primary.csv"))
        d["cross"] = ~d["source"].eq("within")
        d = d.rename(columns={"target_form": "form"})
        d["grp"] = d["cluster"]
    elif name == "broad":
        d = pd.read_csv(os.path.join(RESULTS, "metrics_broad.csv"))
        d = d.rename(columns={"target_form": "form"})
        d["cross"] = ~d["source"].eq("within")
        d["grp"] = d["cluster"]
    else:
        d = pd.read_csv(os.path.join(RESULTS, "metrics_confirmation.csv"))
        d["cross"] = ~d["source"].eq("within")
        # Map confirmation wells to 20 km spatial clusters (same logic as 13_hierarchical_ci_sensitivity.py)
        dev = pd.read_pickle(L.CACHE / "dev.pkl")
        dev_wells = set(dev[dev.qc].WELL)
        tests = pd.concat([pd.read_pickle(L.CACHE / f"{n}.pkl").query("qc") for n in ("leaderboard", "hidden")])
        tests = tests[~tests.WELL.isin(dev_wells)]
        cl = L.spatial_clusters(tests[tests.WELL.isin(set(d["well"]))])
        assert not (set(d["well"]) - set(cl)), "confirmation wells missing coordinates"
        d["grp"] = d["well"].map(cl)
    d["grp"] = d["form"].astype(str) + "|" + d["grp"].astype(str)  # (formation, cluster) matches 03_run_statistics.py & 13_hierarchical_ci_sensitivity.py
    d["unit"] = d["well"].astype(str) + "|" + d["form"].astype(str)
    return d


def wide(d):
    w = d.pivot_table(index=["unit", "grp"], columns=["model", "cross"], values="mae")
    w.columns = [f"{m}_{'cross' if c else 'within'}" for m, c in w.columns]
    return w.reset_index()


def boot_median(x, grp, rng):
    gids = np.unique(grp)
    idx_by = {g: np.where(grp == g)[0] for g in gids}
    out = np.empty(B)
    for b in range(B):
        pick = rng.choice(gids, size=len(gids), replace=True)
        idx = np.concatenate([rng.choice(idx_by[g], size=len(idx_by[g]), replace=True) for g in pick])
        out[b] = np.median(x[idx])
    return np.percentile(out, [2.5, 97.5])


def main():
    budget, paired = [], []
    rng = np.random.default_rng(SEED)
    for name in ["primary", "broad", "confirmation"]:
        w = wide(load(name))
        for m in MODELS:
            win, cr = w[f"{m}_within"].to_numpy(), w[f"{m}_cross"].to_numpy()
            ok = np.isfinite(win) & np.isfinite(cr)
            win, cr = win[ok], cr[ok]
            budget.append({
                "set": name, "model": m, "n_units": int(ok.sum()),
                "within_median": np.median(win), "within_q25": np.percentile(win, 25), "within_q75": np.percentile(win, 75),
                "cross_median": np.median(cr), "cross_q25": np.percentile(cr, 25), "cross_q75": np.percentile(cr, 75),
                "share_cross_worse": float(np.mean(cr > win)),
                "phit_pp_within": 100 * np.median(win) / RHO_RANGE,
                "phit_pp_cross": 100 * np.median(cr) / RHO_RANGE,
            })
        for m in ["gardner", "hgb", "rf", "mlp"]:
            a, b_ = w["ridge_cross"].to_numpy(), w[f"{m}_cross"].to_numpy()
            ok = np.isfinite(a) & np.isfinite(b_)
            diff = (a - b_)[ok]
            lo, hi = boot_median(diff, w["grp"].to_numpy()[ok], rng)
            paired.append({
                "set": name, "contrast": f"ridge_minus_{m}_cross", "n_units": int(ok.sum()),
                "median_diff": float(np.median(diff)), "ci_lo": lo, "ci_hi": hi,
                "share_ridge_worse": float(np.mean(diff > 0)),
            })
    pd.DataFrame(budget).round(4).to_csv(os.path.join(RESULTS, "practical_error_budget.csv"), index=False)
    pd.DataFrame(paired).round(4).to_csv(os.path.join(RESULTS, "practical_paired_contrasts.csv"), index=False)
    print(pd.DataFrame(budget).round(4).to_string())
    print(pd.DataFrame(paired).round(4).to_string())


if __name__ == "__main__":
    main()
