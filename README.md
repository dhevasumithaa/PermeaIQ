# PermeaIQ — Permeability Informatics and Quantification

**Complete fresh-start edition — PubChem AID 624339** (React + Vite, not Next.js)

This package integrates PermeaIQ branding and PubChem external validation. Extract into a fresh folder. The starting data folder contains exactly three CSV files: `input dataset.csv`, `AID_624339_datatable.csv`, `screening_example.csv`. Stage 01 generates `external_validation.csv` automatically. No old TDC dataset or trained models are included. Stages 01–16 are Jupyter notebooks. Stage 00 is a prerequisite setup notebook. Stages 17–25 use Python, SQL, React JSX, CSS, configuration and step-by-step guides. **Stage 14 regression is mandatory.** Read this file first. Do not mix old output artifacts with this new version.

## A. What you are building

VS Code/Jupyter trains four classifiers, calibrated prediction rules and required quantitative regressors. The selected classifier and prespecified censoring-aware XGBoost AFT regressor are exported. React + Vite is the browser application; FastAPI is the Python server; Supabase is authentication and a PostgreSQL history database. GitHub stores source and authorized deployment artifacts; Render hosts FastAPI; Vercel hosts React. Training is local, inference is online. The app does not train models online.

## B. Install once (Windows assumed)

1. Download and extract the ZIP into a short local folder, e.g. `C:\Projects\PermeaIQ`. Do not run files from inside the ZIP.
2. Install Python 3.11 (64-bit; add Python to PATH), VS Code, Git for Windows, Node.js 22 LTS (22.12+). Links: https://www.python.org/downloads/ , https://code.visualstudio.com/ , https://git-scm.com/downloads , https://nodejs.org/ . Restart VS Code after installation.
3. VS Code → File → Open Folder → PermeaIQ. Extensions (Ctrl+Shift+X): install Microsoft Python and Jupyter. Git support is built in.
4. Terminal → New Terminal. The terminal is a place to type commands, not a notebook. Confirm the terminal path is the project root with `Get-Location`, and list files with `Get-ChildItem -Name`.

```powershell
py -3.11 --version
git --version
node -v
npm.cmd -v
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.venv\Scripts\python.exe -m ipykernel install --user --name permeaiq --display-name "Python (PermeaIQ)"
```

If PowerShell blocks npm.ps1, use `npm.cmd install`, `npm.cmd run dev`, `npm.cmd run build` instead. On macOS/Linux use `python3.11 -m venv .venv`, then `.venv/bin/python` in place of `.venv\Scripts\python.exe`, and use `cp` instead of Copy-Item. Do not install packages globally. Do not open `.venv` as your project.

5. Open Stage_00_Setup.ipynb. Click Select Kernel (top right) → Python (PermeaIQ). Since you installed dependencies above, skip its repeated pip cell, run the location/import checks. Every notebook uses this kernel. Shift+Enter runs one cell; Run All runs the notebook. Read Markdown headings before each cell. A red traceback means stop and resolve the error. A warning is not always an error.

## C. Fast mode first, then research mode

`config.py` initially contains `MODE = os.getenv('PAMPA_MODE', 'fast')`. Fast mode is a debugging run with RF proxy feature selection, not Boruta. Leave USE_MORDRED enabled for the intended molecular descriptor pipeline. If your laptop cannot complete the trial, set the default in USE_MORDRED from `'1'` to `'0'` for a strictly reduced test and restore it to `'1'` for the research run. The 3D and pH lookup features default off (pH requires real properties and a new-molecule provider). GPU is not required; CPU and RAM matter. 16 GB RAM or more is preferable. Stage 05 can be expensive; use the checkpoints only with identical code, data and configuration. Restart kernels after config changes. Do not change algorithms based on locked holdout/external performance.

After verifying the fast workflow through all Stages 01–16, change the MODE default from `'fast'` to `'research'`. Restore Mordred default `'1'` if changed. Restart all notebook kernels, run Stage 00 checks again, and rerun 01–16 under research mode. Fast and research outputs are separate. If changing settings within a mode, move its old outputs folder to a backup, then rerun that mode from Stage 01. No file from an old mode should be copied into the new one.

## D. Which notebook to open, and what to expect

Each row means open that `.ipynb` in VS Code, choose the same kernel, run cells from top to bottom, save notebook, then inspect listed output under `outputs/fast` or `outputs/research`. All notebook filenames are at the root. No need to manually run helper `.py` files (`pampa.py`, `tuning.py`, `regression.py`, `screening.py`): notebooks import them. The raw datasets and screening example are already in `data/`. For a fresh start run ALL code cells in Stages 01 and 02; earlier selective-cell instructions were only for patching completed runs.

| Stage | Open notebook | What it does / check |
|---|---|---|
| 00 | Stage_00_Setup.ipynb | Check environment and imports. |
| 01 | Stage_01_Data_Audit_Curation.ipynb | Curate SMILES; remove N/F, duplicate conflicts and external overlap; primary_curated.csv, external_curated.csv. Expected from prior checks: 2034 primary, 71 independent PubChem external compounds. |
| 02 | Stage_02_Molecular_Features.ipynb | RDKit, Mordred, ECFP4. primary_features.pkl, external_features.pkl, feature_schema.json. No fitted filtering yet. |
| 03 | Stage_03_Scaffold_Splits.ipynb | Five disjoint scaffold partitions. split_summary.csv and split_manifest.csv. Prior check: 1220 fit, 136 probcal, 135 thresholdcal, 135 conformalcal, 408 holdout. |
| 04 | Stage_04_Baseline_Ablation.ipynb | Baselines, descriptor/fingerprint/hybrid, class weight/SMOTE, ablation. baseline_summary.csv. |
| 05 | Stage_05_Nested_Optuna.ipynb | Nested scaffold CV and Optuna; select family by outer AUROC, fit four base models, feature stability. registry.json, nested_cv_summary.csv, base_*.joblib. |
| 06 | Stage_06_Calibration_Conformal.ipynb | Independent sigmoid calibration, model-specific MCC thresholds, class-conditional conformal sets, ensemble comparison. model_*.joblib. |
| 07 | Stage_07_Applicability_Domain.ipynb | Training-only fingerprints and leverage; ad_*.joblib and AD diagnostics. |
| 08 | Stage_08_Internal_Holdout.ipynb | Locked test metrics, ROC and confusion matrices. holdout_metrics.csv. |
| 09 | Stage_09_External_Validation.ipynb | Verify generated PubChem label and feature provenance, evaluate frozen models; external_metrics.csv. No manual label settings needed. |
| 10 | Stage_10_SHAP_Interpretation.ipynb | Global and local base classifier SHAP (notebook uses class 1 direction; web uses class 0 direction). Rankings and plots. |
| 11 | Stage_11_Chemical_Error_Analysis.ipynb | MW/LogP/TPSA subgroups, permeability cliffs, candidate matched pairs. |
| 12 | Stage_12_Statistics_Learning_Curves.ipynb | Scaffold bootstrap, learning curves, Y randomization diagnostics. |
| 13 | Stage_13_Chemical_Space.ipynb | Training-fitted UMAP; transform holdout/external. |
| 14 | Stage_14_Required_Regression.ipynb | REQUIRED: RF exact-only and XGBoost AFT bound-aware regression. regression_aft.joblib, regression_rf.joblib, regression_metrics.json, regression_parity.png. |
| 15 | Stage_15_Screening_Deployment.ipynb | Predict classification and numerical permeability for screening CSV. Copy example to data/screening.csv first. |
| 16 | Stage_16_Report_Reproducibility.ipynb | Collect results and hashes. reproducibility.json. Run again only after legitimate updates, not to hide stale artifacts. |

### PubChem external data preparation (Stage 01 → 02 → 09)

Stage 01 calls `prepare_external.py` to read raw AID 624339, confirm pH 7.4 and units, derive Y=0 for high (>100) and Y=1 for low/moderate (≤100) using measurement qualifiers, and generate `data/external_validation.csv` (SMILES,Y). Expected: 89 labelled records (68/21), seven 20% acetonitrile-treated records excluded, eleven overlapping connectivity keys removed from the remaining 82 against the entire primary raw dataset, 71 independent external compounds (53/18) in `outputs/<mode>/external_curated.csv`. Stage 02 generates features; Stage 09 verifies provenance and evaluates frozen models. The legacy TDC config fields are unused; do not change them. PubChem activity labels are ignored. Matching units and pH do not guarantee identical assay conditions; report the cross-assay limitation and small external sample. Do not tune models using external scores. Source: https://pubchem.ncbi.nlm.nih.gov/bioassay/624339 .

### Regression is now a core outcome

The quantitative endpoint is PAMPA at pH 7.4 in units of 10^-6 cm/s. Numeric >1000 values are right-censored, not exact 1000. Both regression models use fitting scaffolds only, and held-out scaffolds for evaluation. The AFT model is prespecified for deployment. The RF exact-only baseline is compared on exact holdout measurements. Check whether numeric 1 is a lower reporting limit; the code does not assume it. The new PubChem raw dataset contains numerical measurements, but this release preserves the original external classification-only evaluation; external regression and regression-specific calibrated intervals are not implemented. Classification AD/conformal flags do not certify the regression estimate. AFT is statistical, not mechanistic. Do not treat estimated permeability as a therapeutic claim.

Stage 15 example (root terminal):

```powershell
Copy-Item data/screening_example.csv data/screening.csv
```

## E. Build the web application (Stages 17–25)

Read the numbered guide in `stages/` and execute the referenced files. Do not run SQL in Python, do not run JSX in Jupyter, and do not type Python in the Node terminal.

| Stage | Where | Code / guide |
|---|---|---|
| 17 | Supabase SQL Editor | stages/Stage_17_Database.md; database/Stage_17_schema.sql |
| 18 | Supabase dashboard & VS Code | stages/Stage_18_Authentication.md; backend/auth.py, backend/.env.example, frontend/.env.example, frontend/src/api.js |
| 19 | VS Code root terminal | stages/Stage_19_Backend.md; deploy/export_bundle.py, backend/main.py, backend/engine.py, requirements-web.txt |
| 20 | VS Code second terminal | stages/Stage_20_React.md; frontend/package.json, index.html, vite.config.js, src/main.jsx, src/style.css, src/api.js |
| 21 | Browser, both servers running | stages/Stage_21_Integration.md; use React, FastAPI and Supabase together |
| 22 | VS Code root + frontend terminal | stages/Stage_22_Testing.md; tests/test_api.py; npm run build; manual RLS tests |
| 23 | GitHub + Render dashboards | stages/Stage_23_GitHub_Render.md; render.yaml, .gitignore, exported artifacts and requirements |
| 24 | Vercel + Render + Supabase dashboards | stages/Stage_24_Vercel.md; frontend/vercel.json |
| 25 | Browser + VS Code | stages/Stage_25_Final.md; final research evidence and release checklist |

Read each guide in order for commands and settings. Stage 19 export needs verified research outputs, so the package does not include trained deployment artifacts. The React UI contains no fabricated prediction data. For fast-mode UI testing the included API tests mock the inference layer; do not deploy those mocks. For actual app inference complete research export.

## F. Where to run each thing

- Python and `.ipynb`: VS Code, project root, Python (PermeaIQ).
- SQL: Supabase website SQL Editor, not VS Code terminal.
- `.jsx` / `.css` / `.js`: edit in VS Code; `npm run dev` in frontend folder runs Vite.
- FastAPI: terminal 1 in root, `.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000`.
- React: terminal 2, `cd frontend`, `npm install`, `npm run dev`.
- Website: browser at http://localhost:5173; API docs http://127.0.0.1:8000/docs.
- Stop a running server: Ctrl+C in its terminal. To restart, run its start command again.
- GitHub stores source, not your execution environment. Render runs the API, Vercel runs the built static React site, Supabase runs database/auth.

## G. Troubleshooting

| Problem | Action |
|---|---|
| Python not found | Install Python 3.11 and restart VS Code. Use `py -3.11`. |
| ModuleNotFoundError | Select correct kernel; install into `.venv`, not another Python. |
| FileNotFoundError | Open entire root folder; check preceding stage completed and same mode. |
| Stage 05 slow | CPU-heavy; fast mode first, keep checkpoints only under unchanged settings. |
| External provenance error | Check raw CSV and rerun Stage 01 and 02 with matching settings, then Stage 09. Do not bypass hashes. |
| Model not ready | Run research 01–16, export_bundle.py, check /ready and logs; do not bypass hashes. |
| npm not found | Install Node 22 LTS and restart VS Code. |
| Browser failed to fetch | Confirm both servers, correct URLs, allowed CORS origins. |
| Login fails | Verify publishable key, URL, email confirmation and redirect. |
| History save fails | Run SQL schema, check auth and RLS policies. |
| Render out of memory | Inspect logs; use suitable instance or reduce model/descriptor complexity and retrain/validate. |
| Vercel missing env | Set VITE_ variables and redeploy. |

## H. Important limits and checks

This is a research MVP, not a production-certified drug discovery service. The DB is personal history, not immutable scientific evidence. User-inserted own rows can be modified by deletion/reinsertion; no separate admin, paid service, or queue. Add rate limits and stronger privacy controls before unrestricted public deployment. The original project includes optional 3D/pH extensions; pH external properties are not provided and the deployed app rejects such a lookup-only model. Regression intervals, external regression validation, multiclass and additional experimental validation remain future work. Exact dependency lock is generated during export from the actual training environment. No full research training, live Supabase project, Render/Vercel deployment, or browser end-to-end run has been performed here. See TEST_REPORT.txt for specific checks. Original ML guide and old test report in historical/ are kept for reference only, not current deployment instructions.

Official docs: https://code.visualstudio.com/docs/sourcecontrol/quickstart ; https://supabase.com/docs/guides/database/postgres/row-level-security ; https://render.com/docs/deploy-fastapi ; https://vercel.com/docs/frameworks/frontend/vite .
