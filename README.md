# Cross-formation RHOB reconstruction: code

Code for the study of bulk density (RHOB) reconstruction from gamma-ray, neutron porosity, and sonic logs under spatially blocked, cross-formation evaluation. The analysis protocol is frozen in `PROTOKOL_BEKU.md`; deviations are logged there.

The pipeline is run in numbered steps. Step-by-step commands and the script roles are in `README_PIPELINE.md`.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; on Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python 01_siapkan_data.py       # downloads FORCE 2020 and RealPore data, QC, spatial clusters
python 02_eksperimen.py primer  # primary experiment
python 03_statistik.py primer   # hypothesis tests
```

Scripts `12_gambar_naskah.py` and `13_sensitivitas_hierarkis.py` only read existing outputs in `hasil/`, so run `01`–`07` first.

## Data

No data are stored in this repository.

- **FORCE 2020** (NOLD 2.0, CC BY 4.0): downloaded by `01_siapkan_data.py` from the public mirror linked in `j2lib.py`. Source: https://doi.org/10.5281/zenodo.4351156
- **RealPore core data** (CC BY 4.0, © GeoProvider https://geoprovider.no/): downloaded by `01_siapkan_data.py` from Zenodo, record 4419060 (version 1). Source: https://zenodo.org/records/4419060
- **Kansas KGS LAS files**: public, but the archive terms prohibit repackaging. Obtain them from the Kansas Geological Survey archive and place the zip files in `data_cache/kgs/` before running `08_kgs_eksternal.py`. Source: https://www.kgs.ku.edu/Magellan/Logs/index.html

The generated folders `data_cache/` and `hasil/` are created locally and are excluded from version control.

## Scripts

| Step | Script | Purpose |
|---|---|---|
| 1 | `01_siapkan_data.py` | Download, hash, QC, spatial clusters |
| 2 | `02_eksperimen.py` | Models and experiments (primary and broad sets) |
| 3 | `03_statistik.py` | Hypotheses H1–H6, Holm correction, hierarchical bootstrap |
| 4 | `04_sample_efficiency.py` | H7 |
| 5 | `05_dampak_dan_core.py` | Net reservoir impact |
| 6 | `06_core_shift.py` | Core–log depth shift |
| 7 | `07_konfirmatori.py` | Confirmation run, executed once |
| 8 | `08_kgs_eksternal.py` | Kansas KGS descriptive check |
| 9 | `09_ekspor_las.py` | Export predictions as LAS |
| 10 | `10_sensitivitas_tanpa_qc.py` | Sensitivity without QC mask |
| 11 | `11_tambahan_eksploratif.py` | Exploratory extras |
| 12 | `12_gambar_naskah.py` | Manuscript figures F1–F10 |
| 13 | `13_sensitivitas_hierarkis.py` | Post hoc hierarchical CI for confirmation set |

Core modules: `j2lib.py` (data, QC, clustering, metrics) and `j2models.py` (Gardner, Ridge, HGB, RF, MLP, PI-A, PI-B).

## Reproducibility

Seeds are fixed: `seed=1` for row sampling, `seed=0..2` for MLP, `random_state=0` for HGB and RF. The confirmation set was used once, as registered. Results from the MLP can differ slightly across torch and CPU versions.

## License

Code: MIT (see `LICENSE`). Data are governed by their own licenses, listed above.

## Citation

[isi: citation text after the manuscript is accepted; add DOI of the archived release]
