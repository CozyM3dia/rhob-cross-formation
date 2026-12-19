"""How optimistic is naive validation? Exploratory analysis, not registered.

For the 35 primary units (test well h in formation F), compares Ridge and HGB MAE
under three train-test schemes inside formation F:

  random_rows     : 80% of rows from well h go to training, 20% random rows to test.
                    Training also includes all other wells in F.
  leave_one_well  : well h is held out, while neighboring wells in the same cluster remain.
  cluster_blocked : protocol reference (results/metrics_primary.csv): entire 20 km cluster of h held out.

The cross-formation scheme (cross_formation) is also read from metrics_primary.csv. No new models.
Outputs: results/validation_naive_vs_spatial.csv.
"""
import os

import numpy as np
import pandas as pd

import rhob_lib as L
import rhob_models as M

MODELS = ["ridge", "hgb"]
SEED = 1


def main():
    df = pd.read_pickle(L.CACHE / "dev.pkl")
    df = df[df.qc]
    met = pd.read_csv(L.OUT / "metrics_primary.csv")
    ref = met[met.model.isin(MODELS)].copy()
    ref["scheme"] = np.where(ref.source.eq("within"), "cluster_blocked", "cross_formation")
    units = ref[ref.scheme.eq("cluster_blocked")][["target_form", "well", "cluster"]].drop_duplicates()
    rows = []
    for _, u in units.iterrows():
        f, w, c = u.target_form, u.well, u.cluster
        pool = df[df.FORMATION == f]
        te_all = pool[pool.WELL == w].sort_values("DEPTH_MD")
        if len(te_all) < 500:
            continue
        rng = np.random.default_rng(SEED + int(c))
        mask = rng.random(len(te_all)) < 0.2
        schemes = {
            "random_rows": (pd.concat([pool[pool.WELL != w], te_all[~mask]]), te_all[mask]),
            "leave_one_well": (pool[pool.WELL != w], te_all),
        }
        for name, (tr, te) in schemes.items():
            tr = L.cap_rows(tr)
            for m in MODELS:
                pred = M.fit_classical(tr, m)(te)
                rows.append({"target_form": f, "well": w, "cluster": int(c), "scheme": name, "model": m,
                             "mae": float(np.mean(np.abs(pred - te[L.TARGET].to_numpy())))})
        print("done", f, w, flush=True)
    new = pd.DataFrame(rows)
    old = ref[["target_form", "well", "cluster", "scheme", "model", "mae"]]
    allr = pd.concat([new, old], ignore_index=True)
    allr.to_csv(L.OUT / "validation_naive_vs_spatial.csv", index=False)
    s = allr.groupby(["model", "scheme"]).mae.agg(["median", "mean", "count"]).round(4)
    print(s.to_string())
    pw = allr.pivot_table(index=["target_form", "well", "model"], columns="scheme", values="mae").reset_index()
    for m in MODELS:
        d = pw[pw.model == m]
        for a, b in [("random_rows", "cluster_blocked"), ("leave_one_well", "cluster_blocked"), ("cluster_blocked", "cross_formation"), ("random_rows", "cross_formation")]:
            x = (d[b] - d[a]).dropna()
            print(m, f"{b}-{a}", "median", round(float(np.median(x)), 4), "n", len(x), "share_b_worse", round(float((x > 0).mean()), 3))


if __name__ == "__main__":
    main()
