# Analysis pipeline — reproduction guide

All scripts use a local Python virtual environment (`.venv`, Python 3.11, CPU PyTorch). Run them from the repository root:

```bash
python 01_prepare_data.py                # download + hash FORCE/RealPore, QC, spatial clusters
python 02_run_experiments.py primary     # primary pair (Sognefjord/Statfjord), all models, inner lambda, stress test
python 02_run_experiments.py broad       # broad replication (20 formations, within vs pooled other)
python 03_run_statistics.py primary      # H1–H6, Holm correction, hierarchical bootstrap
python 03_run_statistics.py broad
python 04_sample_efficiency.py           # H7 (adding k target-formation wells)
python 06_core_shift.py                  # data-driven core-to-log depth shift per well (run before step 5)
python 05_downstream_impact_and_core.py  # net reservoir, PHIT, secondary core check
python 07_confirmatory_run.py            # ONCE: untouched FORCE leaderboard + hidden confirmation run
python 08_kgs_external_check.py          # Kansas (KGS) cross-basin descriptive check (requires data_cache/kgs/*.zip)
python 09_export_las.py                  # export predictions as LAS 2.0 files
python 10_sensitivity_no_qc.py           # exploratory sensitivity without QC mask
python 11_exploratory_checks.py          # exploratory feature sets (+RDEP, -DTC) and 90% conformal coverage
python 12_generate_figures.py            # manuscript figures F1–F10 -> results/figures/ (read-only on results/)
python 13_hierarchical_ci_sensitivity.py # post hoc hierarchical CI for confirmation H1
python 14_exploratory_relationships.py   # exploratory covariate vs relation-shift decomposition
python 15_practical_summary.py           # error budget & paired cross-formation contrasts (Tables 2–3)
python 16_naive_vs_spatial_validation.py # validation ladder (random rows, LOWO, cluster, cross-formation)
python 17_plot_validation_ladder.py      # validation ladder figure (F13_validation_ladder)
python 18_build_manuscript.py            # build rhob_cross_formation_manuscript.docx (requires python-docx)
```

## Key files
| File | Description |
|---|---|
| `FROZEN_PROTOCOL.md` | Frozen analysis protocol, registered hypotheses, and logged deviations |
| `rhob_lib.py` | Data loading, QC, spatial clustering, metrics |
| `rhob_models.py` | Gardner, Ridge, HGB, RF, MLP, PI-A, PI-B |
| `Supplementary_S1_KGS_Well_IDs.csv` | 313 Kansas KGS well identifiers used by `08_kgs_external_check.py` |
| `results/` | Generated outputs (CSV/JSON/pkl, exported LAS, figures; excluded from git) |
| `data_cache/` | Local source-data cache (FORCE NOLD 2.0, RealPore CC BY 4.0, KGS; excluded from git, **never redistribute**) |
| `.venv/` | Isolated Python environment |

## Licenses and attribution
- **FORCE 2020**: NOLD 2.0 and CC BY 4.0 (https://doi.org/10.5281/zenodo.4351156).
- **RealPore v1**: © GeoProvider (https://geoprovider.no/), CC BY 4.0 (https://doi.org/10.5281/zenodo.4419060).
- **Kansas Geological Survey (KGS) LAS**: public wireline archive (https://www.kgs.ku.edu/Magellan/Logs/index.html); archive terms prohibit repackaging or resale, so raw LAS files are used locally only and not redistributed.

## Reproducibility
Model and sampling seeds are fixed (`seed=1` for row sampling, `seed=0..2` for MLP, `random_state=0` for HGB/RF). Minor numerical differences can occur for the MLP across PyTorch/CPU versions. Package versions are pinned in `requirements.txt`.
