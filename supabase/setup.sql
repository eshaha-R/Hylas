-- Hylas HomeHeat prototype backend (README B.11).
-- Run once in Supabase: SQL Editor -> New query -> paste this file -> Run. Safe to run again.
--
-- One row per family. The tables are locked (row level security on, no policies, no grants), so the
-- public "publishable" key in the web page cannot read or change them directly. The page can only call
-- the four functions below, and each one needs the family's secret 12-character family code.
-- Prototype only: use made-up or consented test data, not real client records.

create table if not exists public.families (
  id         bigint generated always as identity primary key,
  code       text   not null unique,
  state      jsonb  not null default '{}'::jsonb,   -- the app's shared state (same shape as localStorage "hylas-checkin-v1")
  rev        bigint not null default 1,             -- goes up by one on every save; phones compare it to spot changes
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.families enable row level security;
revoke all on public.families from anon, authenticated;

-- For the indoor sensors later (Pi gateway). Empty and locked for now.
create table if not exists public.sensor_readings (
  id          bigint generated always as identity primary key,
  family_code text   not null references public.families(code) on delete cascade,
  sensor      text   not null,
  at          timestamptz not null default now(),
  temp_c      real,
  humidity    real,
  battery     real
);
alter table public.sensor_readings enable row level security;
revoke all on public.sensor_readings from anon, authenticated;

-- New family: returns {"code": "...", "rev": 1}. Code: 12 characters, no 0/O/1/I, about 60 bits random.
create or replace function public.hylas_create_family(p_state jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  abc  text  := '23456789ABCDEFGHJKLMNPQRSTUVWXYZ';
  b    bytea := uuid_send(gen_random_uuid());
  c    text  := '';
  i    int;
begin
  if pg_column_size(p_state) > 300000 then raise exception 'state too large'; end if;
  for i in 0..11 loop c := c || substr(abc, (get_byte(b, i + 4) % 32) + 1, 1); end loop;
  insert into families(code, state) values (c, coalesce(p_state, '{}'::jsonb));
  return jsonb_build_object('code', c, 'rev', 1);
end $$;

-- Full state: {"rev": n, "state": {...}} or null if the code is unknown.
create or replace function public.hylas_get_family(p_code text)
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('rev', f.rev, 'state', f.state) from families f where f.code = upper(p_code);
$$;

-- Just the revision number, for cheap polling. Null if the code is unknown.
create or replace function public.hylas_family_rev(p_code text)
returns bigint language sql stable security definer set search_path = public as $$
  select f.rev from families f where f.code = upper(p_code);
$$;

-- Save if nobody else saved since p_base_rev. Returns {"ok": true, "rev": n}; on a clash
-- {"ok": false, "rev": n, "state": {...}} so the phone can merge and try again; {"ok": false, "missing": true} if deleted.
create or replace function public.hylas_save_family(p_code text, p_state jsonb, p_base_rev bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r families%rowtype;
begin
  if pg_column_size(p_state) > 300000 then raise exception 'state too large'; end if;
  update families set state = p_state, rev = rev + 1, updated_at = now()
   where code = upper(p_code) and rev = p_base_rev
   returning * into r;
  if found then return jsonb_build_object('ok', true, 'rev', r.rev); end if;
  select * into r from families where code = upper(p_code);
  if not found then return jsonb_build_object('ok', false, 'missing', true); end if;
  return jsonb_build_object('ok', false, 'rev', r.rev, 'state', r.state);
end $$;

-- "Delete our data" in the app: removes the family row (and its sensor readings).
create or replace function public.hylas_delete_family(p_code text)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  delete from families where code = upper(p_code);
  return found;
end $$;

revoke execute on function public.hylas_create_family(jsonb), public.hylas_get_family(text), public.hylas_family_rev(text),
  public.hylas_save_family(text, jsonb, bigint), public.hylas_delete_family(text) from public;
grant execute on function public.hylas_create_family(jsonb), public.hylas_get_family(text), public.hylas_family_rev(text),
  public.hylas_save_family(text, jsonb, bigint), public.hylas_delete_family(text) to anon, authenticated;

-- Tell the API about the new functions straight away.
notify pgrst, 'reload schema';
