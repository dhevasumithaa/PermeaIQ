-- Run once in Supabase SQL Editor (safe to rerun). Auth is managed by Supabase.
create table if not exists public.predictions (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 created_at timestamptz not null default now(),
 smiles text not null check (length(smiles) between 1 and 2000),
 inchikey text not null,
 model_version text not null,
 result jsonb not null check (jsonb_typeof(result)='object')
);
create index if not exists predictions_user_date on public.predictions(user_id,created_at desc);
alter table public.predictions enable row level security;
revoke all on public.predictions from anon;
revoke all on public.predictions from authenticated;
grant select, insert, delete on public.predictions to authenticated;
drop policy if exists own_read on public.predictions;
create policy own_read on public.predictions for select to authenticated using ((select auth.uid())=user_id);
drop policy if exists own_insert on public.predictions;
create policy own_insert on public.predictions for insert to authenticated with check ((select auth.uid())=user_id);
drop policy if exists own_delete on public.predictions;
create policy own_delete on public.predictions for delete to authenticated using ((select auth.uid())=user_id);
-- Personal research history, not immutable evidence: authenticated users may insert their own rows.
