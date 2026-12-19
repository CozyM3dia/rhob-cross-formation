# Frozen analysis protocol

Frozen: 28 October 2026, before running the full experiments. Any changes made after this point are logged in the "Deviations" section below with timestamp and rationale.

## Disclosure (what had been inspected before freezing)
- Two pilot wells (`31/3-3`, `25/5-1`) in exploratory baseline notes: Ridge/RF MAE.
- Exploratory leave-one-family-out checks (12 Sognefjord families, 24 Statfjord families) and Sognefjord↔Statfjord transfer using FORCE train data: Ridge ≈ RF, cross-formation shift visible. Those results **shaped the hypotheses below** and therefore do not count as confirmation.
- **Unseen prior to freezing**: `leaderboard_test_features.csv` and `hidden_test.csv` (file sizes only). Both were reserved as an untouched confirmation set, run once with the frozen configuration (`07_confirmatory_run.py`).

## Research questions
When an entire test-well RHOB curve is missing and reconstructed from GR, NPHI, and DTC: (a) how large is the performance drop across formations, (b) when does a density–neutron physics prior help or hurt, (c) does an input-only diagnostic predict degradation, (d) how many target-formation wells are needed to close the gap, and (e) does the error propagate materially to net reservoir thickness.

## Data
- Development: FORCE 2020 `train.zip` (98 well names). Formations: Sognefjord Fm. and Statfjord Fm. (primary); other formations only if they pass the threshold (≥6 spatial clusters, ≥500 QC-passing rows per test well).
- Untouched confirmation: `leaderboard_test_features.csv`, `hidden_test.csv`.
- Core: RealPore (CC BY 4.0, attribution GeoProvider https://geoprovider.no/), secondary external check only.
- FORCE license: NOLD 2.0. Cached locally for research; never redistributed.

## Units and splits
- Unit of analysis: **test well-formation unit** (not individual depth rows).
- Spatial clusters: mean `X_LOC`, `Y_LOC` per well, hierarchical **complete linkage**, **20 km** threshold. Fixed upfront; not tuned.
- Within-formation: for test well *h* in formation *F*, train on rows of *F* from all wells **outside the cluster of *h***.
- Cross-formation: train on rows of formation *A* from wells outside the cluster of *h*, test on well *h* in formation *B*.
- Every test well has ≥500 QC-passing rows. Maximum 2,000 training rows per well (deterministic sample, `seed=1`).
- Scaling (median/IQR) is fit only on each fold's training split. No per-test-well normalization.

## QC (identical mask for all models)
Rows are dropped if: non-finite/NaN/`-999.25` in depth, GR, NPHI, DTC, or RHOB; outside physical bounds (RHOB 1.5–3.2 g/cm³, NPHI −0.05–0.8, DTC 40–200 µs/ft, GR 0–400 gAPI); `|DRHO| > 0.15` g/cm³; `|DCAL| > 1.5` in when present. Missing DRHO/DCAL values are retained (counted and reported). A sensitivity analysis without the QC mask is reported separately (`10_sensitivity_no_qc.py`).

## Models (comparable budget)
1. Training median.
2. Gardner(DTC): $\rho = a \cdot (10^6 / \text{DTC})^b$, with $a, b$ fit on the training split.
3. Ridge(GR, NPHI, DTC).
4. Random Forest (200 trees, `min_samples_leaf=5`).
5. HistGradientBoosting (`max_iter=300`, learning rate `0.05`).
6. MLP ($\lambda = 0$): `3→64→64→1`, SiLU, Adam `lr=2e-3`, 40 epochs, batch 1024, weight decay `1e-4`, 3 seeds.
7. **PI-A**: same architecture and training as MLP; loss $= \text{MSE}(\hat{\rho}, \rho) + \lambda \cdot \text{mean}(w \cdot (\hat{\rho} - [\rho_m - \text{NPHI}_c(\rho_m - \rho_f)])^2)$, $\text{NPHI}_c = \text{clip}(\text{NPHI}, 0, 0.45)$, $w = 1$. Fixed prior constants $\rho_m = 2.65$, $\rho_f = 1.00$ g/cm³ (not tuned on test data).
8. **PI-B**: same as PI-A, except the prior line is calibrated on the training rows ($\rho \sim \text{NPHI} + \text{NPHI}\cdot\text{GR}$).
9. Misspecification stress test: PI-A with $\rho_m \in \{2.55, 2.65, 2.75, 2.85\}$ at $\lambda \in \{0.1, 1, 10\}$.
- $\lambda$ for the "selected" result is chosen from `{0, 0.1, 1, 10}` via inner validation (3-fold spatial GroupKFold on the training data), without touching the test well.

## Metrics
- Primary: RHOB MAE per test well-formation unit (g/cm³). Secondary: RMSE, bias, $R^2$.
- Paired differences per unit; Wilcoxon signed-rank test; 95% hierarchical bootstrap CI (resampling cluster then unit) on the median difference. Practical equivalence margin **δ = 0.005 g/cm³** (below nominal density-tool precision of ±0.01).
- Holm correction across registered hypotheses.
- Downstream impact: `PHIT = (2.65 - rho) / (2.65 - 1.00)` clipped to `[0, 0.45]`; `Vsh` = linear GR index using 5th/95th percentiles of training-split GR; net reservoir = `PHIT >= 0.10` and `Vsh <= 0.40` (frozen). Reference = same definition applied to measured RHOB (not hydrocarbon pay). Report thickness difference and false/missed net reservoir.

## Registered hypotheses
- H1: Cross-formation MAE > within-formation MAE for Ridge, RF, HGB, and MLP (paired per test unit).
- H2: Within a formation, RF, HGB, and MLP do not beat Ridge by more than δ (median paired difference per unit).
- H3: Within a formation, PI-A(selected λ) is equivalent to MLP($\lambda=0$) (|median difference| < δ).
- H4: Cross-formation, PI-A(selected λ) differs from MLP($\lambda=0$) (two-sided; direction not assumed).
- H5: With $|\rho_m - 2.65| \ge 0.10$ and large $\lambda$, PI-A MAE increases relative to $\lambda=0$ (wrong prior hurts).
- H6: Input-only shift score (domain-classifier AUC separating test well from training data) correlates with MAE degradation (cross − within) at Spearman $\ge 0.4$.
- H7: Adding $k$ target-formation wells ($k = 0, 1, 2, 4, 8$) lowers mean MAE monotonically; report $k$ where 50% of the gap is closed.
- Untouched confirmation: H1 and H2 direction re-tested on the confirmation set (once, no tuning).

## Core data (secondary check)
Depth shifts are estimated data-driven per well by correlating $\rho_{\text{core}} = (1 - \phi)\rho_{\text{grain}} + \phi\rho_{\text{fluid}}$ with log RHOB over −8 to +8 m in 0.25 m steps, with block-bootstrap uncertainty. Only wells with a sharp peak (peak correlation ≥ 0.5 and shift CI width ≤ 1 m) are retained for secondary external evaluation. Duplicate depths are averaged and flagged.

## Stopping criteria / claim boundaries
We do not claim: net pay, hydrocarbon presence, causal attribution to formation identity, cross-basin generalization (unless an external basin dataset passes), or PINN superiority if H3/H4 do not support it. Null results are reported in full.

## Deviations
Logged on 28 Oct 2026 after running `01_prepare_data.py` (data availability counts only; no model outputs inspected yet):
1. Sognefjord had only **5 spatial clusters** (12 wells, 11,309 QC rows) at the 20 km threshold, below the ≥6 cluster rule. It is retained as a primary formation labelled **below threshold**: inference involving Sognefjord is exploratory rather than confirmatory.
2. Added a **broad replication analysis**: all formations meeting ≥6 clusters (20 formations; Sognefjord excluded due to 5 clusters). Cross-formation source = all other formations outside the test cluster (pooled). Models: Median, Gardner, Ridge, HGB, RF, MLP $\lambda=0$ (1 seed), PI-A $\lambda \in \{0, 0.1, 1, 10\}$ without selection (full curve). Used to replicate H1, H2, H3, H5, and H6 at scale; does not replace the primary analysis.
3. QC removed 7% of valid rows (716,946 → 666,753); DCAL was missing in 74.5% of rows and DRHO in 15.6%; rows with missing values were retained per protocol.
4. Per-well MLP metrics report the mean MAE across seeds (single-model performance), not the MAE of seed-averaged predictions.
5. (28 Oct 2026) **Cross-check in Interactive Petrophysics (IP) 2026** for two example wells (`31/3-3` Sognefjord, `25/5-1` Statfjord).
   - An initial check used IP's default porosity workflow (`PHIE`, formation-based `Vsh` GR endpoints) and is **not valid as frozen evidence** because it differs from the frozen definition and omits QC.
   - Corrected check: original `CALI`, `BS`, and `DRHO` curves were loaded into IP; QC used `|DRHO| > 0.15` (DCAL is missing in both wells and BS is missing in `25/5-1`, so QC reduces to DRHO here); the frozen definition was computed inside IP (`Vsh` linear with training-fold GR p5/p95, `PHIT = (2.65 - rho)/1.65` clipped to 0–0.45, net = `PHIT >= 0.10` and `Vsh <= 0.40`).
   - **Parity vs `05_downstream_impact_and_core.py`: 16 comparisons (2 wells × within/cross × Ridge/HGB/MLP/PI-A), max difference 0.0 m.** IP flagged 10 bad-hole samples in `25/5-1` (0 in `31/3-3`), matching Python QC exactly.
6. (28 Oct 2026) **Expanded IP cross-check to all 35 primary well-formation units**: all primary targets were loaded into the local IP database (33 new `<well> [<formation>]` wells plus the two above) with QC curves, predicted curves, and the frozen result set.
   - **Frozen-definition parity (IP vs `05_downstream_impact_and_core.py`): 280 comparisons (35 units × 8), 279 identical (0.0 m difference). One differed by 0.152 m (1 sample):** `34/8-1 [Statfjord]`, within-formation HGB. At 3389.105 m, `rho = 2.4850021` g/cm³ (`PHIT = 0.09999876 < 0.10`), which LAS rounded to 5 decimals (`2.48500` → `PHIT = 0.10000000 ≥ 0.10`). Cause: LAS rounding at the threshold, not a logic discrepancy.
   - **Native IP QC (`|DRHO| > 0.15`) vs Python QC: 34 of 35 identical** (703 flagged rows across 17 of the 33 new wells, plus 10 in `25/5-1`). One well differed by 1 sample: `31/3-1 [Statfjord]` (IP 289, Python 290) at 2260.525 m where `|DRHO| ≈ 0.15` sits on the threshold in float32 storage.
   - Neither boundary rounding case affects any conclusion (≤0.152 m on 1 of 280 comparisons; 1 of 1,694 flagged samples).
7. (28 Oct 2026, confirmation H1 CI decision) **Confirmation H1 CIs use the output of `07_confirmatory_run.py`.** A well-level recomputation briefly created for plotting (B = 5000, seed 1) was removed from `12_generate_figures.py` and is not used as reference, because `07` is the single registered confirmation run. The main difference was the RF lower bound (`07`: −0.0004; recomputation: 0.003), which determines whether the CI touches zero.
8. (28 Oct 2026) **Confirmation bootstrap scheme is non-hierarchical.** While the protocol specifies hierarchical bootstrap (cluster then unit), `07_confirmatory_run.py` resamples **by unit** (71 units, B = 2000, seed 99). Because multiple units can share a well/cluster, unit-level CIs may be slightly narrow. **Sensitivity computed** (28 Oct 2026, `13_hierarchical_ci_sensitivity.py`, `results/hierarchical_ci_confirmation.csv`): resampling `(formation, 20 km spatial cluster)` across 19 test wells (13 clusters), B = 2000, seed 12345 (matching `boot_ci` in `03_run_statistics.py`). Results: Ridge `[0.011, 0.033]`, HGB `[−0.001, 0.018]`, RF `[−0.001, 0.018]`, MLP `[0.005, 0.023]`. No CI changes sign relative to `07`: RF and HGB still touch zero, while Ridge and MLP do not. This check is **post hoc** and does not replace `07`.
9. (29 Oct 2026, clarification) **H3 equivalence rule.** The protocol text writes `|median difference| < δ`. `03_run_statistics.py` implements CI inclusion (both CI bounds inside `±δ`). Both criteria hold on the primary result (median 0, CI `[0, 0]`), so the H3 conclusion is unchanged. The manuscript notes both criteria.
