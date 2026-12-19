"""Post hoc sensitivity: confirmation H1 CIs with hierarchical bootstrap (spatial cluster then unit).

Not part of the frozen protocol. Reads only results/metrics_confirmation.csv and test-well
coordinates from data_cache/ without rerunning models. The bootstrap matches 03_run_statistics.py
(boot_ci): resample (formation, spatial cluster) groups, then resample values within each
group (B=2000, seed=12345). Reference comparison: unit-level CI from 07_confirmatory_run.py
(seed=99), read from hypotheses_confirmation.txt.
"""
import re

import numpy as np
import pandas as pd

import rhob_lib as L

B = 2000
RNG = np.random.default_rng(12345)
H = L.OUT

mk = pd.read_csv(H / "metrics_confirmation.csv")
key = ["set", "well", "form"]

# Test-well coordinates: same test set as script 07 (QC-passing, no well-name overlap with dev).
dev = pd.read_pickle(L.CACHE / "dev.pkl")
dev_wells = set(dev[dev.qc].WELL)
tests = []
for name in ("leaderboard", "hidden"):
    t = pd.read_pickle(L.CACHE / f"{name}.pkl")
    tests.append(t[t.qc].assign(set=name))
tests = pd.concat(tests)
tests = tests[~tests.WELL.isin(dev_wells)]
used = set(mk.well)
cl = L.spatial_clusters(tests[tests.WELL.isin(used)])
missing = used - set(cl)
assert not missing, f"wells missing coordinates: {missing}"
print(f"test wells {len(used)}, spatial clusters {len(set(cl.values()))} (threshold {L.CLUSTER_KM} km)")


def boot_ci(d):
    """Matches 03_run_statistics.boot_ci: resample (formation, cluster) groups then values inside."""
    grp = {k: v for k, v in d.groupby(["form", "cluster"])["diff"]}
    keys = list(grp)
    out = np.empty(B)
    for i in range(B):
        pick = RNG.integers(0, len(keys), len(keys))
        vals = np.concatenate([RNG.choice(grp[keys[j]].to_numpy(), len(grp[keys[j]])) for j in pick])
        out[i] = np.median(vals)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


# Script 07 bounds (flat, per unit) for comparison.
pat = re.compile(r"H1 (\w+): n=(\d+) median\(cross-within\)=(-?[\d.]+) CI\[(-?[\d.]+),(-?[\d.]+)\]")
flat = {}
for line in open(H / "hypotheses_confirmation.txt", encoding="utf-8"):
    m = pat.match(line)
    if m:
        flat[m.group(1)] = (float(m.group(3)), float(m.group(4)), float(m.group(5)))

rows = []
for model in ("ridge", "hgb", "rf", "mlp"):
    p = mk[mk.model == model].pivot_table(index=key, columns="source", values="mae").dropna()
    d = pd.DataFrame({"diff": (p["other_pooled"] - p["within"]).to_numpy()}, index=p.index).reset_index()
    d["cluster"] = d.well.map(cl)
    assert d.cluster.notna().all()
    med = float(d["diff"].median())
    lo, hi = boot_ci(d)
    fmed, flo, fhi = flat[model]
    assert abs(fmed - med) < 5e-5, (model, fmed, med)
    rows.append({"model": model, "n_units": len(d), "n_wells": d.well.nunique(),
                 "n_clusters": d.cluster.nunique(), "median": round(med, 4),
                 "ci07_lo": round(flo, 4), "ci07_hi": round(fhi, 4),
                 "ci_hier_lo": round(lo, 4), "ci_hier_hi": round(hi, 4)})

out = pd.DataFrame(rows)
out.to_csv(H / "hierarchical_ci_confirmation.csv", index=False)
print(out.to_string(index=False))
