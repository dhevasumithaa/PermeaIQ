# Stage 24 — Deploy React to Vercel (browser)
1. Open https://vercel.com and sign in with GitHub. Add New Project, import `pampa-lab`.
2. Root directory `frontend`, framework Vite, build command `npm run build`, output directory `dist`. Set Node version compatible with local Node 22.
3. Add environment variables `VITE_API_URL` (actual Render HTTPS URL without trailing slash), `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`. Only publishable keys belong in a Vite frontend. Deploy.
4. Copy actual Vercel production HTTPS URL (e.g. your assigned *.vercel.app). In Render change FRONTEND_ORIGINS to that exact origin, optionally comma-separate localhost for local testing, then redeploy. Do not use wildcard CORS. In Supabase URL Configuration set Site URL to the Vercel origin and add the exact allowed redirect. Remove unused localhost redirect when finished testing.
5. Open your Vercel website, log in, run prediction, save, retrieve history and test batch. If frontend environment values change, redeploy Vercel. If frontend preview URLs differ, configure explicitly rather than opening CORS to all origins.
