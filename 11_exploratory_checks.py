"""Exploratory extras (NOT pre-registered): (a) extra input RDEP, (b) split-conformal 90% coverage per well.

Primary pair, same spatial folds. Labelled exploratory in every report.
"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold

import rhob_lib as L
import rhob_models as M
import zipfile

PRIMARY = ["Sognefjord Fm.", "Statfjord Fm."]
BASE = ["GR", "NPHI", "DTC"]
SETS = {"base": BASE, "plus_logRDEP": BASE + ["LRDEP"], "no_DTC": ["GR", "NPHI"]}


def fit_pred(tr, te, feats, kind):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    X, y = tr[feats].to_numpy(float), tr[L.TARGET].to_numpy(float)
    if kind == "ridge":
        sc = M.Scaler(X)
        m = Ridge(alpha=1.0).fit(sc(X), y)
        return m.predict(sc(te[feats].to_numpy(float)))
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0).fit(X, y)
    return m.predict(te[feats].to_numpy(float))


def fold(df, tf, src, c):
    test_all = df[(df.FORMATION == tf) & (df.cluster == c)]
    wells = [w for w, g in test_all.groupby("WELL") if len(g) >= 500]
    if not wells:
        return [], []
    s = df[df.FORMATION == (tf if src == "within" else src)]
    tr = L.cap_rows(s[s.cluster != c])
    if len(tr) < 3000:
        return [], []
    mode = "within" if src == "within" else "cross"
    feat_rows, conf_rows = [], []
    for name, feats in SETS.items():
        for kind in ("ridge", "hgb"):
            for w in wells:
                te = test_all[test_all.WELL == w].sort_values("DEPTH_MD")
                p = fit_pred(tr, te, feats, kind)
                feat_rows.append({"target_form": tf, "mode": mode, "cluster": int(c), "well": w, "featset": name, "model": kind, **L.metrics(te[L.TARGET].to_numpy(), p)})
    for kind in ("ridge", "hgb"):
        res = []
        groups = tr.cluster.to_numpy()
        if len(np.unique(groups)) >= 3:
            for itr, iva in GroupKFold(3).split(tr, groups=groups):
                a, b = tr.iloc[itr], tr.iloc[iva]
                res.append(np.abs(fit_pred(a, b, BASE, kind) - b[L.TARGET].to_numpy()))
            q = float(np.quantile(np.concatenate(res), 0.90))
            for w in wells:
                te = test_all[test_all.WELL == w].sort_values("DEPTH_MD")
                p = fit_pred(tr, te, BASE, kind)
                cov = float(np.mean(np.abs(p - te[L.TARGET].to_numpy()) <= q))
                conf_rows.append({"target_form": tf, "mode": mode, "cluster": int(c), "well": w, "model": kind, "q90_halfwidth": q, "coverage": cov})
    return feat_rows, conf_rows


def main():
    df = pd.read_pickle(L.CACHE / "dev.pkl")
    df = df[df.qc].copy()
    with zipfile.ZipFile(L.CACHE / "train.zip") as z:
        rd = pd.read_csv(z.open("train.csv"), sep=";", usecols=["WELL", "DEPTH_MD", "FORMATION", "RDEP"])
    rd["RDEP"] = pd.to_numeric(rd.RDEP, errors="coerce").replace(-999.25, np.nan)
    df = df.merge(rd, on=["WELL", "DEPTH_MD", "FORMATION"], how="left")
    df["LRDEP"] = np.log10(df.RDEP.clip(lower=0.05))
    df = df.dropna(subset=["LRDEP"])
    av = pd.read_csv(L.OUT / "well_availability_qc.csv")
    jobs = []
    for tf in PRIMARY:
        other = [f for f in PRIMARY if f != tf][0]
        for c in sorted(av[(av.FORMATION == tf) & (av.n_qc >= 500)].cluster.unique()):
            jobs += [(tf, "within", c), (tf, other, c)]
    out = Parallel(n_jobs=4)(delayed(fold)(df, *j) for j in jobs)
    f = pd.DataFrame([r for a, _ in out for r in a])
    c = pd.DataFrame([r for _, b in out for r in b])
    f.to_csv(L.OUT / "exploratory_featureset.csv", index=False)
    c.to_csv(L.OUT / "exploratory_conformal.csv", index=False)
    pd.set_option("display.width", 200)
    print(f.pivot_table(index=["mode", "featset"], columns="model", values="mae", aggfunc="mean").round(4).to_string())
    print()
    print(c.groupby(["mode", "model"]).agg(coverage_mean=("coverage", "mean"), coverage_min=("coverage", "min"), coverage_p10=("coverage", lambda x: np.quantile(x, 0.1)), halfwidth=("q90_halfwidth", "mean"), n=("well", "count")).round(3).to_string())


if __name__ == "__main__":
    main()
