"""Shared helpers for cross-formation RHOB reconstruction: data cache, QC, spatial groups, models, metrics.

Everything here follows FROZEN_PROTOCOL.md. No function reads test-well RHOB to fit anything.
"""
import hashlib
import io
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "data_cache"
OUT = ROOT / "results"
BASE = "https://raw.githubusercontent.com/bolgebrygg/Force-2020-Machine-Learning-competition/master/lithology_competition/data/"
FILES = {"train": "train.zip", "leaderboard": "leaderboard_test_features.csv", "hidden": "hidden_test.csv"}
REALPORE = "https://zenodo.org/records/4419060/files/RealPore%20Por%20Perm%20Lithology%20data%201240%20Wells%20Norway%20public.xlsx?download=1"
FEATS = ["GR", "NPHI", "DTC"]
TARGET = "RHOB"
USECOLS = ["WELL", "DEPTH_MD", "X_LOC", "Y_LOC", "GROUP", "FORMATION", "CALI", "DCAL", "DRHO", "GR", "NPHI", "DTC", "RHOB"]
RANGES = {"RHOB": (1.5, 3.2), "NPHI": (-0.05, 0.8), "DTC": (40, 200), "GR": (0, 400)}
CLUSTER_KM = 20.0
CAP_PER_FAMILY = 2000


def fetch(url, dest):
    dest = Path(dest)
    if not dest.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(url, timeout=600) as r:
            dest.write_bytes(r.read())
    return dest


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def family(name):
    m = re.match(r"^\s*(\d+/\d+-\d+)", str(name).upper())
    return m.group(1) if m else str(name)


def load_raw(which):
    path = fetch(BASE + FILES[which], CACHE / FILES[which])
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            f = z.open("train.csv")
            head = pd.read_csv(z.open("train.csv"), sep=";", nrows=1).columns
            cols = [c for c in USECOLS if c in head]
            df = pd.read_csv(f, sep=";", usecols=cols)
    else:
        head = pd.read_csv(path, sep=";", nrows=1).columns
        cols = [c for c in USECOLS if c in head]
        df = pd.read_csv(path, sep=";", usecols=cols)
    for c in cols:
        if c not in ("WELL", "GROUP", "FORMATION"):
            df[c] = pd.to_numeric(df[c], errors="coerce").replace([np.inf, -np.inf, -999.25], np.nan)
    for c in USECOLS:
        if c not in df:
            df[c] = np.nan
    df["fam"] = df.WELL.map(family)
    return df


def qc_mask(df, apply_qc=True):
    """Row-level validity. Rows failing the base test are unusable for every model."""
    ok = df[["DEPTH_MD", *FEATS, TARGET]].notna().all(axis=1)
    for col, (lo, hi) in RANGES.items():
        ok &= df[col].between(lo, hi)
    if apply_qc:
        ok &= ~(df.DRHO.abs() > 0.15)
        ok &= ~(df.DCAL.abs() > 1.5)
    return ok


def spatial_clusters(df, km=CLUSTER_KM):
    """Complete-linkage clusters of wells by mean X/Y. Returns dict well-name -> cluster id."""
    from scipy.cluster.hierarchy import fcluster, linkage

    loc = df.groupby("WELL")[["X_LOC", "Y_LOC"]].mean().dropna()
    z = linkage(loc.to_numpy(), method="complete")
    ids = fcluster(z, t=km * 1000.0, criterion="distance")
    return dict(zip(loc.index, ids))


def cap_rows(d, n=CAP_PER_FAMILY, seed=1):
    parts = [g.sample(min(len(g), n), random_state=seed) for _, g in d.groupby("fam")]
    return pd.concat(parts) if parts else d.iloc[:0]


def metrics(y, p):
    e = np.asarray(p) - np.asarray(y)
    ss = np.sum((y - np.mean(y)) ** 2)
    return {"mae": float(np.mean(np.abs(e))), "rmse": float(np.sqrt(np.mean(e**2))), "bias": float(np.mean(e)), "r2": float(1 - np.sum(e**2) / ss) if ss > 0 else np.nan}
