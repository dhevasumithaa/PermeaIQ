# Stage 19 — FastAPI (VS Code terminal, project root)
Prerequisite: complete ML stages through 16 in research mode, including verified external labels. Keep the exact same Python environment.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.venv\Scripts\python.exe deploy/export_bundle.py
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Do not close the server terminal. Visit http://127.0.0.1:8000/health and http://127.0.0.1:8000/ready in your browser; ready must say `ready`. `/docs` provides Swagger docs. `/predict`, `/batch`, `/history`, `/metrics` require authentication. Backend reads a frozen bundle of the selected classifier, AD and required AFT regression; no training is done in FastAPI. Export refuses fast mode, missing verified external results or stale hashes. If a package mismatch occurs, reinstall the exact training dependencies; do not bypass integrity checks. Export refuses pH lookup features for arbitrary unseen molecules.
