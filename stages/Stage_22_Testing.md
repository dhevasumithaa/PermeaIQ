# Stage 22 — Test before deployment
Open a new root terminal:

```powershell
.venv\Scripts\python.exe -m pytest -q tests/test_api.py
cd frontend
npm run build
```

Manual tests (not replaceable by mocks): invalid SMILES → clear error; empty input rejected; >10 batch items rejected; real valid molecule returns finite positive regression estimate and probability in [0,1]; save unchecked creates no history; save checked persists; sign out hides history; user B cannot read/delete A's record. Try copying A's record ID and using B's token in Swagger. Verify RLS also blocks direct Supabase API access, not just the UI. Check the mobile layout, browser console and server logs. Test deployment memory usage with representative compounds. This is a research MVP: add abuse prevention, rate limiting, request timeouts, email delivery, monitoring and a privacy policy before offering unrestricted public access. Keep access limited to trusted researchers until hardened.
