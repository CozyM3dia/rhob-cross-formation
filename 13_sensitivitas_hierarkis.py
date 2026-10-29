"""Sensitivitas post hoc: CI H1 konfirmasi dengan bootstrap hierarkis (gugus spasial lalu unit).

Bukan bagian protokol beku. Skrip ini tidak menjalankan ulang model: hanya membaca
hasil/metrik_konfirmatori.csv dan koordinat sumur uji dari data_cache/. Skema bootstrap
mengikuti 03_statistik.py (boot_ci): gugus (formasi, klaster spasial) diambil ulang,
lalu nilai di dalam gugus diambil ulang. B dan seed sama dengan 03 (2000, 12345).
Pembanding: CI 07_konfirmatori.py (resampling unit datar, seed 99), dibaca dari hipotesis_konfirmatori.txt.
"""
import re

import numpy as np
import pandas as pd

import j2lib as L

B = 2000
RNG = np.random.default_rng(12345)
H = L.OUT

mk = pd.read_csv(H / "metrik_konfirmatori.csv")
key = ["set", "well", "form"]

# Koordinat sumur uji: pakai set uji yang sama dengan 07 (QC, tanpa nama yang tumpang tindih dengan dev).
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
assert not missing, f"sumur tanpa koordinat: {missing}"
print(f"sumur uji {len(used)}, klaster spasial {len(set(cl.values()))} (ambang {L.CLUSTER_KM} km)")


def boot_ci(d):
    """Sama dengan 03_statistik.boot_ci: resample (formasi, klaster) lalu nilai di dalamnya."""
    grp = {k: v for k, v in d.groupby(["form", "cluster"])["diff"]}
    keys = list(grp)
    out = np.empty(B)
    for i in range(B):
        pick = RNG.integers(0, len(keys), len(keys))
        vals = np.concatenate([RNG.choice(grp[keys[j]].to_numpy(), len(grp[keys[j]])) for j in pick])
        out[i] = np.median(vals)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


# Batas 07 (datar, per unit) untuk pembanding.
pat = re.compile(r"H1 (\w+): n=(\d+) median\(cross-within\)=(-?[\d.]+) CI\[(-?[\d.]+),(-?[\d.]+)\]")
flat = {}
for line in open(H / "hipotesis_konfirmatori.txt", encoding="utf-8"):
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
out.to_csv(H / "sensitivitas_hierarkis_konfirmatori.csv", index=False)
print(out.to_string(index=False))
