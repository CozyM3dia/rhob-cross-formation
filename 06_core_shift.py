"""Data-driven core-to-log depth shift per well + core as secondary external check.

rho_core = (1-phi)*rho_grain + phi*rho_fluid  (rho_fluid=1.0). Shift s: log depth = core depth + s.
Unit of porosity is assumed percent if median>1 (verified only for 31/3-2 against Statoil table 4).
"""
import re

import numpy as np
import pandas as pd

import rhob_lib as L

GRID = np.arange(-8.0, 8.01, 0.25)
RHO_F = 1.0
rp = pd.read_excel(L.CACHE / "realpore.xlsx", sheet_name="Combined all wells", usecols=["Well Name", "Measured Depth", "Porosity helium", "porosity best of available", "gain density gr/cm3"])
rp.columns = ["name", "md", "phi_he", "phi_best", "rho_grain"]
rp["key"] = rp.name.astype(str).str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
for c in ("md", "phi_he", "phi_best", "rho_grain"):
    rp[c] = pd.to_numeric(rp[c], errors="coerce")
dev = pd.read_pickle(L.CACHE / "dev.pkl")
dev = dev[dev.valid_noqc]
dev["key"] = dev.WELL.astype(str).str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
rng = np.random.default_rng(7)
out, curves, core_tables = [], {}, {}
for key, lg in dev.groupby("key"):
    c = rp[rp.key == key].copy()
    c["phi"] = c.phi_he.fillna(c.phi_best)
    c = c.dropna(subset=["md", "phi", "rho_grain"])
    c = c[(c.rho_grain > 2.4) & (c.rho_grain < 3.2)]
    if c.md.nunique() < 100:
        continue
    pct = bool(c.phi.median() > 1.0)
    c["phi"] = c.phi / 100.0 if pct else c.phi
    c = c[(c.phi >= 0) & (c.phi < 0.6)]
    n_dup = int(c.md.duplicated().sum())
    c = c.groupby("md", as_index=False)[["phi", "rho_grain"]].mean()
    c["rho_core"] = (1 - c.phi) * c.rho_grain + c.phi * RHO_F
    lg = lg.sort_values("DEPTH_MD")
    ld, lr = lg.DEPTH_MD.to_numpy(), lg.RHOB.to_numpy()

    def corr_at(md, rc, s):
        pos = np.searchsorted(ld, md + s)
        pos = np.clip(pos, 1, len(ld) - 1)
        near = np.where(np.abs(ld[pos - 1] - (md + s)) < np.abs(ld[pos] - (md + s)), pos - 1, pos)
        ok = np.abs(ld[near] - (md + s)) <= 0.2
        if ok.sum() < 60:
            return np.nan
        return np.corrcoef(rc[ok], lr[near][ok])[0, 1]

    md, rc = c.md.to_numpy(), c.rho_core.to_numpy()
    cur = np.array([corr_at(md, rc, s) for s in GRID])
    if np.all(np.isnan(cur)):
        continue
    s_star = float(GRID[np.nanargmax(cur)])
    # block bootstrap over contiguous ~5 m blocks of core samples
    blocks = np.array_split(np.arange(len(md)), max(2, int(np.ceil((md.max() - md.min()) / 5.0))))
    boots = []
    for _ in range(150):
        pick = np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
        cc = np.array([corr_at(md[pick], rc[pick], s) for s in GRID])
        if not np.all(np.isnan(cc)):
            boots.append(GRID[np.nanargmax(cc)])
    lo, hi = (np.percentile(boots, 2.5), np.percentile(boots, 97.5)) if boots else (np.nan, np.nan)
    cmax = float(np.nanmax(cur))
    edge = bool(abs(s_star) >= GRID.max() - 0.25)
    ident = bool(cmax >= 0.5 and (hi - lo) <= 1.0 and not edge)
    core_tables[lg.WELL.iloc[0]] = c
    out.append({"well": lg.WELL.iloc[0], "key": key, "core_unique_depths": len(md), "duplicates_averaged": n_dup, "phi_unit_pct_assumed": pct, "s_star_m": s_star, "s_ci_lo": float(lo), "s_ci_hi": float(hi), "corr_at_s_star": cmax, "corr_at_0": float(cur[np.where(GRID == 0.0)[0][0]]), "corr_median_grid": float(np.nanmedian(cur)), "edge_of_grid": edge, "identifiable": ident})
    curves[lg.WELL.iloc[0]] = cur
res = pd.DataFrame(out).sort_values("corr_at_s_star", ascending=False)
res.to_csv(L.OUT / "core_shift_per_well.csv", index=False)
pd.DataFrame(curves, index=GRID).to_csv(L.OUT / "core_shift_curves.csv")
pd.to_pickle(core_tables, L.CACHE / "core_clean.pkl")
pd.set_option("display.width", 250)
print(res.round(3).to_string())
print("\nidentifiable wells:", int(res.identifiable.sum()), "of", len(res))
