"""External different-basin check on Kansas (KGS) LAS wells. Models trained on FORCE (North Sea) -> Kansas.

Frozen features GR, NPHI, DTC -> RHOB. Wells need all four curves. Spatial grouping unavailable from LAS
headers in general, so Kansas-internal reference uses 5-fold well-disjoint cross-validation (non-spatial; stated limitation).
Neutron units/matrix (limestone vs sandstone) are not harmonised; this is part of the real shift.
"""
import io
import re
import zipfile
from pathlib import Path

import lasio
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import rhob_lib as L
import rhob_models as M

ALIASES = {
    "GR": ["GR", "GRD", "GRN", "GRC", "GAMMA", "GRS", "GRR"],
    "RHOB": ["RHOB", "RHOZ", "DENS", "DEN", "RHOC", "RHOM", "SDEN"],
    "NPHI": ["NPHI", "NPOR", "CNLS", "CNL", "NPHL", "NPSS", "CNPOR", "NEUT", "PHIN", "TNPH", "CNLL"],
    "DTC": ["DTC", "DT", "AC", "DTCO", "DT24", "AAC", "SONIC", "DTP"],
}
KGS = Path(L.CACHE) / "kgs"


def pick(curves, key):
    names = {c.upper(): c for c in curves}
    for a in ALIASES[key]:
        if a in names:
            return names[a]
    return None


def parse(name, raw):
    try:
        las = lasio.read(io.StringIO(raw.decode("latin-1", errors="ignore")), ignore_header_errors=True)
        cols = list(las.curves.keys())
        depth = las.index
        sel = {k: pick(cols, k) for k in ALIASES}
        if any(v is None for v in sel.values()):
            return None
        df = pd.DataFrame({"DEPTH_MD": depth, **{k: las[v] for k, v in sel.items()}})
        u = {k: (las.curves[v].unit or "").upper() for k, v in sel.items()}
        df = df.replace([-999.25, -999.0, -9999.0, 9999.0], np.nan).dropna()
        if len(df) < 500:
            return None
        if df.NPHI.max() > 1.5:
            df["NPHI"] = df.NPHI / 100.0
        if df.RHOB.median() > 100:  # kg/m3
            df["RHOB"] = df.RHOB / 1000.0
        if "US/M" in u["DTC"] or df.DTC.median() > 250:
            df["DTC"] = df.DTC * 0.3048
        for col, (lo, hi) in L.RANGES.items():
            df = df[df[col].between(lo, hi)]
        if len(df) < 500:
            return None
        df["WELL"] = name
        df["fam"] = name
        return df
    except Exception:
        return None


def load_wells():
    wells = []
    for z in sorted(KGS.glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".las")]
            raws = [(f"{z.stem}/{Path(n).name}", zf.read(n)) for n in names]
        parsed = Parallel(n_jobs=4)(delayed(parse)(n, r) for n, r in raws)
        wells += [p for p in parsed if p is not None]
        print(z.name, "las files", len(names), "usable", sum(p is not None for p in parsed), flush=True)
    return wells


def eval_well(w, train_src, kinds):
    out = []
    te = w.sort_values("DEPTH_MD")
    y = te.RHOB.to_numpy()
    for kind in kinds:
        f = M.fit_mlp(train_src, None, 0.0, seed=0) if kind == "mlp" else M.fit_classical(train_src, kind)
        out.append({"well": te.WELL.iloc[0], "model": kind, "n": len(te), **L.metrics(y, f(te))})
    return out


def main():
    wells = load_wells()
    if len(wells) < 10:
        print("too few usable wells:", len(wells))
        return
    print("usable Kansas wells:", len(wells))
    kinds = ["median", "gardner", "ridge", "hgb", "rf", "mlp"]
    dev = pd.read_pickle(L.CACHE / "dev.pkl")
    dev = dev[dev.qc]
    force_src = L.cap_rows(dev)
    # cross-basin: FORCE -> each Kansas well (fit once per model, reuse across wells)
    fits = {k: (M.fit_mlp(force_src, None, 0.0, seed=0) if k == "mlp" else M.fit_classical(force_src, k)) for k in kinds}
    rows = []
    for w in wells:
        te = w.sort_values("DEPTH_MD")
        y = te.RHOB.to_numpy()
        for k in kinds:
            rows.append({"well": te.WELL.iloc[0], "model": k, "mode": "cross_basin", "n": len(te), **L.metrics(y, fits[k](te))})
    # within-Kansas 5-fold well-disjoint reference (cap 500 rows/well)
    allw = pd.concat(wells)
    folds = {w.WELL.iloc[0]: i % 5 for i, w in enumerate(wells)}
    allw["fold"] = allw.WELL.map(folds)

    def kfold(f):
        tr = L.cap_rows(allw[allw.fold != f], n=500)
        fit = {k: (M.fit_mlp(tr, None, 0.0, seed=0) if k == "mlp" else M.fit_classical(tr, k)) for k in kinds}
        out = []
        for w in wells:
            if folds[w.WELL.iloc[0]] != f:
                continue
            te = w.sort_values("DEPTH_MD")
            for k in kinds:
                out.append({"well": te.WELL.iloc[0], "model": k, "mode": "within_kansas_5fold", "n": len(te), **L.metrics(te.RHOB.to_numpy(), fit[k](te))})
        return out

    for r in Parallel(n_jobs=4)(delayed(kfold)(f) for f in range(5)):
        rows += r
    res = pd.DataFrame(rows)
    res.to_csv(L.OUT / "metrics_kansas.csv", index=False)
    print(res.groupby(["mode", "model"]).mae.agg(["mean", "median", "std", "count"]).round(4).to_string())


if __name__ == "__main__":
    main()
