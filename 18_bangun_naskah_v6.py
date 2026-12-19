"""Build rhob_cross_formation_manuscript_v6.docx (English) for Artificial Intelligence in Geosciences.

Updated from v5 after PaperOrchestra Stage 2 (OpenAlex/Crossref) and Stage 5 (Rubric B) audit:
fixed Wang et al. (2023) arXiv mismatch, separated within-formation H2 bounds from cross-formation Table 3,
harmonized 15_ringkasan_praktis.py bootstrap grouping to (formation, cluster), labelled Kansas/resistivity
means and added Kansas medians, closed Section 3 math-to-code parity gaps, added Broad H6 / stress-test CIs /
full tail range / quartz-equivalent porosity label, and added verified spatial-CV / physics-ML / conformal-shift refs.
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "hasil", "gambar_naskah")
OUT = os.path.join(HERE, "rhob_cross_formation_manuscript_v6.docx")

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.top_margin = sec.bottom_margin = Cm(2.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.font.size = Pt(11)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)

for lvl, sz, ital, sb in ((1, 12, False, 12), (2, 11, True, 6)):
    st = doc.styles[f"Heading {lvl}"]
    st.font.name = "Times New Roman"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(sz)
    st.font.bold = True
    st.font.italic = ital
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.paragraph_format.space_before = Pt(sb)
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.keep_with_next = True


def add_page_numbers():
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)


def line_numbers():
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), "1")
    ln.set(qn("w:restart"), "continuous")
    sec._sectPr.append(ln)


add_page_numbers()
line_numbers()


def para(text, bold=False, italic=False, size=None, align=None, space_after=None, keep=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def heading(text, level=1):
    p = doc.add_heading(text, level=level)
    return p


def bullets(items):
    for t in items:
        p = doc.add_paragraph(t, style="List Bullet")
        p.paragraph_format.space_after = Pt(2)


def table(caption, header, rows, widths=None, note=None, size=9):
    cap = para(caption, bold=True, size=10, space_after=3, keep=True)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = doc.styles["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(size)
        c.paragraphs[0].paragraph_format.line_spacing = 1.0
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(size)
            cells[i].paragraphs[0].paragraph_format.line_spacing = 1.0
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    if note:
        para(note, italic=True, size=9, space_after=8)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(fname, caption, width_cm=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(os.path.join(FIG, fname), width=Cm(width_cm))
    para(caption, size=9.5, space_after=10)


# ----------------------------------------------------------------------------- title page
para("Rebuilding a missing density log in an unseen formation: an error budget, what reduces it, and what it does to net reservoir",
     bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
para("Bagus Sapto Mulyatno (a), Sibgha Alfirdausi Rambe (a)", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("(a) Department of Geophysical Engineering, Faculty of Engineering, Universitas Lampung, Jl. Prof. Dr. Soemantri "
     "Brojonegoro No. 1, Gedong Meneng, Rajabasa, Bandar Lampung 35145, Indonesia", italic=True, size=10,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("Corresponding author: Bagus Sapto Mulyatno, Department of Geophysical Engineering, Faculty of Engineering, "
     "Universitas Lampung, Bandar Lampung 35145, Indonesia. E-mail: bagus.sapto@eng.unila.ac.id. "
     "ORCID: https://orcid.org/0009-0008-1106-9616. SINTA ID: 6125306.", size=10,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)

HIGHLIGHTS = [
    "Median density error was higher in an unseen formation for every model and set.",
    "Random-row validation reported 0.057 g/cm3 where an unseen formation gave 0.103.",
    "Two to four wells from the target formation closed about half of the gap.",
    "A density-neutron prior in the loss never reduced error at any positive weight.",
    "Net reservoir error was 3.3 to 4.1 m of 73 m and depends on the cut-off definition.",
]
heading("Highlights")
for h in HIGHLIGHTS:
    assert len(h) <= 85, (len(h), h)
bullets(HIGHLIGHTS)

ABSTRACT = (
    "Bulk density (RHOB) logs are missing in many older wells, and models trained on other wells are the usual remedy. "
    "Reported accuracy often comes from validation that keeps the target formation in the training data. We ask what "
    "error to expect when the target well lies in a different formation, what reduces it, and how it reaches porosity "
    "and net reservoir. Using public North Sea logs (FORCE 2020), we tested Gardner, Ridge, random forest, gradient "
    "boosting and neural network models on 35 primary, 281 broad and 71 confirmation well-formation units, under an "
    "analysis plan frozen before the full experiments. Median error was 0.06 to 0.08 g/cm3 within a formation and 0.08 "
    "to 0.11 g/cm3 across formations, which is 4.6 to 6.5 percentage points of porosity. A random-row split gave 0.057 "
    "g/cm3 for gradient boosting where an unseen formation gave 0.103. Adding two to four wells from the target "
    "formation closed about half of the gap. A density-neutron prior in the loss did not lower error at any positive "
    "weight, input-only shift scores did not predict which wells would degrade, and conformal intervals calibrated "
    "within a formation covered 0.78 to 0.85 of points elsewhere instead of 0.90. Net reservoir thickness differed from "
    "the log-based value by a median of 3.3 to 4.1 m across formations, with tail errors up to 93 m and an 18 m shift "
    "between cut-off definitions in one checked well. We close with a checklist for using reconstructed density logs."
)
assert len(ABSTRACT.split()) <= 250, len(ABSTRACT.split())
heading("Abstract")
para(ABSTRACT)
para("Keywords: bulk density; well log reconstruction; formation shift; validation; net reservoir; machine learning",
     space_after=10)

# ----------------------------------------------------------------------------- 1 Introduction
heading("1. Introduction")
para("Density logs feed porosity, seismic calibration and rock-property models, yet many older wells have none, or have "
     "one damaged by borehole conditions. The common fix is to predict bulk density (RHOB) from logs that exist, usually "
     "gamma ray (GR), neutron porosity (NPHI) and sonic transit time (DTC), with a model trained on other wells. Papers "
     "on this problem report low errors. Our concern is what those numbers promise a geoscientist who must fill a "
     "missing log in a well that sits in a formation the model has not seen.")
para("Three observations motivate the study. First, many reconstruction studies validate on random splits, or on wells "
     "from the same block and formation (Li et al., 2026; Akmal and Pyrcz, 2025; Feng et al., 2026). In other fields, "
     "random splits are known to flatter models when neighbouring samples share structure, and blocked validation is "
     "recommended when the goal is prediction to new conditions (Roberts et al., 2017; Meyer et al., 2018; Valavi et al., 2019; Ploton et al., 2020; Wadoux et al., 2021; Wang et "
     "al., 2023). Second, physics-based priors are often proposed to make learned models robust, but a prior that is "
     "poorly specified can hurt (Karpatne et al., 2017; Shao et al., 2024; Sun et al., 2026). Third, transfer across basins has begun to be "
     "tested, though mostly for lithology or porosity and rarely with per-well statistics (Koeshidayatullah et al., "
     "2026; Koshkarov et al., 2026; Emery et al., 2022).")
para("What is missing for a practitioner is a number and a procedure: how much worse is the reconstruction in a new "
     "formation, in density units and in porosity units; which of the usual remedies help; and what the error does to "
     "the quantity people actually use, net reservoir thickness. This paper answers those questions with a "
     "formation-level evaluation of five models on public data, three evidence sets of increasing size, and a code "
     "base that reproduces every number. Our contributions are:")
bullets([
    "An error budget for RHOB reconstruction within and across formations, in g/cm3 and in porosity percentage points, "
    "with per-well statistics and a confirmation run on 19 wells never used during development.",
    "A direct comparison of validation schemes (random rows, leave one well out, spatial cluster blocking, other "
    "formation) on the same wells, which shows where the optimism of common validation comes from.",
    "Tests of four remedies or safeguards: more training formations and model choice, a few wells from the target "
    "formation, a density-neutron physics prior, and uncertainty estimates (input-only shift scores and conformal "
    "intervals).",
    "The effect of reconstruction error on net reservoir thickness, including its sensitivity to the cut-off definition.",
])
para("We do not claim that cross-formation transfer is new, that physics-informed learning fails in general, that the "
     "results hold for other basins, or that the net reservoir numbers indicate hydrocarbons. The physics prior we "
     "tested is one specific density-neutron line. Analyses that were not part of the frozen plan are labelled "
     "exploratory throughout.")

# ----------------------------------------------------------------------------- 2 Related work
heading("2. Related work")
para("Li et al. (2026) reconstruct density with gradient boosting and a smoothness penalty on ten wells from one block "
     "and one formation, validated leave one well out, with per-well MAE of 0.019 to 0.027 g/cm3. They state that "
     "cross-block and cross-formation tests were not possible for lack of independent data. Akmal and Pyrcz (2025) "
     "combine a physical model of sonic velocity with a learned discrepancy term, but evaluate on synthetic data with a "
     "random 80/20 split. Feng et al. (2026) impute eight logs, density among them, with a conditional diffusion model "
     "in one depression, masking gaps inside curves rather than whole curves. Park et al. (2026) predict shear slowness "
     "under four missing-log scenarios on six Volve wells, with lithology as an extra input; the target is not density.")
para("On physics priors, Shao et al. (2024) add mechanistic constraints to networks for reservoir parameters and "
     "conclude that such terms do not always improve performance and must be weighted against data quality. Sun et al. "
     "(2026) regularize a porosity and shale model with a velocity constraint and find in an ablation that the "
     "regularization matters less than core calibration at high missing fractions. Lu et al. (2026) use mass-balance "
     "and Kozeny-Carman constraints in a graph-attention classifier for lithology, with eight training and two "
     "validation wells. The general idea of physical constraints as training-time regularization goes back to Raissi et "
     "al. (2019).")
para("For transfer, Emery et al. (2022) trained gradient boosting on FORCE 2020 wells and tested on wells from Canada "
     "and northwest Australia, reporting an R2 of 0.76 for density against 0.60 for Gardner's relation. "
     "Koeshidayatullah et al. (2026) apply a pretrained time-series model to logs from a Groningen gas field and test "
     "it, without retraining, on North Sea wells (density MAE 0.05 g/cm3), but the task is forecasting a curve from its "
     "own history. Koshkarov et al. (2026) pretrain with petrophysical losses and test transfer from FORCE 2020 to 11 "
     "Kansas wells, for lithology and porosity, with tests across seeds rather than wells.")
para("In the studies we read in full, we did not find density reconstruction evaluated across formations with "
     "well-level units, a misspecification test of a physics prior, and paired per-well statistics together. That is a "
     "statement about the papers we read, not a claim of priority.")

# ----------------------------------------------------------------------------- 3 Methods
heading("3. Data and methods")
heading("3.1 Data", 2)
para("The development pool is the FORCE 2020 training set of 98 wells (Bormann et al., 2020; NOLD 2.0, CC BY 4.0). Its "
     "leaderboard and hidden test files supplied 19 further wells, which served only as a confirmation set. Kansas Geological "
     "Survey (KGS) logs from 313 wells (Kansas Geological Survey, n.d.) give a descriptive check in a different basin; their units and neutron and "
     "matrix conventions were not harmonized, and the Kansas split was not spatial. RealPore core data (GeoProvider, "
     "2021; CC BY 4.0, version 1) were used only for a core-to-log depth shift check. The target is RHOB (g/cm3); the "
     "predictors are GR, NPHI and DTC; the error metric is mean absolute error (MAE) per test well and formation.")
para("A row was removed if depth, GR, NPHI, DTC or RHOB was missing or equal to the -999.25 null value, if a value "
     "fell outside its physical range (RHOB 1.5 to 3.2 g/cm3, NPHI -0.05 to 0.8, DTC 40 to 200 microseconds per foot, GR "
     "0 to 400 gAPI), or if |DRHO| exceeded 0.15 g/cm3 or |DCAL| exceeded 1.5 in. Missing DRHO and DCAL values were "
     "kept. Quality control retained 666,753 of 716,946 valid rows (93%). The same row mask applies to every model. A "
     "sensitivity run without the mask left the pattern unchanged: the median cross-formation minus within-formation "
     "difference was +0.024 (Ridge), +0.033 (HGB) and +0.041 g/cm3 (MLP), against +0.022, +0.036 and +0.042 with the mask.")
heading("3.2 Evidence sets and splits", 2)
para("A unit is one test well in one formation. Wells were grouped by complete-linkage clustering of mean coordinates at "
     "a 20 km threshold, fixed before analysis. For test well h in formation F, within-formation training used rows of F "
     "from wells outside h's cluster; cross-formation training used rows of other formations from wells outside h's "
     "cluster. Each test unit needed at least 500 rows after quality control, and each training family was capped at "
     "2,000 rows per wellbore family (grouping sidetracks sharing a base well name via the prefix pattern \\d+/\\d+-\\d+) by deterministic sampling (seed 1). Scaling statistics (robust median and interquartile range) came from the training rows only.")
table("Table 1. Evidence sets.",
      ["Set", "Units", "Wells", "Formations", "Cross-formation source", "Role"],
      [["Primary", "35 (Sognefjord 12, Statfjord 23)", "31", "2", "The other formation", "Frozen plan; Sognefjord exploratory"],
       ["Broad", "281", "87", "20", "All other formations pooled", "Replication, one seed"],
       ["Confirmation", "71", "19", "20", "All other formations pooled", "Single run, never seen in development"],
       ["Kansas KGS", "313 wells", "313", "none", "FORCE-trained models", "Descriptive, different basin"]],
      widths=[2.4, 3.6, 1.4, 2.4, 3.2, 3.6],
      note="The Sognefjord units fall in five spatial clusters, below the six the plan required, so Sognefjord inference is exploratory. Broad and Confirmation each span 20 formations, but not the identical 20 (Broad excludes Sognefjord because it has five clusters < 6; Confirmation includes both Sognefjord and Statfjord).")
figure("F1_peta_split.png",
       "Figure 1. Well locations and split scheme. (a) Gray: the 98 FORCE training wells. Black crosses: the 19 confirmation "
       "wells. Colored: the 35 primary units (Sognefjord 12, Statfjord 23; 31 wells). Scale bar 20 km. (b) Sketch of the "
       "split: for test well h, wells inside its 20 km cluster are removed before training.", 14.5)
heading("3.3 Models", 2)
para("All models use the same three inputs. The baselines are the training median and the Gardner relation, "
     "rho = a (10^6 / DTC)^b (Gardner et al., 1974), fitted on the training rows. Ridge regression (alpha = 1) works on median/IQR-scaled inputs. "
     "The random forest has 200 trees with a minimum leaf size of 5. Gradient boosting (HGB) uses 300 iterations and a "
     "learning rate of 0.05. The multilayer perceptron (MLP) has two hidden layers of 64 units with SiLU activation, is "
     "trained with Adam (learning rate 0.002, weight decay 0.0001, batch size 1024, 40 epochs), and reports the average of "
     "per-seed test MAEs across three seeds (not prediction ensembling; downstream net-reservoir checks use seed 0). We used scikit-learn (Pedregosa et al., 2011) and PyTorch (Paszke et al., 2019).")
para("Two physics-informed variants add a penalty lambda times the mean squared distance between the prediction and "
     "a density-neutron line to the MLP loss. In PI-A the line is rho = rho_m - NPHI (rho_m - rho_f), with NPHI clipped "
     "to 0 to 0.45, rho_m = 2.65 and rho_f = 1.00 g/cm3, values set before testing. In PI-B the line is an ordinary-least-squares fit on the "
     "training rows of the form rho ~ a + b * NPHI + c * (NPHI * GR / 100), with NPHI clipped to 0 to 0.45. The weight lambda was chosen from 0, 0.1, 1 and 10 by inner three-fold spatial cross-validation on "
     "the training data. A stress test crossed rho_m in 2.55, 2.65, 2.75 and 2.85 with lambda in 0.1, 1 and 10.")
heading("3.4 Statistics", 2)
para("Differences are paired within unit. We use two-sided Wilcoxon signed-rank tests, Holm correction across the "
     "primary confirmatory family (H1, H3 and H4: 8 tests in primary, 10 in broad; Holm, 1979), and 95% confidence intervals for the median from a hierarchical bootstrap that "
     "resamples (formation, 20 km cluster) pairs and then units within them (2,000 replicates; Saravanan et al., 2020). The analysis "
     "plan was written and frozen in the project repository on 28 October 2026, before the full experiments; it was not "
     "filed with an external registry, and a pilot on a few wells came first. Deviations are logged in the repository. "
     "The one that matters here: the confirmation script resampled units instead of clusters and wells. We report its "
     "intervals as the primary ones and add the hierarchical version as a post hoc sensitivity check.")
heading("3.5 Analyses outside the frozen plan", 2)
para("Six analyses were added after the plan and are marked exploratory: the run without the quality-control mask, the "
     "comparison of validation schemes, the paired comparison of models inside the cross-formation condition, the "
     "hierarchical re-bootstrap of the confirmation set, split conformal intervals (Angelopoulos and Bates, 2023; 90% "
     "target, pooling three-fold spatial GroupKFold out-of-fold absolute residuals inside the formation via the empirical 0.90 row quantile without the finite-sample (1+1/n) correction), and a test of log10 deep resistivity as an extra input. "
     "In the validation comparison, the random-row scheme trains on all wells of the formation plus a random 80% of "
     "the test well's rows and tests on the remaining 20%; leave one well out drops the test well and keeps its "
     "neighbours. Both use the same model settings and the same 35 primary units.")
heading("3.6 Net reservoir and core checks", 2)
para("Porosity is quartz-equivalent PHIT = clip[(2.65 - rho)/1.65, 0, 0.45] (Asquith and Krygowski, 2004). Shale volume is linear in GR "
     "between the 5th and 95th percentiles of the training rows, kept as a frozen consistency convention across formations (nonlinear Jurassic corrections such as Larionov or Clavier were not applied). Because those GR percentiles come from the training "
     "formation, the reference log-based net thickness on the same test wells shifts slightly between within-formation "
     "(median 65.7 m) and cross-formation evaluations (median 72.5 m when trained on Sognefjord and evaluated on Statfjord; 49.4 m when trained "
     "on Statfjord and evaluated on Sognefjord). Because QC-dropped bad-hole rows are excluded before multiplying row count by median depth step, this metric measures QC-retained thickness rather than continuous stratigraphic thickness. A sample is net reservoir when PHIT is at least 0.10 "
     "and Vsh is at most 0.40. These definitions were frozen before testing, and the reference is net thickness "
     "computed from the measured RHOB, which checks consistency and says nothing about hydrocarbons. Because PHIT "
     "divides by 1.65, a density error of 0.10 g/cm3 corresponds to about 6.1 percentage points of porosity. For core "
     "(GeoProvider, 2021), we searched shifts of -8 to +8 m in 0.25 m steps for the maximum correlation between "
     "core-derived and log density, with block-bootstrap intervals, and kept wells with a clear peak.")

# ----------------------------------------------------------------------------- 4 Results
heading("4. Results")
heading("4.1 An error budget for new formations", 2)
para("On every evidence set and for every model, the median MAE was higher when the training data came from other "
     "formations (Table 2). On the primary set the median rose by 0.016 (Gardner), 0.022 (Ridge), 0.033 (RF), 0.036 "
     "(HGB) and 0.042 g/cm3 (MLP), with Holm-adjusted p of 10^-4 or less for the four models of the first hypothesis (Figure 2). The broad set, with sources "
     "pooled over many formations, gave smaller increases of 0.004 to 0.011 g/cm3 in the same direction (Holm-adjusted "
     "p < 0.001). On the confirmation set the median increase was 0.021 g/cm3 for Ridge (95% CI 0.011 to 0.032), 0.013 "
     "for the MLP (0.005 to 0.024), 0.006 for random forest (-0.0004 to 0.018) and 0.004 for HGB (-0.0003 to 0.017). "
     "The hierarchical bootstrap gave the same picture: Ridge 0.011 to 0.033, MLP 0.005 to 0.023, and HGB and random "
     "forest touching zero (-0.001 to 0.018). The share of units that got worse was 82% (Ridge), 70% (MLP), 61% "
     "(random forest) and 59% (HGB). So the direction is consistent across every model, with confirmation 95% "
     "intervals excluding zero for Ridge and the MLP and touching zero for HGB and random forest, while the size "
     "depends on the model and on how many formations feed the training pool.")
para("In practical terms, a well in an unseen formation should be expected to carry a median error of 0.08 to 0.11 "
     "g/cm3 on the larger sets, or 4.6 to 6.5 percentage points of porosity, against 0.06 to 0.08 g/cm3 inside its own "
     "formation. The spread between wells is wide: the interquartile range of per-unit MAE across formations was 0.04 to 0.06 g/cm3; HGB reached 0.35 g/cm3 on the primary set (Figure 3), while worst single-unit cross-formation MAEs across all models and sets reached 0.41 (RF primary; Ridge broad) and 0.43 g/cm3 (Gardner broad).")
table("Table 2. Median per-unit MAE (g/cm3) within and across formations, and the share of units that were worse across "
      "formations. Quartz-equivalent porosity = MAE / 1.65 (illustrative across non-clastic/shale formations in Broad and Confirmation).",
      ["Set", "Model", "Within", "Across", "Across, porosity (pp)", "Units worse across"],
      [["Primary (35)", "Gardner", "0.079", "0.094", "5.7", "77%"],
       ["", "Ridge", "0.069", "0.088", "5.4", "77%"],
       ["", "HGB", "0.070", "0.103", "6.2", "91%"],
       ["", "Random forest", "0.071", "0.102", "6.2", "91%"],
       ["", "MLP", "0.067", "0.097", "5.9", "83%"],
       ["Broad (281)", "Gardner", "0.072", "0.103", "6.2", "73%"],
       ["", "Ridge", "0.064", "0.083", "5.0", "68%"],
       ["", "HGB", "0.067", "0.076", "4.6", "58%"],
       ["", "Random forest", "0.070", "0.081", "4.9", "61%"],
       ["", "MLP", "0.061", "0.078", "4.7", "62%"],
       ["Confirmation (71)", "Gardner", "0.080", "0.107", "6.5", "68%"],
       ["", "Ridge", "0.070", "0.099", "6.0", "82%"],
       ["", "HGB", "0.064", "0.079", "4.8", "59%"],
       ["", "Random forest", "0.067", "0.081", "4.9", "61%"],
       ["", "MLP", "0.066", "0.089", "5.4", "70%"]],
      widths=[3.0, 3.0, 2.0, 2.0, 3.4, 3.0],
      note="Source: hasil/ringkasan_praktis_anggaran.csv (script 15). Across = other formation (primary) or all other "
           "formations pooled (broad, confirmation).")
figure("F3_forest_H1.png",
       "Figure 2. Median increase in MAE when training on other formations instead of the same formation (cross minus "
       "within), with 95% confidence intervals, for the primary (top), broad (middle) and confirmation (bottom) sets. "
       "Confirmation intervals come from the confirmation script, which resampled units.", 14.5)

heading("4.2 Where the optimism of common validation comes from", 2)
para("On the 35 primary units, we trained Ridge and HGB under four schemes (Figure 3). A random split of rows gave a "
     "median MAE of 0.057 g/cm3 for HGB. Leaving out the whole test well gave 0.066, blocking its 20 km cluster gave "
     "0.070, and training on the other formation gave 0.103. For HGB the other-formation error was 1.8 times the "
     "random-row error, and every one of the 35 units was worse across formations than under random rows (median "
     "difference 0.050 g/cm3). Ridge was much less sensitive to the scheme: 0.069 under random rows against 0.088 "
     "across formations, a factor of 1.3. Two details are worth stating. Random rows flattered only the flexible model "
     "(HGB median 0.011 g/cm3 lower than with cluster blocking, with 89% of units worse under blocking; Ridge 0.001). "
     "And cluster blocking made no difference compared with simply leaving one well out (median difference 0.000 for "
     "both models). Within these data, the formation change, not the distance between wells, is what a standard "
     "validation misses.")
figure("F13_tangga_validasi.png",
       "Figure 3. MAE per test unit under four validation schemes for Ridge and HGB (35 primary units). Horizontal lines "
       "and printed values are medians. This analysis was not part of the frozen plan.", 14.0)

heading("4.3 Model choice and training diversity", 2)
para("Which model is best depends on what the training pool contains (Table 3, exploratory; harmonized (formation, cluster) hierarchical bootstrap). With a single source "
     "formation (the primary pair), Ridge was not beaten by any model: the median of Ridge minus "
     "HGB was -0.008 g/cm3 (-0.022 to -0.001), and the other contrasts overlapped zero. Gardner's "
     "two-parameter relation was not clearly worse there. With sources pooled over many formations, flexible "
     "models gained modestly: on the broad set the MLP beat Ridge by 0.004 g/cm3 (0.002 to 0.007) with HGB at 0.005 (-0.0003 to 0.008), and on the "
     "confirmation set HGB gained 0.008 (0.005 to 0.012), MLP 0.007 (0.002 to 0.010), and random forest 0.005 (0.001 to 0.011). Gardner was clearly worse "
     "than Ridge on the broad set (-0.016, -0.021 to -0.011) and confirmation set (-0.014, -0.022 to -0.001). Separately, within formations (the registered H2 comparison; not shown in Table 3), the formal equivalence test against "
     "Ridge with a margin of 0.005 g/cm3 failed on both the primary and confirmation sets, because the upper bounds "
     "of the within-formation intervals (0.007 to 0.010 and 0.005 to 0.009) exceeded the margin. The advantage of flexible models is "
     "therefore small, at most a few thousandths of a g/cm3, and it is not shown to be absent. The simple rule that "
     "'flexible models break under shift' is not supported either: pooled-source HGB had the lowest across-formation "
     "error in the confirmation set.")
table("Table 3. Paired comparison across formations, Ridge minus other model (positive = Ridge worse), median "
      "difference in g/cm3 with 95% (formation, 20 km cluster) hierarchical bootstrap interval. Exploratory.",
      ["Contrast", "Primary (35)", "Broad (281)", "Confirmation (71)"],
      [["Ridge - Gardner", "-0.005 (-0.010, 0.008)", "-0.016 (-0.019, -0.012)", "-0.014 (-0.022, -0.001)"],
       ["Ridge - HGB", "-0.008 (-0.022, -0.001)", "0.005 (-0.0003, 0.008)", "0.008 (0.005, 0.012)"],
       ["Ridge - random forest", "-0.010 (-0.027, 0.002)", "-0.001 (-0.004, 0.003)", "0.005 (0.001, 0.011)"],
       ["Ridge - MLP", "-0.005 (-0.020, 0.001)", "0.004 (0.002, 0.007)", "0.007 (0.002, 0.010)"]],
      widths=[3.6, 4.0, 4.0, 4.0],
      note="Source: hasil/ringkasan_praktis_berpasangan.csv and hasil/out_ringkasan_praktis.txt (script 15; harmonized (formation, 20 km cluster) hierarchical bootstrap matching scripts 03 and 13).")

heading("4.4 A few wells from the target formation", 2)
para("We added k whole wells of the target formation, drawn from outside the test cluster, to the cross-formation "
     "training set, with k = 0, 1, 2, 4 and 8 and three random draws (Table 4, Figure 4). For Statfjord targets (23 "
     "wells) the MAE fell steadily for all three models. Two wells closed 38 to 48% of the gap between the "
     "cross-formation and the within-formation error, four wells closed 49 to 61%, and eight closed 62 to 79%. For "
     "Sognefjord targets (12 wells, exploratory), two wells closed 64% of the gap for the MLP and 51% for HGB, while "
     "Ridge gained little (24% at k = 2). At k = 8 only seven of the 12 Sognefjord targets had enough wells outside their cluster, so we "
     "do not interpret that column. For a user who can borrow or acquire a handful of density logs in the new formation, "
     "this is the cheapest improvement we found.")
table("Table 4. Mean MAE (g/cm3) for Statfjord targets (23 wells) after adding k wells of the target formation; "
      "percentage of the cross-to-within gap closed in brackets.",
      ["Model", "k = 0", "k = 1", "k = 2", "k = 4", "k = 8", "Within"],
      [["Ridge", "0.1009", "0.0951 (20%)", "0.0867 (48%)", "0.0829 (61%)", "0.0776 (79%)", "0.0713"],
       ["HGB", "0.1018", "0.0947 (21%)", "0.0892 (38%)", "0.0855 (49%)", "0.0810 (62%)", "0.0685"],
       ["MLP", "0.1039", "0.0936 (28%)", "0.0880 (44%)", "0.0829 (58%)", "0.0788 (70%)", "0.0679"]],
      widths=[2.0, 2.0, 2.6, 2.6, 2.6, 2.6, 1.8],
      note="Source: hasil/sample_efficiency.csv. Gap = k = 0 MAE minus the within-formation MAE of the same model.")
figure("F6_sample_efficiency.png",
       "Figure 4. MAE against the number of target-formation wells added (mean over wells, with standard error). Dashed "
       "lines are the within-formation means of the same models.", 14.5)

heading("4.5 A density-neutron prior in the loss", 2)
para("The prior never helped (Figure 5). With the weight chosen by inner validation, lambda was 0 in 19 of 20 "
     "within-formation cluster folds (18 of 20 for PI-B), so within formations PI-A matched the MLP in nearly all units. "
     "Across formations, however, inner validation inside the source formation selected lambda = 0.1 in 13 of 20 cluster "
     "folds for both PI-A and PI-B (13 of 15 Statfjord target folds trained on Sognefjord), and the selected-weight prior "
     "was worse than the MLP by a median of 0.0015 g/cm3 (0.0000 to 0.0060; Holm-adjusted p = 0.0009; PI-B median 0.0000, 0.0000 to 0.0102, Holm-adjusted p = 0.0009), a borderline "
     "harmful result. At fixed weights on the broad set, the within-formation penalty was +0.005 g/cm3 (0.002 to 0.009) "
     "at lambda = 0.1, +0.076 at 1 and +0.177 at 10; across formations the fixed-weight penalties were +0.007 (0.004 to "
     "0.011), +0.078 and +0.160. Calibrating "
     "the line on the training rows (PI-B) gave the same pattern. The stress test did not support the idea that the "
     "damage comes mainly from a wrong matrix density: across formations at lambda = 1, textbook rho_m = 2.65 hurt (+0.019, CI 0.012 to 0.045, p = 0.010), "
     "while rho_m = 2.75 (+0.014, CI -0.004 to 0.024, p = 0.067) and 2.85 (+0.015, CI -0.003 to 0.024, p = 0.104) had point estimates in the same harmful direction though their intervals touched zero; all rho_m values degraded significantly at lambda = 10 (+0.044 to +0.074, p < 10^-4). "
     "Petrophysically, North Sea Sognefjord sandstones can exhibit gas/hydrocarbon crossover, mica, and calcite-cemented stringers, while Statfjord fluvial deposits mix clean sands with mudstones, coals, kaolinite, and siderite—all of which pull measured (NPHI, RHOB) pairs off a single clean-quartz line. A separate diagnostic "
     "regression on NPHI alone barely beat the training median in Sognefjord (MAE 0.148 against 0.145 g/cm3; logged in project notes), reinforcing that the line itself is a weak description of these rocks, whatever its constants. Our "
     "result concerns this prior; other physical constraints may behave differently.")
figure("F4_prior_fisika.png",
       "Figure 5. Effect of the density-neutron prior relative to the MLP with lambda = 0 (positive = worse). (a) Median "
       "difference in MAE for lambda = 0.1, 1 and 10 with 95% intervals, primary and broad sets. (b, c) Primary-set "
       "median difference over rho_m and lambda, within (b) and across (c) formations.", 14.5)

heading("4.6 Can the reconstruction warn us when it will be wrong?", 2)
para("Input-only shift scores did not. For each unit we trained a classifier to separate the test well's inputs from "
     "the cross-formation training inputs and correlated its AUC with the loss in accuracy. Spearman correlations "
     "were 0.11 (Ridge), 0.34 (HGB), 0.33 (random forest) and 0.37 (MLP), and every 95% interval included zero. The "
     "target of 0.4 set in advance was not reached. On the larger broad set (n = 281, hasil/h6_shift_luas.csv), cross-formation Spearman correlations remained weak across all four models (0.111 to 0.161; all upper 95% bounds <= 0.287), confirming the null result. A second score, the within-formation AUC, correlated negatively "
     "with the Ridge degradation on the primary set (rho = -0.34, interval -0.57 to -0.04); that result is exploratory and has the "
     "opposite sign from what shift would predict.")
para("Conformal intervals calibrated inside the formation held their promise only there (exploratory). Nominal 90% "
     "intervals covered 0.90 (Ridge) and 0.91 (HGB) of points on average within the formation, though single wells "
     "ranged down to 0.64 to 0.72. Across formations the average fell to 0.85 for Ridge (worst well 0.47) and 0.78 for "
     "HGB (worst well 0.06; 10th percentile 0.56) (Figure 6). Exchangeability is violated by the shift (cf. Tibshirani et al., 2019; Barber et al., 2023), so the "
     "guarantee does not carry over, and local calibration wells are needed.")
figure("F10_konformal.png",
       "Figure 6. Coverage of 90% conformal intervals per unit for Ridge and HGB, within and across formations (35 "
       "units). The dashed line is the nominal 0.90. Exploratory analysis.", 14.0)

heading("4.7 What the error does to net reservoir", 2)
para("On the 31 wells of the primary set, the median absolute difference in net thickness between the predicted and the "
     "measured log was 2.1 to 3.0 m inside the formation and 3.3 to 4.1 m across formations, against reference "
     "thicknesses of about 66 and 73 m (Figure 7). The porosity MAE was 4.0 to 4.2 percentage points within and 5.3 to "
     "6.3 across formations, and the F1 score for net versus non-net samples was 0.95 to 0.96. These numbers are mild "
     "on average, but individual wells show a heavy tail: across formations, the 90th percentile of absolute net "
     "thickness error was 23.6 to 38.0 m across models, reaching +93.0 m in well 35/4-1 (reference 27.4 m against "
     "predicted 120.4 m for Ridge, F1 = 0.37; +68.9 to +85.9 m across the other models) and +75.7 m in well 34/8-7 R "
     "(reference 3.3 m against predicted 79.0 m for Ridge, F1 = 0.08). Moreover, the definition of net reservoir matters "
     "more than the model. In well 25/5-1, which we inspected across software workflows, the Ridge model trained "
     "on the other formation overestimated net thickness by 22.3 m under our frozen definition (PHIT, with Vsh from the "
     "training gamma ray), but by only about 4 m under the default workflow of Interactive Petrophysics 2026, which we used for "
     "checking (effective porosity, formation-based gamma ray). Thickness is steep in the cut-off whenever many "
     "samples sit near 0.10 in porosity. The package reproduced our frozen definition on all 35 units "
     "(279 of 280 comparisons identical; one 0.15 m difference from rounding at a threshold), so the gap reflects "
     "definitions, not software.")
figure("F8_dampak_net_reservoir.png",
       "Figure 7. Net reservoir impact under the frozen definition: (a) absolute error in net thickness (m) and (b) "
       "porosity MAE (percentage points), within and across formations, 35 units from 31 wells. The reference is the "
       "log-based net, not hydrocarbon evidence.", 14.5)

heading("4.8 Other checks", 2)
para("In Kansas, models trained on FORCE gave a mean MAE of 0.106 to 0.107 g/cm3 for Ridge, HGB, random forest and the MLP "
     "across 313 wells, against 0.088 to 0.099 for five-fold references trained inside Kansas (a rise of 8.8 to 21.5%); the corresponding median MAEs were 0.096 to 0.099 cross-basin against 0.074 to 0.085 within Kansas (a rise of 15.6 to 29.9%). "
     "Gardner gave mean 0.136 (median 0.126) and the median baseline mean 0.184 (median 0.178). These figures are descriptive. For core, a depth shift "
     "between core and log was identifiable in 24 of 39 wells and ranged from -0.5 to 4.0 m (median 1.62 m), so no "
     "single correction applies. On seven wells (within-formation predictions only), the log and the core density differed by 0.091 g/cm3, more than the "
     "difference between the model and the log (0.072 to 0.097), so core data could not rank the models at this "
     "precision.")
para("One exploratory feature test is worth reporting (mean MAE on the non-null RDEP subset). Adding log10 of deep resistivity improved HGB by about 17 to "
     "18% (0.0756 to 0.0628 within, 0.1163 to 0.0959 across formations), but made Ridge worse across formations "
     "(0.0990 to 0.1158). Removing DTC raised the error to 0.115 to 0.23 g/cm3 for all models, so sonic transit time is "
     "the input that matters most. The resistivity result was not tested on the confirmation wells.")
table("Table 5. Status of the hypotheses in the frozen plan.",
      ["Hypothesis", "Outcome"],
      [["H1: error is higher across formations (four models)", "Confirmed in direction on all sets; interval touches zero for HGB and random forest on the confirmation set"],
       ["H2: nonlinear models are not better than Ridge by more than 0.005 g/cm3 (within formations)", "Not shown: upper bounds exceed the margin (0.007-0.010 primary; 0.005-0.009 confirmation); differences are small"],
       ["H3: the physics prior equals the MLP within the formation", "Met only because lambda = 0 was usually selected"],
       ["H4: the physics prior differs from the MLP across formations", "Borderline, in the harmful direction"],
       ["H5: a wrong matrix density, with a large weight, harms", "Not supported as stated: all matrix densities hurt"],
       ["H6: input-only shift scores correlate with degradation (rho at least 0.4)", "Not supported"],
       ["H7: more target wells lower the error monotonically", "Supported for Statfjord; Sognefjord exploratory"]],
      widths=[7.5, 9.0])

# ----------------------------------------------------------------------------- 5 Discussion
heading("5. Discussion: using a reconstructed density log")
para("Several of our results are negative, and we think they are the useful part. A reader choosing how to fill a "
     "missing density log in a new area needs to know what not to trust as much as what to do. Table 6 collects the "
     "findings as a short checklist with the strength of the evidence.")
table("Table 6. Checklist for reconstructing RHOB in a well from an unseen formation.",
      ["Step", "What the data support", "Evidence"],
      [["1. Set expectations", "Median error of 0.08 to 0.11 g/cm3, or about 5 to 6.5 percentage points of porosity, "
        "against 0.06 to 0.08 g/cm3 inside the formation. Convert density error to porosity by dividing by 1.65.",
        "Frozen plan; confirmed on 19 unseen wells"],
       ["2. Validate by formation", "Hold out whole formations. Random rows gave 0.057 g/cm3 for HGB where an unseen "
        "formation gave 0.103, and leave one well out did not reveal the gap.", "Exploratory, 35 units"],
       ["3. Choose the model by the training pool", "With one source formation, Ridge is as good as any model we tried. "
        "With many pooled formations, MLP or HGB gain up to 0.008 g/cm3. Gardner alone is worse.",
        "Exploratory contrasts; gains small"],
       ["4. Add local wells", "Two to four density logs from the target formation close about half of the gap.",
        "Frozen plan (Statfjord); Sognefjord exploratory"],
       ["5. Keep the prior out of the loss", "The density-neutron line did not lower error at any positive weight.",
        "Frozen plan; 35, 281 units"],
       ["6. Do not rely on automatic warnings", "Input-only shift scores did not predict degradation, and "
        "within-formation conformal bands covered 0.78 to 0.85 instead of 0.90 elsewhere.",
        "Frozen plan (shift); conformal exploratory"],
       ["7. Report net reservoir with its definition", "Net thickness error was 3.3 to 4.1 m of about 73 m at the median "
        "(tail up to 93 m), and shifted from 22 m to 4 m in well 25/5-1 under a different cut-off definition.", "Descriptive, 31 wells"]],
      widths=[3.4, 9.0, 4.1])
para("Start with validation. A reported MAE of 0.057 g/cm3 for gradient boosting is not wrong, but it answers a "
     "question about interpolation inside a formation. The same model on the same wells gave 0.103 when asked to work "
     "in another formation. Blocking by 20 km mattered little here, unlike in many other settings: what changes between "
     "training and target is the rock and its stratigraphy, and distance is only a weak proxy for that. We therefore "
     "argue for validation that holds out formations, or that says plainly that it does not.")
para("The physics prior deserves a fairer reading than 'it failed'. Physics is attractive when data are thin, but the "
     "line we tested is too crude for the job: the neutron log alone barely improved on the training median, so pulling "
     "predictions toward the line adds bias. We read this as a warning that a prior needs its own validation, not as "
     "evidence against physics-informed learning. Inner validation switched the penalty off in 19 of 20 within-formation "
     "folds, yet still selected lambda = 0.1 in 13 of 20 cross-formation folds, showing that inner validation on a source "
     "formation does not reliably guard against a weak prior when transferring to an unseen formation. Local data were a "
     "much better use of effort, since four wells closed about half of the gap.")
para("Automatic warnings did not rescue us either. A practitioner might hope that a shift score or a conformal band "
     "would flag the wells at risk. Our score ranked wells poorly, and the conformal bands lost coverage where they were "
     "needed. The only reliable guard we found was real data from the new formation, such as a few cored or fully "
     "logged wells.")
para("Finally, the downstream numbers. A density error of 0.08 to 0.11 g/cm3 sounds small. In porosity it is 5 to 6.5 "
     "points, and net thickness turns on a cut-off at 10 points. On average the thickness error was a few metres in "
     "about 70, and the four models of the impact analysis differed by less than 1 m in median error. In well 25/5-1, though, the choice of "
     "definition moved the Ridge estimate by about 18 m. Anyone who reports net reservoir from a reconstructed log should "
     "show it under at least two reasonable definitions.")

# ----------------------------------------------------------------------------- 6 Limitations
heading("6. Limitations")
bullets([
    "Two formations carry the primary analysis. Sognefjord has five spatial clusters, below the six the plan required, "
    "so its results are exploratory. The broad set used one seed.",
    "The confirmation set has 19 wells. Units within a well are not independent, and the confirmation script resampled "
    "units. The hierarchical sensitivity run gave the same signs, but it is post hoc.",
    "The validation comparison, the model contrasts, the conformal intervals and the resistivity test were not in the "
    "frozen plan. They suggest, and do not confirm. The validation comparison covers only the 35 primary units and two "
    "models.",
    "The analysis plan was frozen in the repository, not in an external registry. A pilot preceded it, and the pilot "
    "had already shown a shift between Sognefjord and Statfjord, which led us to choose that pair. The broad and "
    "confirmation sets are the safeguard against that selection.",
    "We tested one physics prior of one form. Other constraints, such as density-sonic relations or porosity models with "
    "matrix and fluid terms, were not tested.",
    "The logs do not carry fluid information, so we cannot separate fluid effects on density and neutron readings. The "
    "net reservoir numbers are consistency checks against measured logs.",
    "Core data came from one source, the original core report was not available, and the core density could not "
    "discriminate between models.",
    "The Kansas comparison mixes units and conventions and is not spatially blocked. RealPore version 2 corrects "
    "values in the permeability data; we used version 1 and did not check whether version 2 changes the porosity "
    "values we used.",
    "Every result comes from one public North Sea dataset and one Kansas archive. We make no claim about other "
    "basins.",
])

# ----------------------------------------------------------------------------- 7 Conclusions
heading("7. Conclusions")
para("Reconstructing RHOB from GR, NPHI and DTC in an unseen formation costs 0.004 to 0.042 g/cm3 more at the median than "
     "inside the training formation, depending on the model and the training pool, with a median error of 0.08 to 0.11 g/cm3, or 5 to 6.5 percentage points of "
     "porosity. Validation that mixes rows of the target formation into training understates that error by up to a "
     "factor of 1.8 for gradient boosting. Two to four wells from the target formation recover about half of the loss, "
     "while a density-neutron prior in the loss, input-only shift scores and within-formation conformal bands did not "
     "help. Net reservoir thickness is only moderately sensitive to the model, but strongly sensitive to the cut-off "
     "definition. For practice, we recommend validating by formation, acquiring a few local wells, and reporting net "
     "reservoir under more than one definition. For research, the open questions are whether better physical priors "
     "survive the same test, and whether the pattern holds in other basins.")

# ----------------------------------------------------------------------------- back matter
heading("Data availability")
para("FORCE 2020 well logs are available from Zenodo (https://doi.org/10.5281/zenodo.4351156) under NOLD 2.0 and CC BY "
     "4.0. RealPore core data, version 1, are available from https://zenodo.org/records/4419060 under CC BY 4.0 "
     "(GeoProvider). Kansas LAS files are public at https://www.kgs.ku.edu/Magellan/Logs/index.html; the archive terms "
     "prohibit repackaging, so we do not redistribute them. The list of 313 KGS well identifiers is supplied as "
     "supplementary material (Supplementary_S1_KGS_Well_IDs.csv).")
heading("Code availability")
para("All analysis code is publicly available at https://github.com/CozyM3dia/rhob-cross-formation under the MIT license. "
     "An archival release with a Zenodo DOI will be added before publication [DOI to be added after Zenodo archiving].")
heading("CRediT authorship contribution statement")
para("Bagus Sapto Mulyatno: Conceptualization, Supervision, Project administration, Resources, Validation, Writing - review and editing. "
     "Sibgha Alfirdausi Rambe: Conceptualization, Methodology, Software, Data curation, Formal analysis, Investigation, Visualization, Writing - original draft, Writing - review and editing.")
heading("Declaration of competing interest")
para("The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.")
heading("Funding")
para("[To be completed by the authors. If none: This research did not receive any specific grant from funding agencies "
     "in the public, commercial, or not-for-profit sectors.]")
heading("Declaration of generative AI and AI-assisted technologies in the writing process")
para("During the preparation of this work the authors used Claude (Anthropic) to write analysis code, to draft and edit "
     "the manuscript text, and to summarize literature supplied by the authors. After using this tool, the authors "
     "reviewed and edited the content as needed and take full responsibility for the content of the published article. "
     "All figures were produced by the authors' analysis code from the data and were not created or altered with "
     "generative AI. [The authors must confirm this statement and check it against the journal's policy before submission.]")
heading("Acknowledgements")
para("[To be completed by the authors, if applicable.]")

heading("References")
REFS = [
    "Akmal, L., Pyrcz, M.J., 2025. Physics-based discrepancy modeling for well log imputation. Math. Geosci. 57 (7), "
    "1235-1264. https://doi.org/10.1007/s11004-025-10203-7",
    "Angelopoulos, A.N., Bates, S., 2023. Conformal prediction: a gentle introduction. Found. Trends Mach. Learn. "
    "16 (4), 494-591. https://doi.org/10.1561/2200000101",
    "Asquith, G., Krygowski, D., 2004. Basic Well Log Analysis, second ed. AAPG Methods in Exploration 16. American "
    "Association of Petroleum Geologists, Tulsa.",
    "Barber, R.F., Candes, E.J., Ramdas, A., Tibshirani, R.J., 2023. Conformal prediction beyond exchangeability. "
    "Ann. Stat. 51 (2), 816-845. https://doi.org/10.1214/23-AOS2276",
    "Bormann, P., Aursand, P., Dilib, F., Manral, S., Dischington, P., 2020. FORCE 2020 well log and lithofacies "
    "dataset for machine learning competition. Zenodo. https://doi.org/10.5281/zenodo.4351156",
    "Emery, D.J., Guarido, M., Russell, B., Trad, D., 2022. Machine learnings and lessons learned on improvements to Castagna's "
    "mudrock, Gardner's density, and Faust's velocity estimation. Second International Meeting for Applied Geoscience & Energy (IMAGE 2022). https://doi.org/10.1190/image2022-3749277.1",
    "Feng, C., Zhang, G.-Z., Feng, Z.-Y., Yu, J., Hu, M.-R., Ling, K.-G., 2026. Diffusion-IDEA: a conditional diffusion "
    "framework for well log imputation. Pet. Sci. 23 (8), 4717-4734. https://doi.org/10.1016/j.petsci.2026.05.001",
    "Gardner, G.H.F., Gardner, L.W., Gregory, A.R., 1974. Formation velocity and density - the diagnostic basics for "
    "stratigraphic traps. Geophysics 39 (6), 770-780. https://doi.org/10.1190/1.1440465",
    "GeoProvider, 2021. Porosity, permeability, rock type data from 1240 Norwegian exploration, appraisal and "
    "development wells, version 1. Zenodo. https://doi.org/10.5281/zenodo.4419060",
    "Holm, S., 1979. A simple sequentially rejective multiple test procedure. Scand. J. Stat. 6, 65-70. https://doi.org/10.2307/4615733",
    "Kansas Geological Survey, n.d. Digital wireline logs (LAS files). https://www.kgs.ku.edu/Magellan/Logs/index.html",
    "Karpatne, A., Atluri, G., Faghmous, J.H., Steinbach, M., Banerjee, A., Ganguly, A., Shekhar, S., Samatova, N., Kumar, V., 2017. "
    "Theory-guided data science: a new paradigm for scientific discovery from data. IEEE Trans. Knowl. Data Eng. 29 (10), 2318-2331. https://doi.org/10.1109/TKDE.2017.2720168",
    "Koeshidayatullah, A., Al-Fakih, A., Kaka, S.I., 2026. Toward basin-agnostic well log imputation and anomaly "
    "detection via a pre-trained time-series foundation model. Energy Geosci. 7 (2), 100536. "
    "https://doi.org/10.1016/j.engeos.2026.100536",
    "Koshkarov, Ye.Zh., Amirgaliyev, B.Ye., Mulesa, O., 2026. Physics-aware masked pretraining for cross-basin well log "
    "foundation models. Acad. Sci. J. Comput. Sci. 3 (359), 197-213. https://doi.org/10.32014/2026.2518-1726.459",
    "Li, Y., Guo, H., Gong, X., Liu, P., Hao, N., Meng, Y., 2026. Geologically-inspired and mutation-aware driven well "
    "log density reconstruction method for complex heterogeneous formations. PLOS ONE 21 (10), e0347378. "
    "https://doi.org/10.1371/journal.pone.0347378",
    "Lu, S., Ma, Y., Cong, L., Li, Z., Jiang, P., 2026. Identification of well logging data lithology based on "
    "physics-informed graph attention network. Int. J. Rock Mech. Min. Sci. 204, 106580. "
    "https://doi.org/10.1016/j.ijrmms.2026.106580",
    "Meyer, H., Reudenbach, C., Hengl, T., Katurji, M., Nauss, T., 2018. Improving performance of spatio-temporal machine "
    "learning models using forward feature selection and target-oriented validation. Environ. Model. Softw. 101, 1-9. https://doi.org/10.1016/j.envsoft.2017.12.001",
    "Park, J., Jeong, J., Holden, E.-J., 2026. Deep-learning-based hybrid model with iterative lithology constraints for "
    "the enhanced prediction of missing well-logs. Comput. Geosci. 209, 106106. "
    "https://doi.org/10.1016/j.cageo.2026.106106",
    "Paszke, A., Gross, S., Massa, F., et al., 2019. PyTorch: an imperative style, high-performance deep learning "
    "library. Adv. Neural Inf. Process. Syst. 32, 8024-8035.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., et al., 2011. Scikit-learn: machine learning in Python. J. Mach. Learn. "
    "Res. 12, 2825-2830.",
    "Ploton, P., Mortier, F., Rejou-Mechain, M., et al., 2020. Spatial validation reveals poor predictive performance of "
    "large-scale ecological mapping models. Nat. Commun. 11, 4540. https://doi.org/10.1038/s41467-020-18321-y",
    "Raissi, M., Perdikaris, P., Karniadakis, G.E., 2019. Physics-informed neural networks: a deep learning framework "
    "for solving forward and inverse problems involving nonlinear partial differential equations. J. Comput. Phys. "
    "378, 686-707. https://doi.org/10.1016/j.jcp.2018.10.045",
    "Roberts, D.R., Bahn, V., Ciuti, S., et al., 2017. Cross-validation strategies for data with temporal, spatial, "
    "hierarchical, or phylogenetic structure. Ecography 40 (8), 913-929. https://doi.org/10.1111/ecog.02881",
    "Saravanan, V., Berman, G.J., Sober, S.J., 2020. Application of the hierarchical bootstrap to multi-level data in "
    "neuroscience. Neuron Behav. Data Anal. Theory 3. arXiv:2007.07797",
    "Shao, R., Wang, H., Xiao, L., 2024. Reservoir evaluation using petrophysics informed machine learning: a case "
    "study. Artif. Intell. Geosci. 5, 100070. https://doi.org/10.1016/j.aiig.2024.100070",
    "Sun, W., Zhao, J., Peng, S., Huang, W., Li, H., 2026. Physically consistent joint prediction of porosity and shale "
    "volume via core-calibrated deep learning in well-consolidated sandstones. Sci. Rep. 16, 1737. "
    "https://doi.org/10.1038/s41598-025-31326-1",
    "Tibshirani, R.J., Barber, R.F., Candes, E.J., Ramdas, A., 2019. Conformal prediction under covariate shift, in: "
    "Adv. Neural Inf. Process. Syst. 32 (NeurIPS 2019), pp. 2530-2540.",
    "Valavi, R., Elith, J., Lahoz-Monfort, J.J., Guillera-Arroita, G., 2019. blockCV: an R package for generating spatially "
    "or environmentally separated folds for k-fold cross-validation of species distribution models. Methods Ecol. Evol. 10 (2), 225-232. https://doi.org/10.1111/2041-210X.13107",
    "Wadoux, A.M.J.-C., Heuvelink, G.B.M., de Bruin, S., Brus, D.J., 2021. Spatial cross-validation is not the right way to "
    "evaluate map accuracy. Ecol. Model. 457, 109692. https://doi.org/10.1016/j.ecolmodel.2021.109692",
    "Wang, J., Hopkins, L.M., Hallman, T.A., Robinson, W.D., Hutchinson, R.A., 2023. Cross-validation for geospatial data: "
    "estimating generalization performance in geostatistical problems. Trans. Mach. Learn. Res. https://openreview.net/forum?id=VgJhYu7FmQ",
]
for r in REFS:
    p = doc.add_paragraph(r)
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.first_line_indent = Cm(-0.8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    for run in p.runs:
        run.font.size = Pt(9.5)

doc.save(OUT)
print("saved", OUT, "| abstract words", len(ABSTRACT.split()))
