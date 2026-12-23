# Stage 21 — Connect frontend, backend, database (browser)
1. Keep both terminals running. Visit http://localhost:5173. Create account, confirm email, then sign in.
2. In Predict, try the included aspirin example. Enable Compute local SHAP; initially leave Save unchecked. Run analysis. Confirm actual class, P(High), AFT estimate, structure, Tanimoto/leverage and conformal set. If SHAP fails, the app explicitly reports it instead of fabricating a plot.
3. Tick Save to my private history and repeat. Open History. In Supabase Table Editor, confirm a row exists with your user_id. Delete a row using the app and verify it disappears.
4. Open Batch screen. Paste CCO and CC(=O)OC1=CC=CC=C1C(=O)O on separate lines, or upload `data/screening_example.csv`. Run and download CSV. Max 10 per request. Batch does not persist automatically.
5. Open Model evidence. Confirm metrics match Stage 08, 09 and 14 outputs. External regression is not evaluated in this version; PubChem external metrics are classification-only. Classification AD/conformal flags do not certify quantitative regression.
