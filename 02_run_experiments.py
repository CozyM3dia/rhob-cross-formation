"""Main experiment (FROZEN_PROTOCOL.md). Modes: primary | broad. Writes per-well metrics (+ predictions for primary)."""
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict

import rhob_lib as L
import rhob_models as M

MODE = sys.argv[1]
PRIMARY = ["Sognefjord Fm.", "Statfjord Fm."]
LAMBDAS = [0.0, 0.1, 1.0, 10.0]
RHO_M = [2.55, 2.65, 2.75, 2.85]
N_SEEDS = 3 if MODE == "primary" else 1


def load():
    df = pd.read_pickle(L.CACHE / "dev.pkl")
    return df[df.qc].copy()


def shift_auc(train, test, seed=0):
    rng = np.random.default_rng(seed)
    a = train[L.FEATS].sample(min(2000, len(train)), random_state=seed)
    b = test[L.FEATS].sample(min(2000, len(test)), random_state=seed)
    X = pd.concat([a, b]).to_numpy()
    y = np.r_[np.zeros(len(a)), np.ones(len(b))]
    p = cross_val_predict(HistGradientBoostingClassifier(max_iter=100, random_state=seed), X, y, cv=5, method="predict_proba")[:, 1]
    return float(roc_auc_score(y, p))


def inner_select(tr, kind):
    """Pick lambda by 3-fold GroupKFold over spatial clusters inside the training frame. kind: A|B."""
    groups = tr.cluster.to_numpy()
    if len(np.unique(groups)) < 3:
        return 0.0, {}
    scores = {lam: [] for lam in LAMBDAS}
    for itr, iva in GroupKFold(3).split(tr, groups=groups):
        a, b = tr.iloc[itr], tr.iloc[iva]
        line = M.CalibratedLine(a) if kind == "B" else None
        la = line(a) if kind == "B" else M.prior_line_fixed(a.NPHI.to_numpy())
        for lam in LAMBDAS:
            f = M.fit_mlp(a, la, lam, seed=0)
            scores[lam].append(float(np.mean(np.abs(f(b) - b[L.TARGET].to_numpy()))))
    mean = {lam: float(np.mean(v)) for lam, v in scores.items()}
    best = min(LAMBDAS, key=lambda lam: (round(mean[lam], 5), lam))
    return best, mean


def one_fold(df, target_form, source, cluster):
    t0 = time.time()
    test_all = df[(df.FORMATION == target_form) & (df.cluster == cluster)]
    test_wells = [w for w, g in test_all.groupby("WELL") if len(g) >= 500]
    if not test_wells:
        return [], []
    if source == "within":
        src = df[df.FORMATION == target_form]
    elif source == "other_pooled":
        src = df[df.FORMATION != target_form]
    else:
        src = df[df.FORMATION == source]
    tr = L.cap_rows(src[src.cluster != cluster])
    if len(tr) < 3000 or tr.cluster.nunique() < 3:
        return [], []
    rows, preds = [], []
    results = {}  # name -> {well: prediction array (seed-mean MAE tracked separately)}
    seeds_mae = {}

    def record(name, fn_by_seed):
        for w in test_wells:
            te = test_all[test_all.WELL == w].sort_values("DEPTH_MD")
            y = te[L.TARGET].to_numpy()
            ms = []
            for k, fn in enumerate(fn_by_seed):
                p = fn(te)
                ms.append(L.metrics(y, p))
                if k == 0 and MODE == "primary":
                    preds.append(pd.DataFrame({"WELL": w, "DEPTH_MD": te.DEPTH_MD.to_numpy(), "model": name, "target_form": target_form, "source": source, "rho_obs": y, "rho_pred": p}))
            rows.append({"target_form": target_form, "source": source, "cluster": int(cluster), "well": w, "model": name, "n_test": len(te), **{k: float(np.mean([m[k] for m in ms])) for k in ("mae", "rmse", "bias", "r2")}, "mae_sd_seed": float(np.std([m["mae"] for m in ms]))})

    for kind in ("median", "gardner", "ridge", "hgb", "rf"):
        record(kind, [M.fit_classical(tr, kind)])

    fixed_line = M.prior_line_fixed(tr.NPHI.to_numpy())
    mlp_fns = [M.fit_mlp(tr, None, 0.0, seed=s) for s in range(N_SEEDS)]
    record("mlp", mlp_fns)

    if MODE == "primary":
        calib = M.CalibratedLine(tr)
        lineB = calib(tr)
        selA, scoreA = inner_select(tr, "A")
        selB, scoreB = inner_select(tr, "B")
        record("pi_a_sel", [M.fit_mlp(tr, fixed_line, selA, seed=s) for s in range(N_SEEDS)])
        record("pi_b_sel", [M.fit_mlp(tr, lineB, selB, seed=s) for s in range(N_SEEDS)])
        sel_rows = [{"target_form": target_form, "source": source, "cluster": int(cluster), "variant": "A", "lambda_sel": selA, **{f"inner_mae_{k}": v for k, v in scoreA.items()}}, {"target_form": target_form, "source": source, "cluster": int(cluster), "variant": "B", "lambda_sel": selB, **{f"inner_mae_{k}": v for k, v in scoreB.items()}}]
        for lam in LAMBDAS[1:]:
            record(f"pi_b_lam{lam:g}", [M.fit_mlp(tr, lineB, lam, seed=0)])
        for rm in RHO_M:
            line = M.prior_line_fixed(tr.NPHI.to_numpy(), rho_m=rm)
            for lam in LAMBDAS[1:]:
                record(f"pi_a_rm{rm:g}_lam{lam:g}", [M.fit_mlp(tr, line, lam, seed=0)])
    else:
        sel_rows = []
        for lam in LAMBDAS[1:]:
            record(f"pi_a_rm2.65_lam{lam:g}", [M.fit_mlp(tr, fixed_line, lam, seed=0)])

    for w in test_wells:
        te = test_all[test_all.WELL == w]
        auc = shift_auc(tr, te)
        for r in rows:
            if r["well"] == w and r["cluster"] == int(cluster) and "shift_auc" not in r:
                r["shift_auc"] = auc
                r["n_train"] = len(tr)
                r["train_wells"] = tr.WELL.nunique()
    print(f"fold {MODE} {target_form} <- {source} cl{cluster} wells={len(test_wells)} train={len(tr)} {time.time()-t0:.0f}s", flush=True)
    return rows, (pd.concat(preds) if preds and MODE == "primary" else pd.DataFrame()), sel_rows


def main():
    df = load()
    L.OUT.mkdir(exist_ok=True)
    av = pd.read_csv(L.OUT / "well_availability_qc.csv")
    jobs = []
    if MODE == "primary":
        for tf in PRIMARY:
            other = [f for f in PRIMARY if f != tf][0]
            wells = av[(av.FORMATION == tf) & (av.n_qc >= 500)]
            for c in sorted(wells.cluster.unique()):
                jobs.append((tf, "within", c))
                jobs.append((tf, other, c))
    else:
        summ = av[av.n_qc >= 500].groupby("FORMATION").cluster.nunique()
        for tf in summ[summ >= 6].index:
            wells = av[(av.FORMATION == tf) & (av.n_qc >= 500)]
            for c in sorted(wells.cluster.unique()):
                jobs.append((tf, "within", c))
                jobs.append((tf, "other_pooled", c))
    print(len(jobs), "folds", flush=True)
    out = Parallel(n_jobs=4, backend="loky")(delayed(one_fold)(df, *j) for j in jobs)
    rows, preds, sels = [], [], []
    for o in out:
        if len(o) == 2:
            continue
        r, p, s = o
        rows += r
        sels += s
        if len(p):
            preds.append(p)
    pd.DataFrame(rows).to_csv(L.OUT / f"metrics_{MODE}.csv", index=False)
    if sels:
        pd.DataFrame(sels).to_csv(L.OUT / f"selected_lambda_{MODE}.csv", index=False)
    if preds:
        pd.concat(preds).to_pickle(L.OUT / f"predictions_{MODE}.pkl")
    print("done", len(rows), "rows")


if __name__ == "__main__":
    main()
