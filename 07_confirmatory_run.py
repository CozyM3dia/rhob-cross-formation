"""Untouched confirmatory run on FORCE leaderboard + hidden test wells. Run ONCE with the frozen config.

Tests only H1 (cross worse than within) and H2 (no nonlinear gain over ridge), per FROZEN_PROTOCOL.md.
Source frame excludes every dev well whose location is within 20 km of the test well.
"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy import stats

import rhob_lib as L
import rhob_models as M

N_SEEDS = 3
dev = pd.read_pickle(L.CACHE / "dev.pkl")
dev = dev[dev.qc]
av = pd.read_csv(L.OUT / "well_availability_qc.csv")
elig = av[av.n_qc >= 500].groupby("FORMATION").cluster.nunique()
FORMS = sorted(set(elig[elig >= 6].index) | {"Sognefjord Fm.", "Statfjord Fm."})
dev_xy = dev.groupby("WELL")[["X_LOC", "Y_LOC"]].mean()

tests = []
for key in ("leaderboard", "hidden"):
    t = pd.read_pickle(L.CACHE / f"{key}.pkl")
    t["set"] = key
    tests.append(t[t.qc])
tests = pd.concat(tests)
overlap = set(tests.WELL) & set(dev.WELL)
print("well-name overlap dev/test:", sorted(overlap))
tests = tests[~tests.WELL.isin(overlap)]


def run(set_name, well, form, g):
    xy = g[["X_LOC", "Y_LOC"]].mean()
    dist = np.hypot(dev_xy.X_LOC - xy.X_LOC, dev_xy.Y_LOC - xy.Y_LOC) / 1000.0
    near = set(dist[dist <= L.CLUSTER_KM].index)
    out = []
    te = g.sort_values("DEPTH_MD")
    y = te[L.TARGET].to_numpy()
    for src in ("within", "other_pooled"):
        s = dev[(dev.FORMATION == form) if src == "within" else (dev.FORMATION != form)]
        tr = L.cap_rows(s[~s.WELL.isin(near)])
        if len(tr) < 3000:
            continue
        for kind in ("median", "gardner", "ridge", "hgb", "rf"):
            out.append({"set": set_name, "well": well, "form": form, "source": src, "model": kind, "n_test": len(te), "n_train": len(tr), "min_dist_dev_km": float(dist.min()), **L.metrics(y, M.fit_classical(tr, kind)(te))})
        ms = [L.metrics(y, M.fit_mlp(tr, None, 0.0, seed=k)(te)) for k in range(N_SEEDS)]
        out.append({"set": set_name, "well": well, "form": form, "source": src, "model": "mlp", "n_test": len(te), "n_train": len(tr), "min_dist_dev_km": float(dist.min()), **{k: float(np.mean([m[k] for m in ms])) for k in ms[0]}})
    return out


jobs = [(s, w, f, g) for (s, w, f), g in tests.groupby(["set", "WELL", "FORMATION"]) if f in FORMS and len(g) >= 500]
print(len(jobs), "test (well, formation) units")
res = Parallel(n_jobs=4)(delayed(run)(*j) for j in jobs)
r = pd.DataFrame([x for c in res for x in c])
r.to_csv(L.OUT / "metrics_confirmation.csv", index=False)
r["mode"] = np.where(r.source == "within", "within", "cross")
pd.set_option("display.width", 250)
print(r.groupby(["mode", "model"]).mae.agg(["mean", "median", "std", "count"]).round(4).to_string())

rng = np.random.default_rng(99)
lines = []
for mod in ("ridge", "hgb", "rf", "mlp"):
    p = r[r.model == mod].pivot_table(index=["set", "well", "form"], columns="mode", values="mae").dropna()
    d = (p["cross"] - p["within"]).to_numpy()
    if len(d) >= 5:
        bs = [np.median(rng.choice(d, len(d))) for _ in range(2000)]
        lines.append(f"H1 {mod}: n={len(d)} median(cross-within)={np.median(d):.4f} CI[{np.percentile(bs,2.5):.4f},{np.percentile(bs,97.5):.4f}] wilcoxon p(greater)={stats.wilcoxon(d, alternative='greater').pvalue:.4g} share_worse={np.mean(d>0):.2f}")
w = r[r["mode"] == "within"].pivot_table(index=["set", "well", "form"], columns="model", values="mae")
for mod in ("hgb", "rf", "mlp"):
    imp = (w["ridge"] - w[mod]).dropna().to_numpy()  # positive = model better than ridge
    bs = [np.median(rng.choice(imp, len(imp))) for _ in range(2000)]
    lines.append(f"H2 {mod}: n={len(imp)} median(ridge-{mod})={np.median(imp):.4f} CI[{np.percentile(bs,2.5):.4f},{np.percentile(bs,97.5):.4f}] upper<delta(0.005)={np.percentile(bs,97.5) < 0.005}")
print("\n".join(lines))
(L.OUT / "hypotheses_confirmation.txt").write_text("\n".join(lines))
