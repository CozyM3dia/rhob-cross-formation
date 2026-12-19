"""Hypothesis tests from per-well metrics. Usage: 03_run_statistics.py primary|broad"""
import sys

import numpy as np
import pandas as pd
from scipy import stats

import rhob_lib as L

MODE = sys.argv[1]
DELTA = 0.005
RNG = np.random.default_rng(12345)
B = 2000

m = pd.read_csv(L.OUT / f"metrics_{MODE}.csv")
m["mode"] = np.where(m.source == "within", "within", "cross")
if MODE == "broad":
    m["model"] = m.model.replace({"pi_a_rm2.65_lam0.1": "pi_a_lam0.1", "pi_a_rm2.65_lam1": "pi_a_lam1", "pi_a_rm2.65_lam10": "pi_a_lam10"})
key = ["target_form", "cluster", "well"]


def wide(sub, value="mae"):
    return sub.pivot_table(index=key, columns="model", values=value)


def boot_ci(d, statfn=np.median):
    """Hierarchical bootstrap: resample (formation,cluster) groups, then wells inside."""
    g = d.reset_index()
    grp = {k: v for k, v in g.groupby(["target_form", "cluster"])["diff"]}
    keys = list(grp)
    out = np.empty(B)
    for i in range(B):
        pick = RNG.integers(0, len(keys), len(keys))
        vals = np.concatenate([RNG.choice(grp[keys[j]].to_numpy(), len(grp[keys[j]])) for j in pick])
        out[i] = statfn(vals)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def contrast(name, a, b, subset, kind="diff", note=""):
    """diff = a - b per target well within `subset` ('within'|'cross'). a,b model names."""
    s = m[m["mode"] == subset]
    w = wide(s)
    if a not in w or b not in w:
        return None
    d = (w[a] - w[b]).dropna().rename("diff").to_frame()
    if len(d) < 5:
        return None
    med = float(d["diff"].median())
    lo, hi = boot_ci(d)
    try:
        p2 = float(stats.wilcoxon(d["diff"]).pvalue)
        pg = float(stats.wilcoxon(d["diff"], alternative="greater").pvalue)
    except ValueError:
        p2 = pg = np.nan
    return {"contrast": name, "subset": subset, "a": a, "b": b, "n_wells": len(d), "median_diff_g_cm3": med, "ci_lo": lo, "ci_hi": hi, "wilcoxon_p_two": p2, "wilcoxon_p_a_greater": pg, "share_a_worse": float((d["diff"] > 0).mean()), "within_delta": bool(lo > -DELTA and hi < DELTA), "note": note}


rows = []
models_all = ["ridge", "hgb", "rf", "mlp"]
# H1: cross worse than within, per model
for mod in models_all:
    w = wide(m)
    sub = m[m.model == mod].pivot_table(index=key, columns="mode", values="mae").dropna()
    if len(sub) >= 5:
        d = (sub["cross"] - sub["within"]).rename("diff").to_frame()
        lo, hi = boot_ci(d)
        rows.append({"contrast": "H1 cross-within", "subset": "paired", "a": mod, "b": "within", "n_wells": len(d), "median_diff_g_cm3": float(d["diff"].median()), "ci_lo": lo, "ci_hi": hi, "wilcoxon_p_two": float(stats.wilcoxon(d["diff"]).pvalue), "wilcoxon_p_a_greater": float(stats.wilcoxon(d["diff"], alternative="greater").pvalue), "share_a_worse": float((d["diff"] > 0).mean()), "within_delta": False, "note": "cross - within MAE"})
# H2: nonlinear vs ridge, within
for mod in ["hgb", "rf", "mlp"]:
    for sub in ("within", "cross"):
        r = contrast(f"H2 {mod}-ridge", mod, "ridge", sub)
        if r:
            rows.append(r)
# H3/H4: physics prior vs MLP
if MODE == "primary":
    for a in ["pi_a_sel", "pi_b_sel"]:
        for sub in ("within", "cross"):
            r = contrast(f"{'H3' if sub == 'within' else 'H4'} {a}-mlp", a, "mlp", sub)
            if r:
                rows.append(r)
    for rm in (2.55, 2.65, 2.75, 2.85):
        for lam in (0.1, 1, 10):
            for sub in ("within", "cross"):
                r = contrast(f"H5 pi_a rm{rm} lam{lam} - mlp", f"pi_a_rm{rm:g}_lam{lam:g}", "mlp", sub)
                if r:
                    rows.append(r)
    for lam in (0.1, 1, 10):
        for sub in ("within", "cross"):
            r = contrast(f"pi_b lam{lam} - mlp", f"pi_b_lam{lam:g}", "mlp", sub)
            if r:
                rows.append(r)
else:
    for lam in ("0.1", "1", "10"):
        for sub in ("within", "cross"):
            r = contrast(f"{'H3' if sub == 'within' else 'H4'}/H5 pi_a lam{lam} - mlp (rho_m 2.65)", f"pi_a_lam{lam}", "mlp", sub)
            if r:
                rows.append(r)
res = pd.DataFrame(rows)
# Holm over the main registered p-values (two-sided Wilcoxon of H1-H4 rows)
main = res[res.contrast.str.match(r"^(H1|H3|H4)")].copy()
if len(main):
    order = main.wilcoxon_p_two.rank(method="first").astype(int)
    k = len(main)
    sorted_p = main.wilcoxon_p_two.sort_values()
    holm = {}
    run = 0.0
    for i, (idx, p) in enumerate(sorted_p.items()):
        run = max(run, min(1.0, (k - i) * p))
        holm[idx] = run
    res.loc[main.index, "holm_p"] = pd.Series(holm)
res.to_csv(L.OUT / f"hypotheses_{MODE}.csv", index=False)

# H6: input-only shift score vs degradation
sa = m[m["mode"] == "cross"].groupby(key).shift_auc.first().rename("auc_cross")
sw = m[m["mode"] == "within"].groupby(key).shift_auc.first().rename("auc_within")
h6 = []
for mod in models_all:
    p = m[m.model == mod].pivot_table(index=key, columns="mode", values="mae").dropna()
    dd = (p["cross"] - p["within"]).rename("degr")
    j = pd.concat([dd, sa, sw], axis=1).dropna()
    if len(j) < 8:
        continue
    for col in ("auc_cross", "auc_within"):
        r, pv = stats.spearmanr(j[col], j["degr"])
        # bootstrap over cluster groups
        jj = j.reset_index()
        gk = {k: v for k, v in jj.groupby(["target_form", "cluster"])}
        keys = list(gk)
        bs = []
        for _ in range(500):
            pick = RNG.integers(0, len(keys), len(keys))
            part = pd.concat([gk[keys[x]] for x in pick])
            if part[col].nunique() > 2:
                bs.append(stats.spearmanr(part[col], part["degr"])[0])
        h6.append({"model": mod, "score": col, "n": len(j), "spearman": float(r), "p": float(pv), "ci_lo": float(np.nanpercentile(bs, 2.5)), "ci_hi": float(np.nanpercentile(bs, 97.5))})
pd.DataFrame(h6).to_csv(L.OUT / f"h6_shift_{MODE}.csv", index=False)

# Summary tables
summ = m.groupby(["mode", "model"]).mae.agg(["mean", "median", "std", "count"]).round(4)
summ.to_csv(L.OUT / f"summary_mae_{MODE}.csv")
print(summ.to_string())
print()
pd.set_option("display.width", 250)
print(res[["contrast", "subset", "n_wells", "median_diff_g_cm3", "ci_lo", "ci_hi", "wilcoxon_p_two", "holm_p" if "holm_p" in res else "wilcoxon_p_two", "within_delta"]].round(4).to_string())
print()
print(pd.DataFrame(h6).round(3).to_string())
