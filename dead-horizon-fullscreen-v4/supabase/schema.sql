-- Dead Horizon cloud meta saves.
-- Uses the same Supabase Auth users as Glyph, with a separate save per game.
create table if not exists public.dead_horizon_saves (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.dead_horizon_saves enable row level security;

drop policy if exists "read own dead horizon save" on public.dead_horizon_saves;
drop policy if exists "insert own dead horizon save" on public.dead_horizon_saves;
drop policy if exists "update own dead horizon save" on public.dead_horizon_saves;
drop policy if exists "delete own dead horizon save" on public.dead_horizon_saves;

create policy "read own dead horizon save"
  on public.dead_horizon_saves for select to authenticated
  using (auth.uid() = user_id);
create policy "insert own dead horizon save"
  on public.dead_horizon_saves for insert to authenticated
  with check (auth.uid() = user_id);
create policy "update own dead horizon save"
  on public.dead_horizon_saves for update to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "delete own dead horizon save"
  on public.dead_horizon_saves for delete to authenticated
  using (auth.uid() = user_id);

-- SQL-created tables need table privileges as well as RLS policies.
grant select, insert, update, delete on table public.dead_horizon_saves to authenticated;
