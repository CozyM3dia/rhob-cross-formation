"""H7: adding k target-formation wells to a source-formation training set. Primary pair only."""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import rhob_lib as L
import rhob_models as M

PRIMARY = ["Sognefjord Fm.", "Statfjord Fm."]
KS = [0, 1, 2, 4, 8]
DRAWS = 3
MODELS = ["ridge", "hgb", "mlp"]


def run(df, tf, src, c, av):
    test_all = df[(df.FORMATION == tf) & (df.cluster == c)]
    wells = [w for w, g in test_all.groupby("WELL") if len(g) >= 500]
    if not wells:
        return []
    source = L.cap_rows(df[(df.FORMATION == src) & (df.cluster != c)])
    pool = av[(av.FORMATION == tf) & (av.cluster != c) & (av.n_qc >= 500)].WELL.unique()
    out = []
    for k in KS:
        for draw in range(1 if k == 0 else DRAWS):
            rng = np.random.default_rng(1000 * k + draw + c)
            if k > len(pool):
                continue
            pick = list(rng.choice(pool, k, replace=False)) if k else []
            add = L.cap_rows(df[(df.FORMATION == tf) & df.WELL.isin(pick)]) if k else df.iloc[:0]
            tr = pd.concat([source, add])
            fits = {m: (M.fit_mlp(tr, None, 0.0, seed=draw) if m == "mlp" else M.fit_classical(tr, m)) for m in MODELS}
            for w in wells:
                te = test_all[test_all.WELL == w].sort_values("DEPTH_MD")
                for m in MODELS:
                    mae = float(np.mean(np.abs(fits[m](te) - te[L.TARGET].to_numpy())))
                    out.append({"target_form": tf, "source": src, "cluster": int(c), "well": w, "k": k, "draw": draw, "model": m, "mae": mae})
    print("done", tf, src, c, flush=True)
    return out


def main():
    df = pd.read_pickle(L.CACHE / "dev.pkl")
    df = df[df.qc]
    av = pd.read_csv(L.OUT / "well_availability_qc.csv")
    jobs = []
    for tf in PRIMARY:
        src = [f for f in PRIMARY if f != tf][0]
        for c in sorted(av[(av.FORMATION == tf) & (av.n_qc >= 500)].cluster.unique()):
            jobs.append((tf, src, c))
    res = Parallel(n_jobs=4)(delayed(run)(df, tf, s, c, av) for tf, s, c in jobs)
    pd.DataFrame([r for chunk in res for r in chunk]).to_csv(L.OUT / "sample_efficiency.csv", index=False)


if __name__ == "__main__":
    main()
