"""Sensitivity: primary pair without the QC mask (range filter only). Same spatial folds, classical models + MLP lam=0."""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import rhob_lib as L
import rhob_models as M

PRIMARY = ["Sognefjord Fm.", "Statfjord Fm."]
KINDS = ["gardner", "ridge", "hgb", "rf"]


def fold(df, tf, src, c):
    base = df[df.valid_noqc]
    test_all = base[(base.FORMATION == tf) & (base.cluster == c)]
    wells = [w for w, g in test_all.groupby("WELL") if len(g) >= 500]
    if not wells:
        return []
    s = base[base.FORMATION == (tf if src == "within" else src)]
    tr = L.cap_rows(s[s.cluster != c])
    if len(tr) < 3000:
        return []
    fits = {k: M.fit_classical(tr, k) for k in KINDS}
    fits["mlp"] = M.fit_mlp(tr, None, 0.0, seed=0)
    out = []
    for w in wells:
        te = test_all[test_all.WELL == w].sort_values("DEPTH_MD")
        y = te[L.TARGET].to_numpy()
        for k, f in fits.items():
            out.append({"target_form": tf, "source": src, "mode": "within" if src == "within" else "cross", "cluster": int(c), "well": w, "model": k, "n_test": len(te), **L.metrics(y, f(te))})
    return out


def main():
    df = pd.read_pickle(L.CACHE / "dev.pkl")
    av = pd.read_csv(L.OUT / "well_availability_qc.csv")
    jobs = []
    for tf in PRIMARY:
        other = [f for f in PRIMARY if f != tf][0]
        for c in sorted(av[(av.FORMATION == tf) & (av.n_qc >= 500)].cluster.unique()):
            jobs += [(tf, "within", c), (tf, other, c)]
    res = Parallel(n_jobs=4)(delayed(fold)(df, *j) for j in jobs)
    r = pd.DataFrame([x for c in res for x in c])
    r.to_csv(L.OUT / "metrics_no_qc.csv", index=False)
    print(r.groupby(["mode", "model"]).mae.agg(["mean", "median", "count"]).round(4).to_string())
    q = pd.read_csv(L.OUT / "metrics_primary.csv")
    q["mode"] = np.where(q.source == "within", "within", "cross")
    j = r.merge(q[["well", "target_form", "mode", "model", "mae"]], on=["well", "target_form", "mode", "model"], suffixes=("_noqc", "_qc"))
    print("\nQC vs noQC MAE (same wells, mean):")
    print(j.groupby(["mode", "model"])[["mae_qc", "mae_noqc"]].mean().round(4).to_string())
    for m in ["ridge", "hgb", "mlp"]:
        p = r[r.model == m].pivot_table(index=["target_form", "well"], columns="mode", values="mae").dropna()
        print(m, "cross-within median (noQC):", round(float((p["cross"] - p["within"]).median()), 4), "n", len(p))


if __name__ == "__main__":
    main()
