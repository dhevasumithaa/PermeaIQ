# Stage 17 — Database (Supabase website)
1. Open https://supabase.com/dashboard and create a project. Save the database password securely; do not put it in code.
2. In the new project, open SQL Editor → New query. Open `database/Stage_17_schema.sql` in VS Code, copy its entire contents into SQL Editor, and click Run.
3. Open Table Editor → predictions. Confirm the table and columns exist. RLS must be enabled. The design uses one JSONB prediction-history table with a user foreign key to Supabase Auth; no separate compound/model tables are needed for this MVP.
4. Open the project Connect dialog or Settings → API keys. Copy the Project URL and **publishable** key (legacy anon key also works). Never copy the secret/service-role key into this app.
5. Keep the values for Stage 18. No terminal command is needed here.
