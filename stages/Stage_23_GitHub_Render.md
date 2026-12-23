# Stage 23 — GitHub and Render (VS Code terminal + browser)
1. Confirm Stage 22 passed. Create a NEW empty private GitHub repository `pampa-lab` (no README) and install Git. In the root VS Code terminal:

```powershell
git --version
git config --global user.name "YOUR NAME"
git config --global user.email "YOUR EMAIL"
git init -b main
git status
git add .
git status
git commit -m "PAMPA lab research and web platform"
```

2. `.gitignore` excludes `.env`, datasets, model artifacts, Python environment and node_modules. Never commit keys or data without permission. The app needs the inference bundle: **only after checking redistribution permissions and privacy**, add just the exported bundle to the PRIVATE repository. It includes training-derived fingerprints, trained models and metrics. If permission is absent, keep it local or arrange authorized private artifact storage; the package does not implement external artifact downloads. For ordinary Git, export checks each file is below 95 MiB.

```powershell
git add -f deploy/artifacts deploy/requirements-inference.txt
git status
git commit -m "Add approved frozen inference release"
git remote add origin https://github.com/YOUR-USERNAME/pampa-lab.git
git push -u origin main
```

3. Open https://dashboard.render.com, sign in with GitHub, New → Web Service, connect private repo, branch main. Root directory blank. Runtime Python. Build `pip install -r deploy/requirements-inference.txt`. Start `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1`. Health path `/health`. `render.yaml` is also included as an optional Blueprint; use manual setup OR Blueprint, not both.
4. Environment variables: SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, FRONTEND_ORIGINS=http://localhost:5173 initially, PYTHON_VERSION=exact version from deploy/artifacts/manifest.json. Choose a plan that fits memory; free tier may not fit Mordred and model artifacts. Deploy; check logs and visit your actual Render URL + `/ready`. If `/ready` returns 503, fix artifacts/dependencies before proceeding. Copy the actual HTTPS API URL.
