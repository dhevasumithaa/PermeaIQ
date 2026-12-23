# Stage 20 — React/Vite frontend (VS Code, second terminal)
Install Node.js 22 LTS (22.12+), restart VS Code and verify `node -v` and `npm -v`. React is used without Next.js. With backend running in terminal 1, open terminal 2:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (use localhost exactly, not 127.0.0.1, for the configured CORS origin). If Vite chooses another port, close the other service or update both CORS and Supabase redirects. The browser loads `src/main.jsx` and `src/style.css`; `src/api.js` connects to Supabase and FastAPI. Do not run JSX in Python or Jupyter. npm creates package-lock.json; commit it. Edit `.env.local` then restart Vite when values change.
