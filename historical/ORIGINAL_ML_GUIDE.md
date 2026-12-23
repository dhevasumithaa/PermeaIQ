# PAMPA pH 7.4 — staged ML project

This package rebuilds the original three notebooks into a reproducible research pipeline. The two supplied CSVs are included unchanged. The primary endpoint is **High (0) versus Low/Moderate (1)** PAMPA permeability. It is not absolute impermeability, clinical absorption, or oral bioavailability. No trained model or performance claim is shipped.

## 1. Recommended environment

Use **VS Code + Python 3.11 or 3.12 + Jupyter** if your laptop has sufficient RAM (16 GB preferred; 8 GB may be slow). CPU is sufficient; Mordred, Boruta and most current configurations are CPU-intensive. Free Google Colab or Kaggle can be used for fast mode, but cloud sessions can disconnect. Use GitHub for version control and sharing, not as a notebook runtime. GitHub Codespaces is a separate compute environment, if available.

### Windows (VS Code)
1. Extract the ZIP. Open the `PAMPA_Project` folder, not a notebook alone.
2. Install Python 3.11 or 3.12, and the VS Code Python and Jupyter extensions.
3. Open the terminal inside the folder and run:
   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\python.exe -m pip install --upgrade pip
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m ipykernel install --user --name pampa --display-name "Python (PAMPA)"
   ```
4. Open Stage 00. Select the `Python (PAMPA)` kernel. Skip the installation cell if installed in the terminal. Run import checks. Run subsequent notebooks in numeric order, cell by cell or Run All.
5. Mac/Linux: `python3.11 -m venv .venv`, then `./.venv/bin/python -m pip install -r requirements.txt` and `./.venv/bin/python -m ipykernel install --user --name pampa --display-name 'Python (PAMPA)'`.

### Google Colab
Upload the ZIP to Google Drive. In a fresh notebook, execute:
```python
from google.colab import drive
drive.mount('/content/drive')
from pathlib import Path
import zipfile, os
archive = '/content/drive/MyDrive/PAMPA_Project.zip'
with zipfile.ZipFile(archive) as z:
    z.extractall('/content/drive/MyDrive')
os.chdir('/content/drive/MyDrive/PAMPA_Project')
```
Extract **once** only; overwriting the folder later can reset config. Open each stage from Drive in Colab and run this cell at the top of **every notebook** (including after runtime restarts):
```python
from google.colab import drive
drive.mount('/content/drive')
%cd /content/drive/MyDrive/PAMPA_Project
```
Run Stage 00 install in each new runtime when needed; restart as instructed. Colab runtime versions change, so a clean Python 3.11/3.12 environment in VS Code is the reference. Persisting to Drive avoids losing outputs on disconnect. Do not use GPU by default. Free runtime limits and package versions may vary. See https://research.google.com/colaboratory/faq.html.

### Kaggle
Upload ZIP as a private dataset or attach it to a notebook; extract into `/kaggle/working` (not `/kaggle/input`, which is read-only). Use `%cd /kaggle/working/PAMPA_Project`. Install dependencies if internet is available and versions compatible. Export the outputs or save a notebook version with outputs before session termination. Reattach previous outputs if starting another session. For multi-notebook execution, VS Code or Drive-backed Colab is easier.

## 2. Configuration — read before running

- `config.py`: default `MODE='fast'` for a smoke workflow, **not final research results**. Three outer folds, two inner folds, three Optuna trials, RF importance proxy instead of Boruta, reduced balancing comparisons. `MODE='research'`: actual Boruta (prespecified keep-filtered fallback if no features are confirmed), 5 outer × 3 inner folds, 20 Optuna trials per model, fuller feature and balancing comparison. Increase trials only if resources permit. Outputs are separated into `outputs/fast` and `outputs/research`.
- `USE_MORDRED=True` by default. Set False only for an explicit RDKit-only debug experiment. Changing descriptor settings, seeds, feature selection, package versions or any training parameters requires a fresh run folder (rename existing folder for backup) and restart notebook kernels. Changing only external label evidence does not require retraining.
- `N_JOBS=2` limits per-model parallelism; adjust to available CPU/RAM. Do not run multiple notebooks simultaneously. CatBoost/LightGBM/XGBoost are CPU models here.
- **External labels:** primary CSV explicitly documents High=0. TDC PAMPA documentation says High=1 (https://tdcommons.ai/single_pred_tasks/adme/). The supplied external CSV does not establish its provenance or whether labels were flipped. Verify original reference rows and values (e.g. approved-drug source dataset, standardized SMILES/InChIKey mapping) before setting `EXTERNAL_LABEL_ENCODING='high_is_1'` or `'high_is_0'` and recording evidence. Do not choose by comparing resulting performance. Stage 09 intentionally stops if unconfirmed. You can still complete internal validation.
- Molecular curation, conservative acyclic grouping and independent calibration partitions change the counts and final feature set relative to the original notebook. Do not expect 38 features or the original reported metrics.
- Preprocessing and feature selection are trained inside each fold. No SMOTE on fingerprint bits. Nested tuning scores estimate model-specific tuning procedures; selecting the winning family from those scores adds selection optimism, so the locked holdout is the final internal assessment. Calibration and AD rules are frozen before test scoring. No model refitting on the holdout/external set.
- Class 1 is positive for AUROC/AUPRC/F1/recall. `P_high = 1 - P_low_moderate`. SHAP explains base-model class 1 output, not the calibrated probability. Conformal coverage is nominal under exchangeability, not guaranteed on unseen scaffolds or external distribution shift.

## 3. Execution order

| Stage | Notebook | Purpose | Main outputs |
|---|---|---|---|
| 00 | Setup | Install dependencies and check imports | environment.json |
| 01 | Data_Audit_Curation | Labels, curation, duplicates, overlap | curated CSVs, audit files |
| 02 | Molecular_Features | RDKit, Mordred, ECFP4 | feature PKLs, schema |
| 03 | Scaffold_Splits | Lock holdout and calibration data | 5 split PKLs, manifest |
| 04 | Baseline_Ablation | Compare feature/imbalance strategies, dummy/LR | baseline summaries |
| 05 | Nested_Optuna | Tune RF/XGB/CAT/LGB; select family; fit base models | checkpoints, registry, models |
| 06 | Calibration_Conformal | Sigmoid, model thresholds, class-conditional conformal | calibrated bundles, consensus |
| 07 | Applicability_Domain | Train-only Tanimoto and leverage | AD artifacts, coverage sensitivity |
| 08 | Internal_Holdout | Independent performance, ROC/PR/confusion | predictions, metrics, plots |
| 09 | External_Validation | Independent validation after label verification | metrics, predictions |
| 10 | SHAP_Interpretation | Global/local feature contributions | SHAP plots and rankings |
| 11 | Chemical_Error_Analysis | Subgroups, cliff and candidate matched pairs | analysis CSVs |
| 12 | Statistics_Learning_Curves | Group bootstrap, learning curves, Y-randomization | uncertainty and diagnostic CSVs |
| 13 | Chemical_Space | Fit-only UMAP, transform holdout/external | joint UMAP plot and coordinates |
| 14 | Optional_Regression | Exact and optional right-censored AFT regression | regression predictions/metrics |
| 15 | Screening_Deployment | Screen unknown compounds; local Streamlit | screening predictions |
| 16 | Report_Reproducibility | Aggregate outputs and package/artifact hashes | reproducibility manifest |

**Minimum core pipeline:** 00–08. Stage 04 is a standalone comparative experiment and can be skipped for initial debugging; Stage 05 does not depend on its outputs. Stage 09 requires verified labels. Stages 10–13 are recommended analyses after freezing the model. Stage 14/15 are optional. Stage 16 summarizes whatever is available. If a cell errors, fix it before continuing rather than substituting zeros. Save outputs after each stage. Stage 05 resumes completed outer-model checkpoints; delete old run folder or remove checkpoints if code/settings/data changed. Never mix artifacts across environments or modes.

## 4. Optional chemical features and extensions

- `USE_3D=True` computes an ETKDG conformer, optimizes it with MMFF/UFF when parameters exist, and calculates eight geometric descriptors. Failed conformers become missing values. A single conformer is a limited proxy. Compare separate run folders for 2D-only versus 2D+3D.
- `USE_PH=True` requires `data/ph74_properties.csv` with unique standardized `InChIKey` and numeric columns for independently sourced pKa, LogD7.4, etc. It must cover all primary/external/prediction compounds. The uploaded datasets do not provide these properties; the code does not invent pKa or LogD. Do not derive features from measured permeability labels or leakage-prone outcome data. Record source and units. Compare otherwise identical experiments with and without these properties.
- Regression stage excludes right-censored `>1000` observations and reports exact-subset metrics. Lower assay reporting limit requires verification. The optional AFT cell uses exact and explicit right-censored bounds; it does not infer unconfirmed lower reporting limits or optimize the AFT likelihood hyperparameters. Three-class models, new laboratory datasets and prospective experimental validation remain separate research extensions.
- MMPA is a simple single-cut candidate search; validate matching, stereochemistry, experimental conditions, and transformations manually before interpreting chemistry.
- Optional additions not implemented: additional laboratory dataset acquisition, multiclass model, isotonic calibration comparison, formal nested permutation testing, SVM/nearest-neighbor baseline, cross-model stacking, experimental verification. The supplied core addresses the main methodological flaws rather than adding every possible experiment.

## 5. Deployment and GitHub

After 00–08, run `python -m streamlit run app.py` in the same environment. For batch screening, create `data/screening.csv` with a `SMILES` column. The app returns prediction, calibrated probabilities, Tanimoto, leverage, AD, conformal prediction set and review flag. It is a research tool; predictions outside AD or ambiguous sets need review. Local SHAP plots are generated separately in Stage 10 (not in the app). For GitHub, commit notebooks, helpers, config, requirements and README. Review data redistribution terms before uploading supplied datasets publicly. `.gitignore` excludes trained artifacts, generated results and optional private inputs. Keep backups of results outside Git.

## 6. Validation status

The notebooks are generated without fabricated execution outputs. See `TEST_REPORT.txt` for actual tests performed. Full Mordred/Boruta research execution, Optuna tuning, SHAP on final models and external scoring have not been independently reproduced in the authoring environment. Package versions are proposed constraints, not a fully tested lockfile. Only load joblib files you created or trust. Results and novelty are not guaranteed.
