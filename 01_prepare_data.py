"""Download/cache FORCE + RealPore, hash them, build QC'd dev table, spatial clusters, availability."""
import json

import pandas as pd

import rhob_lib as L

L.OUT.mkdir(exist_ok=True)
manifest = {}
for key in ("train", "leaderboard", "hidden"):
    p = L.fetch(L.BASE + L.FILES[key], L.CACHE / L.FILES[key])
    manifest[key] = {"file": p.name, "bytes": p.stat().st_size, "sha256": L.sha256(p)}
p = L.fetch(L.REALPORE, L.CACHE / "realpore.xlsx")
manifest["realpore"] = {"file": p.name, "bytes": p.stat().st_size, "sha256": L.sha256(p)}
(L.OUT / "manifest_data.json").write_text(json.dumps(manifest, indent=2))
print(json.dumps(manifest, indent=2))

df = L.load_raw("train")
df["qc"] = L.qc_mask(df, True)
df["valid_noqc"] = L.qc_mask(df, False)
clusters = L.spatial_clusters(df)
df["cluster"] = df.WELL.map(clusters)
df.to_pickle(L.CACHE / "dev.pkl")

print("rows", len(df), "wells", df.WELL.nunique(), "clusters", len(set(clusters.values())))
print("valid_noqc", int(df.valid_noqc.sum()), "qc", int(df.qc.sum()))
print("DRHO missing share", round(df.DRHO.isna().mean(), 3), "DCAL missing share", round(df.DCAL.isna().mean(), 3))

rows = []
for (form, well), g in df[df.qc].groupby(["FORMATION", "WELL"]):
    rows.append({"FORMATION": form, "WELL": well, "fam": g.fam.iloc[0], "cluster": int(g.cluster.iloc[0]), "n_qc": len(g), "x": g.X_LOC.mean(), "y": g.Y_LOC.mean(), "dmin": g.DEPTH_MD.min(), "dmax": g.DEPTH_MD.max()})
av = pd.DataFrame(rows)
av.to_csv(L.OUT / "well_availability_qc.csv", index=False)
summ = av[av.n_qc >= 500].groupby("FORMATION").agg(wells=("WELL", "nunique"), clusters=("cluster", "nunique"), rows=("n_qc", "sum")).sort_values("clusters", ascending=False)
print(summ.to_string())
elig = summ[summ.clusters >= 6]
print("\neligible formations (>=6 clusters, wells >=500 QC rows):", list(elig.index))
print("\nmax cluster size (wells):", pd.Series(clusters).value_counts().head(5).to_dict())

for key in ("leaderboard", "hidden"):
    t = L.load_raw(key)
    t["qc"] = L.qc_mask(t, True)
    print(key, "rows", len(t), "wells", t.WELL.nunique(), "formations", t.FORMATION.nunique())
    t.to_pickle(L.CACHE / f"{key}.pkl")
