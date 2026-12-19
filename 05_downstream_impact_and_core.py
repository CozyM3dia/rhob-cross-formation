"""Downstream impact (net reservoir, PHIT) and core as secondary external check, from primary predictions."""
import numpy as np
import pandas as pd

import rhob_lib as L

RHO_M, RHO_F = 2.65, 1.00
PHI_CUT, VSH_CUT = 0.10, 0.40
MODELS = ["ridge", "hgb", "rf", "mlp", "pi_a_sel"]

dev = pd.read_pickle(L.CACHE / "dev.pkl")
devq = dev[dev.qc]
pred = pd.read_pickle(L.OUT / "predictions_primary.pkl")
pred = pred[pred.model.isin(MODELS)]
gr = devq.set_index(["WELL", "DEPTH_MD", "FORMATION"])["GR"]
clu = devq.groupby("WELL").cluster.first()
pred["GR"] = gr.reindex(pd.MultiIndex.from_arrays([pred.WELL, pred.DEPTH_MD, pred.target_form])).to_numpy()
pred["cluster"] = pred.WELL.map(clu)


def flags(rho, g, p5, p95):
    phi = np.clip((RHO_M - rho) / (RHO_M - RHO_F), 0, 0.45)
    vsh = np.clip((g - p5) / (p95 - p5), 0, 1)
    return (phi >= PHI_CUT) & (vsh <= VSH_CUT), phi


rows = []
for (tf, src, w), g in pred.groupby(["target_form", "source", "WELL"]):
    c = g.cluster.iloc[0]
    train_src = devq[(devq.FORMATION == (tf if src == "within" else src)) & (devq.cluster != c)]
    p5, p95 = np.percentile(train_src.GR, [5, 95])
    step = float(np.median(np.diff(np.sort(g.DEPTH_MD.unique()))))
    ref = g[g.model == "ridge"].sort_values("DEPTH_MD")
    net_ref, phi_ref = flags(ref.rho_obs.to_numpy(), ref.GR.to_numpy(), p5, p95)
    for model, gm in g.groupby("model"):
        gm = gm.sort_values("DEPTH_MD")
        net, phi = flags(gm.rho_pred.to_numpy(), gm.GR.to_numpy(), p5, p95)
        tp = int((net & net_ref).sum())
        fp = int((net & ~net_ref).sum())
        fn = int((~net & net_ref).sum())
        rows.append({"target_form": tf, "source": src, "well": w, "model": model, "n": len(gm), "net_ref_m": net_ref.sum() * step, "net_pred_m": net.sum() * step, "delta_net_m": (net.sum() - net_ref.sum()) * step, "false_res_frac": fp / len(gm), "missed_res_frac": fn / len(gm), "f1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else np.nan, "phit_mae_pp": 100 * float(np.mean(np.abs(phi - phi_ref))), "phit_bias_pp": 100 * float(np.mean(phi - phi_ref))})
imp = pd.DataFrame(rows)
imp.to_csv(L.OUT / "net_reservoir_impact.csv", index=False)
imp["mode"] = np.where(imp.source == "within", "within", "cross")
s = imp.groupby(["mode", "model"]).agg(n_wells=("well", "nunique"), net_ref_m=("net_ref_m", "median"), delta_net_median_m=("delta_net_m", "median"), delta_net_abs_median_m=("delta_net_m", lambda x: np.median(np.abs(x))), false_res=("false_res_frac", "median"), missed_res=("missed_res_frac", "median"), f1=("f1", "median"), phit_mae_pp=("phit_mae_pp", "median")).round(3)
s.to_csv(L.OUT / "net_reservoir_summary.csv")
pd.set_option("display.width", 250)
print(s.to_string())

# Core as secondary external check, identifiable wells only
shift = pd.read_csv(L.OUT / "core_shift_per_well.csv")
shift = shift[shift.identifiable].set_index("well")
cores = pd.read_pickle(L.CACHE / "core_clean.pkl")
lg_all = devq.sort_values("DEPTH_MD")
crow = []
for (tf, src, w), g in pred[pred.source == "within"].groupby(["target_form", "source", "WELL"]):
    if w not in shift.index or w not in cores:
        continue
    s_star = shift.loc[w, "s_star_m"]
    c = cores[w]
    ref_ok = {}
    for model, gm in g.groupby("model"):
        gm = gm.sort_values("DEPTH_MD")
        d = gm.DEPTH_MD.to_numpy()
        tgt = c.md.to_numpy() + s_star
        pos = np.clip(np.searchsorted(d, tgt), 1, len(d) - 1)
        near = np.where(np.abs(d[pos - 1] - tgt) < np.abs(d[pos] - tgt), pos - 1, pos)
        ok = np.abs(d[near] - tgt) <= 0.2
        if ok.sum() < 30:
            continue
        rc, rg, phic = c.rho_core.to_numpy()[ok], c.rho_grain.to_numpy()[ok], c.phi.to_numpy()[ok]
        pr, obs = gm.rho_pred.to_numpy()[near][ok], gm.rho_obs.to_numpy()[near][ok]
        phi_pred = np.clip((rg - pr) / (rg - RHO_F), 0, 0.6)
        phi_obs = np.clip((rg - obs) / (rg - RHO_F), 0, 0.6)
        crow.append({"target_form": tf, "well": w, "s_star_m": s_star, "model": model, "n_core": int(ok.sum()), "mae_pred_vs_core_rho": float(np.mean(np.abs(pr - rc))), "mae_logobs_vs_core_rho": float(np.mean(np.abs(obs - rc))), "mae_pred_vs_logobs_rho": float(np.mean(np.abs(pr - obs))), "phi_mae_pred_vs_core_pp": 100 * float(np.mean(np.abs(phi_pred - phic))), "phi_mae_logobs_vs_core_pp": 100 * float(np.mean(np.abs(phi_obs - phic)))})
cdf = pd.DataFrame(crow)
cdf.to_csv(L.OUT / "core_external_check.csv", index=False)
if len(cdf):
    print()
    print(cdf.groupby("model")[["mae_pred_vs_core_rho", "mae_logobs_vs_core_rho", "mae_pred_vs_logobs_rho", "phi_mae_pred_vs_core_pp", "phi_mae_logobs_vs_core_pp"]].median().round(3).to_string())
    print("core wells:", cdf.well.nunique())
