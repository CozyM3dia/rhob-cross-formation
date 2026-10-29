"""Gambar naskah Jurnal 2 (F1-F10).

Hanya membaca keluaran yang sudah ada di hasil/ dan pickle di data_cache/. Tidak menjalankan ulang
eksperimen, model, atau uji statistik. Keluaran: hasil/gambar_naskah/F*.png (300 dpi) dan F*.pdf,
serta ringkasan_gambar.json (jumlah n dan angka yang dicetak di keterangan).

Label bahasa Inggris, palet Okabe-Ito. Status tiap gambar (terdaftar/eksploratif) ditulis di keterangan.
"""
import json
import os
import re

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
H = os.path.join(BASE, "hasil")
DC = os.path.join(BASE, "data_cache")
OUT = os.path.join(H, "gambar_naskah")
os.makedirs(OUT, exist_ok=True)

OI = {
    "black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
    "yellow": "#F0E442", "blue": "#0072B2", "vermil": "#D55E00", "purple": "#CC79A7", "grey": "#8C8C8C",
}
C_WITHIN = OI["blue"]
C_CROSS = OI["vermil"]
MODELS = [("gardner", "Gardner"), ("ridge", "Ridge"), ("hgb", "HGB"), ("rf", "RF"), ("mlp", "MLP")]
MNAME = dict(MODELS)
FORMS = ["Sognefjord Fm.", "Statfjord Fm."]
SEED = 1

plt.rcParams.update({
    "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "savefig.dpi": 300,
})

RINGKASAN = {}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300)
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    plt.close(fig)


def box(ax, data, pos, color, width=0.32):
    data = np.asarray(data, dtype=float)
    if data.size == 0:
        return
    ax.boxplot([data], positions=[pos], widths=width, patch_artist=True, showfliers=False,
               boxprops=dict(facecolor=color, alpha=0.3, edgecolor=color),
               medianprops=dict(color="black", lw=1),
               whiskerprops=dict(color=color), capprops=dict(color=color))
    rng = np.random.default_rng(SEED)
    jit = rng.uniform(-0.09, 0.09, data.size)
    ax.scatter(pos + jit, data, s=4, color=color, alpha=0.7, linewidths=0)


# ---------- data ----------
mp = pd.read_csv(f"{H}/metrik_primer.csv")
mp["cross"] = mp["source"] != "within"
hp = pd.read_csv(f"{H}/hipotesis_primer.csv")
hl = pd.read_csv(f"{H}/hipotesis_luas.csv")
mk = pd.read_csv(f"{H}/metrik_konfirmatori.csv")
h6 = pd.read_csv(f"{H}/h6_shift_primer.csv")
se = pd.read_csv(f"{H}/sample_efficiency.csv")
kan = pd.read_csv(f"{H}/metrik_kansas.csv")
dn = pd.read_csv(f"{H}/dampak_net_reservoir.csv")
cs = pd.read_csv(f"{H}/core_shift_per_sumur.csv")
ec = pd.read_csv(f"{H}/eksploratif_conformal.csv")
ket = pd.read_csv(f"{H}/ketersediaan_sumur_qc.csv")

units = mp[["target_form", "well"]].drop_duplicates()
assert len(units) == 35, len(units)
RINGKASAN["primer_units"] = len(units)
RINGKASAN["primer_wells"] = int(mp["well"].nunique())
RINGKASAN["primer_units_per_form"] = units["target_form"].value_counts().to_dict()


def paired_mae(model):
    d = mp[mp["model"] == model]
    w = d.loc[~d["cross"]].set_index(["target_form", "well"])["mae"]
    c = d.loc[d["cross"]].set_index(["target_form", "well"])["mae"]
    assert w.index.is_unique and c.index.is_unique
    idx = w.index.intersection(c.index)
    assert len(idx) == 35, (model, len(idx))
    return w.loc[idx], c.loc[idx]


# ---------- F1: peta sumur + skema split ----------
def fig_f1():
    dev = pd.read_pickle(f"{DC}/dev.pkl")[["WELL", "X_LOC", "Y_LOC"]].drop_duplicates("WELL")
    lb = pd.read_pickle(f"{DC}/leaderboard.pkl")[["WELL", "X_LOC", "Y_LOC"]].drop_duplicates("WELL")
    hd = pd.read_pickle(f"{DC}/hidden.pkl")[["WELL", "X_LOC", "Y_LOC"]].drop_duplicates("WELL")
    test = pd.concat([lb, hd]).drop_duplicates("WELL")
    RINGKASAN["f1_force_train_wells"] = int(len(dev))
    RINGKASAN["f1_test_wells_lb_hidden"] = int(len(test))
    # 25/11-24 ada di leaderboard/hidden tetapi tidak punya unit yang lolos 07_konfirmatori
    test = test[test["WELL"].isin(mk["well"].unique())]
    RINGKASAN["f1_test_wells_used_konf"] = int(len(test))
    prim = ket.merge(units, left_on=["FORMATION", "WELL"], right_on=["target_form", "well"])
    assert len(prim) == 35, len(prim)

    fig = plt.figure(figsize=(7.2, 4.2), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.25])
    ax = fig.add_subplot(gs[0, 0])
    ax.scatter(dev.X_LOC / 1e3, dev.Y_LOC / 1e3, s=5, color=OI["grey"], alpha=0.45, linewidths=0)
    ax.scatter(test.X_LOC / 1e3, test.Y_LOC / 1e3, s=18, marker="x", color="black", linewidths=0.9)
    for f, col in [("Sognefjord Fm.", C_CROSS), ("Statfjord Fm.", C_WITHIN)]:
        s = prim[prim["FORMATION"] == f]
        ax.scatter(s.x / 1e3, s.y / 1e3, s=22, color=col, edgecolor="black", linewidths=0.4, zorder=3)
    ax.set_aspect("equal")
    ax.set_xlabel("Easting (km)")
    ax.set_ylabel("Northing (km)")
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    sx, sy = x0 + 0.13 * (x1 - x0), y0 + 0.06 * (y1 - y0)
    ax.plot([sx, sx + 20], [sy, sy], color="black", lw=2)
    ax.text(sx + 10, sy + 0.012 * (y1 - y0), "20 km", ha="center", va="bottom", fontsize=6.5)
    handles = [
        Line2D([], [], marker="o", ls="", color=OI["grey"], label=f"FORCE training pool ({len(dev)})"),
        Line2D([], [], marker="x", ls="", color="black", label=f"Confirmation test wells ({len(test)})"),
        Line2D([], [], marker="o", ls="", mfc=C_CROSS, mec="black", label="Primary: Sognefjord (n=12)"),
        Line2D([], [], marker="o", ls="", mfc=C_WITHIN, mec="black", label="Primary: Statfjord (n=23)"),
    ]
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.04, 0.5), ncol=1, frameon=False)
    ax.set_title("(a) Well locations and primary targets")

    # (b) skema split: sketch, not to scale
    axb = fig.add_subplot(gs[0, 1])
    rng = np.random.default_rng(SEED)
    axb.add_patch(Circle((0, 0), 1.0, fill=False, ls="--", lw=0.9, color="black"))
    inside = rng.uniform(-1, 1, (80, 2))
    inside = inside[np.hypot(inside[:, 0], inside[:, 1]) < 0.95][:14]
    outside = rng.uniform(-3, 3, (200, 2))
    outside = outside[np.hypot(outside[:, 0], outside[:, 1]) > 1.2]
    same, other = outside[:45], outside[45:110]
    axb.scatter(inside[:, 0], inside[:, 1], marker="x", s=14, color="black", linewidths=0.8)
    axb.scatter(same[:, 0], same[:, 1], s=8, color=C_WITHIN, linewidths=0)
    axb.scatter(other[:, 0], other[:, 1], s=8, color=C_CROSS, linewidths=0)
    axb.scatter([0], [0], marker="*", s=90, color="black", zorder=4)
    axb.set_xlim(-3.1, 3.1)
    axb.set_ylim(-3.1, 3.1)
    axb.set_xticks([])
    axb.set_yticks([])
    axb.spines[:].set_visible(False)
    handles_b = [
        Line2D([], [], marker="*", ls="", color="black", ms=7, label="Test well h"),
        Line2D([], [], marker="x", ls="", color="black", label="Removed: inside 20 km cluster"),
        Line2D([], [], marker="o", ls="", color=C_WITHIN, label="Within: same formation, outside"),
        Line2D([], [], marker="o", ls="", color=C_CROSS, label="Cross: other formation, outside"),
    ]
    axb.legend(handles=handles_b, loc="lower center", bbox_to_anchor=(0.5, -0.22), frameon=False, ncol=1)
    axb.set_title("(b) Split scheme (sketch, not to scale)")
    save(fig, "F1_peta_split")


# ---------- F2: MAE within vs cross, per model and formation ----------
def fig_f2():
    fig = plt.figure(figsize=(7.2, 3.2), layout="constrained")
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.9])
    for j, f in enumerate(FORMS):
        ax = fig.add_subplot(gs[0, j])
        for i, (m, _) in enumerate(MODELS):
            d = mp[(mp["target_form"] == f) & (mp["model"] == m)]
            box(ax, d.loc[~d["cross"], "mae"], i - 0.19, C_WITHIN)
            box(ax, d.loc[d["cross"], "mae"], i + 0.19, C_CROSS)
        ax.set_xticks(range(len(MODELS)), [lab for _, lab in MODELS], rotation=30, ha="right")
        ax.set_ylim(0, None)
        n = int((units["target_form"] == f).sum())
        title = f + (" (exploratory: 5 clusters)" if f.startswith("Sognefjord") else "")
        ax.set_title(f"({'ab'[j]}) {title}\nn = {n} wells, test-well MAE")
        if j == 0:
            ax.set_ylabel("MAE per test well (g/cm³)")
    ax = fig.add_subplot(gs[0, 2])
    for i, (m, _) in enumerate(MODELS):
        w, c = paired_mae(m)
        dlt = (c - w).to_numpy()
        box(ax, dlt, i, OI["grey"])
        RINGKASAN[f"f2_median_diff_{m}"] = round(float(np.median(dlt)), 4)
    ax.axhline(0, color="black", lw=0.6, ls=":")
    ax.set_xticks(range(len(MODELS)), [lab for _, lab in MODELS], rotation=30, ha="right")
    ax.set_ylabel("Δ MAE, cross − within (g/cm³)")
    ax.set_title("(c) Paired difference per unit\nn = 35 units (31 wells)")
    handles = [Patch(facecolor=C_WITHIN, alpha=0.4, label="Within formation"),
               Patch(facecolor=C_CROSS, alpha=0.4, label="Cross formation")]
    fig.legend(handles=handles, loc="outside upper right", frameon=False, ncol=2)
    save(fig, "F2_mae_dalam_lintas")


# ---------- F3: forest plot H1 (3 evidence sets) ----------
def h1_primer_or_luas(df):
    r = df[(df["contrast"] == "H1 cross-within") & (df["subset"] == "paired")]
    out = []
    for m in ["ridge", "hgb", "rf", "mlp"]:
        row = r[r["a"] == m].iloc[0]
        out.append((m, float(row.median_diff_g_cm3), float(row.ci_lo), float(row.ci_hi)))
    return out


def konf_h1(model):
    # Nilai diambil dari keluaran 07_konfirmatori.py (dibaca, tidak dihitung ulang).
    pat = re.compile(rf"H1 {model}: n=(\d+) median\(cross-within\)=(-?[\d.]+) CI\[(-?[\d.]+),(-?[\d.]+)\]")
    for line in open(os.path.join(H, "hipotesis_konfirmatori.txt"), encoding="utf-8"):
        m = pat.match(line)
        if m:
            assert int(m.group(1)) == 71, (model, m.group(1))
            return float(m.group(2)), float(m.group(3)), float(m.group(4))
    raise ValueError(f"H1 {model} tidak ditemukan di hipotesis_konfirmatori.txt")


def fig_f3():
    primer = h1_primer_or_luas(hp)
    broad = h1_primer_or_luas(hl)
    konf = []
    for m in ["ridge", "hgb", "rf", "mlp"]:
        med, lo, hi = konf_h1(m)
        konf.append((m, med, lo, hi))
        RINGKASAN[f"f3_konf_{m}"] = [round(med, 4), round(lo, 4), round(hi, 4)]
    fig, axes = plt.subplots(3, 1, figsize=(3.5, 4.9), sharex=True, layout="constrained")
    panels = [
        ("Primary: 35 units, registered (Sognefjord exploratory)", primer, OI["blue"]),
        ("Broad: 281 units, registered replication", broad, OI["sky"]),
        ("Confirmation: 71 units, 19 wells, 07 output (registered)", konf, OI["vermil"]),
    ]
    for ax, (title, rows, col) in zip(axes, panels):
        y = np.arange(len(rows))[::-1]
        for yy, (m, med, lo, hi) in zip(y, rows):
            ax.errorbar(med, yy, xerr=[[med - lo], [hi - med]], fmt="o", color=col, ms=3.5, capsize=2, lw=1)
        ax.axvline(0, color="black", lw=0.6, ls=":")
        ax.set_yticks(y, [MNAME[m] for m, *_ in rows])
        ax.set_title(title, fontsize=6.5, loc="left")
    axes[-1].set_xlabel("Median Δ MAE, cross − within (g/cm³), 95% CI")
    save(fig, "F3_forest_H1")


# ---------- F4: prior fisika ----------
def fig_f4():
    lams = ["0.1", "1", "10"]

    def p_row(sub, lam):
        r = hp[(hp["a"] == f"pi_a_rm2.65_lam{lam}") & (hp["b"] == "mlp") & (hp["subset"] == sub)]
        assert len(r) == 1, (sub, lam, len(r))
        return r.iloc[0]

    def l_row(sub, lam):
        r = hl[(hl["a"] == f"pi_a_lam{lam}") & (hl["b"] == "mlp") & (hl["subset"] == sub)]
        assert len(r) == 1, (sub, lam, len(r))
        return r.iloc[0]

    fig = plt.figure(figsize=(7.2, 3.1), layout="constrained")
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1, 1])
    ax = fig.add_subplot(gs[0, 0])
    series = [
        ("Primary, within", p_row, "within", OI["blue"], "o", -0.08),
        ("Primary, cross", p_row, "cross", OI["vermil"], "o", 0.08),
        ("Broad, within", l_row, "within", OI["sky"], "s", -0.08),
        ("Broad, cross", l_row, "cross", OI["orange"], "s", 0.08),
    ]
    xs = np.arange(len(lams))
    for lab, fn, sub, col, mk_, off in series:
        rows = [fn(sub, lam) for lam in lams]
        med = [r.median_diff_g_cm3 for r in rows]
        err = [[r.median_diff_g_cm3 - r.ci_lo for r in rows], [r.ci_hi - r.median_diff_g_cm3 for r in rows]]
        ax.errorbar(xs + off, med, yerr=err, fmt=mk_ + "-", color=col, ms=3.5, lw=1, capsize=2, label=lab)
        RINGKASAN[f"f4_{lab.replace(', ', '_').replace(' ', '_').lower()}"] = [round(v, 4) for v in med]
    ax.axhline(0.005, color="black", lw=0.6, ls=":")
    ax.text(1.5, 0.0058, "δ = 0.005", ha="center", va="bottom", fontsize=6)
    ax.set_xticks(xs, [f"λ = {l}" for l in lams])
    ax.set_ylabel("Δ MAE vs MLP λ=0 (g/cm³)")
    ax.set_title("(a) PI-A with ρm = 2.65 vs MLP")
    ax.legend(frameon=False, loc="upper left")

    rms = ["2.55", "2.65", "2.75", "2.85"]
    grids = {}
    for sub in ["within", "cross"]:
        M = np.array([[hp[(hp["a"] == f"pi_a_rm{rm}_lam{l}") & (hp["b"] == "mlp") & (hp["subset"] == sub)]
                       .median_diff_g_cm3.item() for l in lams] for rm in rms])
        grids[sub] = M
    vmin = min(g.min() for g in grids.values())
    vmax = max(g.max() for g in grids.values())
    for j, (sub, title) in enumerate([("within", "(b) Within formation"), ("cross", "(c) Cross formation")]):
        axh = fig.add_subplot(gs[0, j + 1])
        im = axh.imshow(grids[sub], cmap="cividis", vmin=vmin, vmax=vmax, aspect="auto")
        for i in range(len(rms)):
            for k in range(len(lams)):
                v = grids[sub][i, k]
                axh.text(k, i, f"{v:.3f}", ha="center", va="center", fontsize=6.5,
                         color="black" if v > (vmin + vmax) / 2 else "white")
        axh.set_xticks(range(len(lams)), [f"λ = {l}" for l in lams])
        axh.set_yticks(range(len(rms)), [f"ρm = {r}" + (" (true)" if r == "2.65" else "") for r in rms])
        axh.set_title(title + "\nΔ MAE vs MLP (g/cm³)")
        axh.spines[:].set_visible(False)
        RINGKASAN[f"f4_heat_{sub}"] = np.round(grids[sub], 4).tolist()
    fig.colorbar(im, ax=axh, fraction=0.046, pad=0.03, label="Δ MAE vs MLP (g/cm³)")
    save(fig, "F4_prior_fisika")


# ---------- F5: shift diagnostic ----------
def fig_f5():
    cols = [(m, lab) for m, lab in MODELS if m in ["ridge", "hgb", "rf", "mlp"]]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.5), sharey=True, layout="constrained")
    for ax, (m, lab) in zip(axes, cols):
        d = mp[mp["model"] == m]
        w = d[~d["cross"]].set_index(["target_form", "well"])["mae"]
        c = d[d["cross"]].set_index(["target_form", "well"])
        idx = w.index.intersection(c.index)
        delta = c.loc[idx, "mae"] - w.loc[idx]
        x = c.loc[idx, "shift_auc"]
        chk = float(x.corr(delta, method="spearman"))
        row = h6[(h6["model"] == m) & (h6["score"] == "auc_cross")].iloc[0]
        RINGKASAN[f"f5_{m}"] = {"spearman_csv": round(float(row.spearman), 3), "ci": [round(float(row.ci_lo), 3), round(float(row.ci_hi), 3)],
                                "spearman_recalc": round(chk, 3), "n": int(row.n)}
        forms = idx.get_level_values(0)
        for f, col, mkr in [("Sognefjord Fm.", OI["vermil"], "o"), ("Statfjord Fm.", OI["blue"], "s")]:
            sel = forms == f
            ax.scatter(x.to_numpy()[sel], delta.to_numpy()[sel], s=10, color=col, marker=mkr, linewidths=0, alpha=0.85)
        ax.axhline(0, color="black", lw=0.6, ls=":")
        ax.text(0.03, 0.97, f"ρ = {row.spearman:.3f}\n95% CI [{row.ci_lo:.2f}, {row.ci_hi:.2f}]\nn = {int(row.n)}",
                transform=ax.transAxes, va="top", fontsize=6.5)
        ax.set_title(lab)
        ax.set_xlabel("Domain AUC, input only")
    axes[0].set_ylabel("Δ MAE, cross − within (g/cm³)")
    handles = [Line2D([], [], marker="o", ls="", color=OI["vermil"], label="Sognefjord (exploratory)"),
               Line2D([], [], marker="s", ls="", color=OI["blue"], label="Statfjord")]
    fig.legend(handles=handles, loc="outside upper right", frameon=False, ncol=2)
    save(fig, "F5_diagnostik_shift")


# ---------- F6: sample efficiency ----------
def fig_f6():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True, layout="constrained")
    ks = [0, 1, 2, 4, 8]
    style = [("ridge", OI["orange"]), ("hgb", OI["green"]), ("mlp", OI["purple"])]
    for ax, f in zip(axes, FORMS):
        for m, col in style:
            s = se[(se["target_form"] == f) & (se["model"] == m)]
            wm = s.groupby(["well", "k"])["mae"].mean().reset_index()
            g = wm.groupby("k")["mae"].agg(["mean", "std", "count"])
            g["se"] = g["std"] / np.sqrt(g["count"])
            ax.errorbar(g.index, g["mean"], yerr=g["se"], marker="o", ms=3, lw=1, color=col, capsize=2,
                        label=MNAME[m])
            ref = mp[(mp["target_form"] == f) & (mp["model"] == m) & (~mp["cross"])]["mae"].mean()
            ax.axhline(ref, color=col, ls="--", lw=0.7)
            cross0 = g.loc[0, "mean"]
            gap50 = [k for k in ks[1:] if g.loc[k, "mean"] <= cross0 - 0.5 * (cross0 - ref)]
            RINGKASAN[f"f6_{f.split()[0].lower()}_{m}"] = {
                "k0_cross_mean": round(float(cross0), 4), "within_ref": round(float(ref), 4),
                "n_per_k": {int(k): int(g.loc[k, "count"]) for k in g.index},
                "first_k_gap50_closed": int(gap50[0]) if gap50 else None,
            }
        ax.set_xticks(ks)
        ax.set_xlabel("Target wells added to training (k)")
        ax.set_title(f + (" (exploratory: 5 clusters)" if f.startswith("Sognefjord") else ""))
    axes[0].set_ylabel("MAE, mean ± SE (g/cm³)")
    axes[0].set_ylim(0, None)
    handles = [Line2D([], [], color="black", lw=0.8, ls="--",
                      label="Within-formation mean, same model (dashed)")]
    axes[0].legend(handles=axes[0].get_legend_handles_labels()[0] + handles, frameon=False, loc="upper right")
    save(fig, "F6_sample_efficiency")


# ---------- F7: Kansas ----------
def fig_f7():
    order = ["median", "gardner", "ridge", "hgb", "rf", "mlp"]
    labs = ["Median", "Gardner", "Ridge", "HGB", "RF", "MLP"]
    fig, ax = plt.subplots(figsize=(3.5, 2.9), layout="constrained")
    xs = np.arange(len(order))
    for off, mode, col, lab in [(-0.19, "cross_basin", OI["vermil"], "Cross-basin (FORCE to KGS)"),
                                (0.19, "within_kansas_5fold", OI["blue"], "Within Kansas, 5-fold")]:
        g = kan[kan["mode"] == mode].groupby("model")["mae"].agg(["mean", "std", "count"])
        g = g.loc[order]
        se_ = g["std"] / np.sqrt(g["count"])
        ax.bar(xs + off, g["mean"], width=0.36, color=col, alpha=0.75, label=lab, yerr=se_, capsize=2,
               error_kw=dict(lw=0.8))
        RINGKASAN[f"f7_{mode}_n"] = int(g["count"].iloc[0])
        RINGKASAN[f"f7_{mode}_means"] = {k: round(float(v), 4) for k, v in g["mean"].items()}
    ax.set_xticks(xs, labs, rotation=0)
    ax.set_ylabel("MAE RHOB (g/cm³), mean ± SE")
    ax.legend(frameon=False, loc="upper right", fontsize=6)
    ax.set_title(f"Kansas KGS, n = {RINGKASAN['f7_cross_basin_n']} wells (descriptive)")
    fig.text(0.5, -0.03, "Units and neutron/matrix not harmonised; within-Kansas split not spatial.",
             ha="center", fontsize=6)
    save(fig, "F7_kansas")


# ---------- F8: dampak net reservoir ----------
def fig_f8():
    mods = [("ridge", "Ridge"), ("hgb", "HGB"), ("rf", "RF"), ("mlp", "MLP"), ("pi_a_sel", "PI-A")]
    dz = dn.copy()
    dz["absd"] = dz["delta_net_m"].abs()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), layout="constrained")
    for ax, colname, ylab, ttl in [
        (axes[0], "absd", "|Δ net thickness| (m)", "(a) Net reservoir thickness"),
        (axes[1], "phit_mae_pp", "PHIT MAE (percentage points)", "(b) PHIT error"),
    ]:
        for i, (m, _) in enumerate(mods):
            d = dz[dz["model"] == m]
            box(ax, d.loc[d["source"] == "within", colname], i - 0.19, C_WITHIN)
            box(ax, d.loc[d["source"] != "within", colname], i + 0.19, C_CROSS)
        ax.set_xticks(range(len(mods)), [lab for _, lab in mods])
        ax.set_ylabel(ylab)
        ax.set_title(ttl)
        ax.set_ylim(0, None)
    handles = [Patch(facecolor=C_WITHIN, alpha=0.4, label="Within formation"),
               Patch(facecolor=C_CROSS, alpha=0.4, label="Cross formation")]
    axes[0].legend(handles=handles, frameon=False, loc="upper left")
    RINGKASAN["f8_n_units"] = int(dz[["target_form", "well"]].drop_duplicates().shape[0])
    RINGKASAN["f8_median_absd_ridge"] = {
        "within": round(float(dz[(dz.model == "ridge") & (dz.source == "within")].absd.median()), 2),
        "cross": round(float(dz[(dz.model == "ridge") & (dz.source != "within")].absd.median()), 2)}
    save(fig, "F8_dampak_net_reservoir")


# ---------- F9: core shift ----------
def fig_f9():
    ident = cs[cs["identifiable"]].sort_values("s_star_m").reset_index(drop=True)
    RINGKASAN["f9_n_identifiable"] = int(len(ident))
    RINGKASAN["f9_n_total"] = int(len(cs))
    fig, ax = plt.subplots(figsize=(7.2, 2.8), layout="constrained")
    xs = np.arange(len(ident))
    err = [ident["s_star_m"] - ident["s_ci_lo"], ident["s_ci_hi"] - ident["s_star_m"]]
    ax.errorbar(xs, ident["s_star_m"], yerr=err, fmt="o", ms=3.5, color=OI["blue"], ecolor=OI["blue"], capsize=2, lw=0.9)
    ax.axhline(0, color="black", lw=0.6, ls=":")
    ax.set_xticks(xs, ident["well"], rotation=90, fontsize=5.5)
    ax.set_ylabel("Core-log shift s* (m), 95% CI")
    ax.set_xlabel("Well (sorted by s*)")
    ax.set_title(f"Core-log depth shift identified in {len(ident)} of {len(cs)} wells "
                 f"(others not shown; median s* = {ident['s_star_m'].median():.2f} m)")
    save(fig, "F9_core_shift")


# ---------- F10: konformal ----------
def fig_f10():
    fig, ax = plt.subplots(figsize=(3.5, 2.9), layout="constrained")
    groups = [("ridge", "Ridge"), ("hgb", "HGB")]
    for gi, (m, lab) in enumerate(groups):
        for off, mode, col in [(-0.19, "within", C_WITHIN), (0.19, "cross", C_CROSS)]:
            d = ec[(ec["model"] == m) & (ec["mode"] == mode)]
            box(ax, d["coverage"], gi + off, col)
            RINGKASAN[f"f10_{m}_{mode}"] = {"n": int(len(d)), "mean": round(float(d.coverage.mean()), 3),
                                             "min": round(float(d.coverage.min()), 3),
                                             "p10": round(float(d.coverage.quantile(0.10)), 3)}
    ax.axhline(0.90, color="black", lw=0.8, ls="--")
    ax.set_xticks(range(len(groups)), [lab for _, lab in groups])
    ax.set_ylim(0, 1.02)
    ax.set_ylabel("90% conformal coverage per well")
    handles = [Patch(facecolor=C_WITHIN, alpha=0.4, label="Within formation"),
               Patch(facecolor=C_CROSS, alpha=0.4, label="Cross formation"),
               Line2D([], [], color="black", lw=0.8, ls="--", label="Nominal 0.90")]
    ax.legend(handles=handles, frameon=False, loc="lower left", fontsize=6)
    ax.set_title("Exploratory, n = 35 units")
    save(fig, "F10_konformal")


if __name__ == "__main__":
    fig_f1()
    fig_f2()
    fig_f3()
    fig_f4()
    fig_f5()
    fig_f6()
    fig_f7()
    fig_f8()
    fig_f9()
    fig_f10()
    with open(os.path.join(OUT, "ringkasan_gambar.json"), "w", encoding="utf-8") as fh:
        json.dump(RINGKASAN, fh, indent=2, ensure_ascii=False, default=str)
    print(json.dumps(RINGKASAN, indent=2, ensure_ascii=False, default=str))
