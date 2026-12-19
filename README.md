# Cross-formation RHOB reconstruction: code

Code for the study of bulk density (RHOB) reconstruction from gamma-ray (GR), neutron porosity (NPHI), and sonic (DTC) logs under spatially blocked, cross-formation evaluation. The analysis protocol is frozen in `FROZEN_PROTOCOL.md`; all post-freeze deviations are logged there.

The pipeline runs in numbered steps. Full step-by-step commands and script details are in `README_PIPELINE.md`.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate               # Windows; on Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python 01_prepare_data.py            # download FORCE 2020 & RealPore, QC, spatial clusters
python 02_run_experiments.py primary # primary experiment (Sognefjord/Statfjord)
python 03_run_statistics.py primary  # registered hypothesis tests
```

Scripts `12_generate_figures.py` through `17_plot_validation_ladder.py` read existing outputs in `results/`, so run steps `01`–`07` (and `11`, `16`) first. Step `18_build_manuscript.py` additionally requires `python-docx`.

## Data

No raw datasets are stored in this repository.

- **FORCE 2020** (NOLD 2.0, CC BY 4.0): downloaded automatically by `01_prepare_data.py` from the public mirror linked in `rhob_lib.py`. Source: https://doi.org/10.5281/zenodo.4351156
- **RealPore core data** (CC BY 4.0, © GeoProvider https://geoprovider.no/): downloaded automatically by `01_prepare_data.py` from Zenodo, record 4419060 (version 1). Source: https://doi.org/10.5281/zenodo.4419060
- **Kansas KGS LAS files**: public, but the archive terms prohibit repackaging. Obtain them from the Kansas Geological Survey archive and place the zip files in `data_cache/kgs/` before running `08_kgs_external_check.py`. Source: https://www.kgs.ku.edu/Magellan/Logs/index.html

The generated folders `data_cache/` and `results/` are created locally and are excluded from version control.

## Scripts

| Step | Script | Purpose |
|---|---|---|
| 1 | `01_prepare_data.py` | Download, hash, QC, and build 20 km spatial clusters |
| 2 | `02_run_experiments.py` | Train and evaluate models (`primary` and `broad` modes) |
| 3 | `03_run_statistics.py` | Hypotheses H1–H6, Holm correction, hierarchical bootstrap |
| 4 | `04_sample_efficiency.py` | H7: adding target-formation wells ($k = 0, 1, 2, 4, 8$) |
| 5 | `05_downstream_impact_and_core.py` | Net reservoir impact (PHIT, Vsh) and secondary core check |
| 6 | `06_core_shift.py` | Data-driven core-to-log depth shift estimation per well |
| 7 | `07_confirmatory_run.py` | Untouched confirmation run (executed once) |
| 8 | `08_kgs_external_check.py` | Kansas KGS cross-basin descriptive check |
| 9 | `09_export_las.py` | Export held-out predictions as LAS 2.0 files |
| 10 | `10_sensitivity_no_qc.py` | Sensitivity analysis without the QC mask |
| 11 | `11_exploratory_checks.py` | Exploratory feature-set ablation and split-conformal coverage |
| 12 | `12_generate_figures.py` | Generate manuscript figures F1–F10 |
| 13 | `13_hierarchical_ci_sensitivity.py` | Post hoc hierarchical bootstrap CI for confirmation H1 |
| 14 | `14_exploratory_relationships.py` | Exploratory covariate vs. relation-shift decomposition |
| 15 | `15_practical_summary.py` | Error budget and paired cross-formation contrasts (Tables 2–3) |
| 16 | `16_naive_vs_spatial_validation.py` | Validation ladder comparison (random rows, LOWO, cluster, cross-formation) |
| 17 | `17_plot_validation_ladder.py` | Validation ladder figure (`F13_validation_ladder`, Figure 3) |
| 18 | `18_build_manuscript.py` | Build `rhob_cross_formation_manuscript.docx` |

Core modules: `rhob_lib.py` (data loading, QC, clustering, metrics) and `rhob_models.py` (Gardner, Ridge, HGB, RF, MLP, PI-A, PI-B). The 313 Kansas KGS well identifiers used in step 8 are listed in `Supplementary_S1_KGS_Well_IDs.csv`.

## Reproducibility

Seeds are fixed: `seed=1` for row sampling, `seed=0..2` for MLP, `random_state=0` for HGB and RF. The confirmation set was evaluated once, as documented in `FROZEN_PROTOCOL.md`. Minor numerical differences can occur for the MLP across PyTorch and CPU versions.

## License

Code: MIT (see `LICENSE`). Datasets are governed by their respective licenses listed above.

## Citation

Repository: https://github.com/CozyM3dia/rhob-cross-formation (MIT license). Full citation details and the Zenodo archival DOI will be added upon release and manuscript acceptance.
