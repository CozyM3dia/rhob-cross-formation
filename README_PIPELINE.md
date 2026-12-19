# Analysis pipeline — reproduction guide

All scripts use a local Python virtual environment (`.venv`, Python 3.11, CPU PyTorch). Run them from the repository root:

```bash
.venv/Scripts/python.exe 01_siapkan_data.py             # download + hash FORCE/RealPore, QC, spatial clusters
.venv/Scripts/python.exe 02_eksperimen.py primer        # primary pair (Sognefjord/Statfjord), all models, inner lambda, stress test
.venv/Scripts/python.exe 02_eksperimen.py luas          # broad replication (20 formations, within vs pooled other)
.venv/Scripts/python.exe 03_statistik.py primer         # H1–H6, Holm correction, hierarchical bootstrap
.venv/Scripts/python.exe 03_statistik.py luas
.venv/Scripts/python.exe 04_sample_efficiency.py        # H7 (adding k target-formation wells)
.venv/Scripts/python.exe 05_dampak_dan_core.py          # net reservoir, PHIT, secondary core check
.venv/Scripts/python.exe 06_core_shift.py               # data-driven core-to-log depth shift per well
.venv/Scripts/python.exe 07_konfirmatori.py             # ONCE: untouched FORCE leaderboard + hidden confirmation run
.venv/Scripts/python.exe 08_kgs_eksternal.py            # Kansas (KGS) cross-basin descriptive check
.venv/Scripts/python.exe 09_ekspor_las.py               # export predictions as LAS files
.venv/Scripts/python.exe 12_gambar_naskah.py            # manuscript figures F1–F10 -> hasil/gambar_naskah/ (read-only on hasil/)
.venv/Scripts/python.exe 13_sensitivitas_hierarkis.py   # post hoc hierarchical CI for confirmation H1
.venv/Scripts/python.exe 14_relasi_eksploratif.py       # exploratory relationship checks
.venv/Scripts/python.exe 15_ringkasan_praktis.py        # error budget & paired cross-formation contrasts (Tables 2–3)
.venv/Scripts/python.exe 16_validasi_naif_vs_spasial.py # validation ladder (random rows, LOWO, cluster, cross-formation)
.venv/Scripts/python.exe 17_gambar_validasi.py          # validation ladder figure (F13_tangga_validasi)
.venv/Scripts/python.exe 18_bangun_naskah_v6.py         # build manuscript Word document (v6)
```

Exploratory helper scripts `10_sensitivitas_tanpa_qc.py` (sensitivity without QC mask) and `11_tambahan_eksploratif.py` (additional exploratory checks) are also included.

## Key files
| File | Description |
|---|---|
| `PROTOKOL_BEKU.md` | Frozen protocol, registered hypotheses, and logged deviations |
| `j2lib.py` | Data loading, QC, spatial clustering, metrics |
| `j2models.py` | Gardner, Ridge, HGB, RF, MLP, PI-A, PI-B |
| `Supplementary_S1_KGS_Well_IDs.csv` | 313 Kansas KGS well identifiers used by `08_kgs_eksternal.py` |
| `hasil/` | Generated outputs (CSV/JSON/pkl, exported LAS, figures; excluded from git) |
| `data_cache/` | Local source-data cache (FORCE NOLD 2.0, RealPore CC BY 4.0, KGS; excluded from git, **never redistribute**) |
| `.venv/` | Isolated Python environment |

## Licenses and attribution
- **FORCE 2020**: NOLD 2.0 and CC BY 4.0 (https://doi.org/10.5281/zenodo.4351156).
- **RealPore v1**: © GeoProvider (https://geoprovider.no/), CC BY 4.0 (https://doi.org/10.5281/zenodo.4419060).
- **Kansas Geological Survey (KGS) LAS**: public wireline archive (https://www.kgs.ku.edu/Magellan/Logs/index.html); archive terms prohibit repackaging or resale, so raw LAS files are used locally only and not redistributed.

## Reproducibility
Model and sampling seeds are fixed (`seed=1` for row sampling, `seed=0..2` for MLP, `random_state=0` for HGB/RF). Minor numerical differences can occur for the MLP across PyTorch/CPU versions. Package versions are pinned in `requirements.txt`.
