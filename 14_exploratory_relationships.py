"""EXPLORATORY, POST HOC (not registered). Decompose the cross-formation penalty into
covariate shift (input distributions) and relation shift (formation-specific linear RHOB relation).

Uses development (FORCE train) wells only. Test wells (leaderboard, hidden) are not touched.
Spatial folds: for each target cluster c, source models exclude training wells in cluster c.
Outputs: results/exploratory_relations/pairs.csv and summary.txt
"""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import roc_auc_score

import rhob_lib as L

FEATS = ["GR", "NPHI", "DTC"]
CAP = 2000
RNG = np.random.default_rng(1)
OUT = L.OUT / "exploratory_relations"
OUT.mkdir(parents=True, exist_ok=True)

dev = pd.read_pickle(L.CACHE / "dev.pkl")
dev = dev[dev.qc][["WELL", "FORMATION", "cluster", "RHOB", *FEATS]].dropna()

# Global standardization so coefficients are comparable across formations.
mu = dev[FEATS].mean()
sd = dev[FEATS].std()
dev[FEATS] = (dev[FEATS] - mu) / sd

counts = dev.groupby("FORMATION").cluster.nunique()
forms = sorted(counts[counts >= 6].index)
print(f"formations with >=6 clusters: {len(forms)}")


def cap(df):
    if len(df) <= CAP:
        return df
    return df.iloc[RNG.choice(len(df), CAP, replace=False)]


def fit_lin(df):
    m = LinearRegression().fit(df[FEATS].to_numpy(), df["RHOB"].to_numpy())
    return m


def auc_domain(a, b):
    a = cap(a)[FEATS].to_numpy()
    b = cap(b)[FEATS].to_numpy()
    X = np.vstack([a, b])
    y = np.r_[np.zeros(len(a)), np.ones(len(b))]
    idx = RNG.permutation(len(y))
    half = len(y) // 2
    tr, te = idx[:half], idx[half:]
    clf = LogisticRegression(max_iter=500).fit(X[tr], y[tr])
    return roc_auc_score(y[te], clf.predict_proba(X[te])[:, 1])


rows = []
for T in forms:
    tgt = dev[dev.FORMATION == T]
    for S in forms:
        if S == T:
            continue
        src = dev[dev.FORMATION == S]
        cross_err, within_err = [], []
        for c in sorted(tgt.cluster.unique()):
            test = tgt[tgt.cluster == c]
            tr_s = cap(src[src.cluster != c])
            tr_w = cap(tgt[tgt.cluster != c])
            if len(tr_s) < 500 or len(tr_w) < 500 or len(test) < 50:
                continue
            ms = fit_lin(tr_s)
            mw = fit_lin(tr_w)
            y = test.RHOB.to_numpy()
            cross_err.append(np.abs(ms.predict(test[FEATS].to_numpy()) - y))
            within_err.append(np.abs(mw.predict(test[FEATS].to_numpy()) - y))
        if not cross_err:
            continue
        cross = float(np.concatenate(cross_err).mean())
        within = float(np.concatenate(within_err).mean())
        # coefficient distance on the same global standardization
        bs = fit_lin(cap(src)).coef_
        bt = fit_lin(cap(tgt)).coef_
        coef_dist = float(np.linalg.norm(bs - bt))
        auc = float(auc_domain(src, tgt))
        rows.append({"source": S, "target": T, "n_clusters": len(cross_err),
                     "mae_cross": cross, "mae_within": within, "gap": cross - within,
                     "coef_dist": coef_dist, "auc_covariate": auc})

pairs = pd.DataFrame(rows)
pairs.to_csv(OUT / "pairs.csv", index=False)

rho_gap_auc = stats.spearmanr(pairs.gap, pairs.auc_covariate)
rho_gap_coef = stats.spearmanr(pairs.gap, pairs.coef_dist)
rho_auc_coef = stats.spearmanr(pairs.auc_covariate, pairs.coef_dist)
lines = [
    "EXPLORATORY, POST HOC. Not registered. Development wells only.",
    f"pairs: {len(pairs)}, target formations: {pairs.target.nunique()}",
    f"median gap (cross - within): {pairs.gap.median():.4f} g/cm3, share gap>0: {(pairs.gap > 0).mean():.2f}",
    f"Spearman gap vs covariate AUC: rho={rho_gap_auc.statistic:.3f}, p={rho_gap_auc.pvalue:.3g}",
    f"Spearman gap vs coefficient distance: rho={rho_gap_coef.statistic:.3f}, p={rho_gap_coef.pvalue:.3g}",
    f"Spearman covariate AUC vs coefficient distance: rho={rho_auc_coef.statistic:.3f}, p={rho_auc_coef.pvalue:.3g}",
]
(OUT / "summary.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
