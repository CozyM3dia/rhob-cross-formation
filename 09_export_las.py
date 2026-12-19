"""Export held-out predictions as LAS 2.0 for import into Interactive Petrophysics / Petrel.

One LAS per (well, formation, source). Full depth grid of the source well; NULL -999.25 where a model has
no prediction (QC-removed rows). Observed and predicted curves are separate mnemonics. Local use only:
FORCE data is NOLD 2.0 and RealPore/FORCE derivatives should not be redistributed without checking terms.
"""
import lasio
import numpy as np
import pandas as pd

import rhob_lib as L

MODELS = {"ridge": "RHOB_RDG", "hgb": "RHOB_HGB", "mlp": "RHOB_MLP", "pi_a_sel": "RHOB_PIA"}
pred = pd.read_pickle(L.OUT / "predictions_primary.pkl")
dev = pd.read_pickle(L.CACHE / "dev.pkl")
dest = L.OUT / "las_export"
dest.mkdir(exist_ok=True)
n = 0
for (well, tf, src), g in pred[pred.model.isin(MODELS)].groupby(["WELL", "target_form", "source"]):
    base = dev[(dev.WELL == well) & (dev.FORMATION == tf)].sort_values("DEPTH_MD").drop_duplicates("DEPTH_MD")
    idx = base.DEPTH_MD.to_numpy()
    las = lasio.LASFile()
    las.version.VERS.value = 2.0
    las.well.WELL.value = well
    las.well.NULL.value = -999.25
    las.well.STRT.value, las.well.STOP.value = float(idx.min()), float(idx.max())
    las.well.STEP.value = float(np.median(np.diff(idx)))
    las.well["FLD"] = lasio.HeaderItem("FLD", value=f"{tf} ({src})", descr="Formation and training source")
    las.append_curve("DEPT", idx, unit="m", descr="Measured depth")
    for col, unit in (("GR", "gAPI"), ("NPHI", "v/v"), ("DTC", "us/ft"), ("RHOB", "g/cm3")):
        las.append_curve(col, base[col].to_numpy(), unit=unit, descr=f"FORCE {col} (observed)")
    for model, mnem in MODELS.items():
        gm = g[g.model == model].drop_duplicates("DEPTH_MD").set_index("DEPTH_MD").rho_pred
        las.append_curve(mnem, gm.reindex(idx).to_numpy(), unit="g/cm3", descr=f"Predicted RHOB, {model}, source={src}")
    for c in las.curves[1:]:
        c.data = np.nan_to_num(c.data, nan=-999.25)
    safe = f"{well.replace('/', '_').replace(' ', '')}__{tf.split()[0]}__{src.split()[0]}.las"
    las.write(str(dest / safe), version=2.0)
    n += 1
print("wrote", n, "LAS files to", dest)
