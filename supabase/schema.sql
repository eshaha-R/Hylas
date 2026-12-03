-- Hylas HomeHeat: Supabase database schema (prototype).
--
-- How to use: Supabase dashboard -> SQL Editor -> New query -> paste this whole file -> Run.
-- It is safe to run again: it only creates what is missing and replaces the functions and policies.
-- Full setup steps: supabase/README.md.
--
-- PROTOTYPE SECURITY. There is no login yet. Anyone who has the project URL and the public
-- "anon" key (which ships inside the website) can read and change the demo household. That is
-- acceptable only while the database holds fake names and test data. Add Supabase Auth before
-- storing anything about a real person.

-- ---------------------------------------------------------------- tables

-- One row per family account. The prototype uses a single household, id 'demo'.
create table if not exists public.households (
  id          text primary key,
  label       text not null default '',
  created_at  timestamptz not null default now()
);

-- One row per HomeHeat device. Readings are refused for a device_id that is not registered here.
create table if not exists public.devices (
  device_id     text primary key,
  household_id  text not null references public.households(id) on delete cascade,
  label         text not null default '',
  last_seen     timestamptz,              -- set automatically when a reading arrives
  created_at    timestamptz not null default now()
);

-- Sensor readings. 'source' keeps simulated data apart from real measurements for good:
--   device            sent by a real ESP32 + SHT40
--   simulated         sent by tools/fake_device.py or any other test script
--   manual_reference  typed in from the reference thermometer/hygrometer (validation log)
create table if not exists public.readings (
  id           bigint generated always as identity primary key,
  device_id    text not null references public.devices(device_id) on delete cascade,
  measured_at  timestamptz,                         -- device clock (NTP); null if the device has no time yet
  received_at  timestamptz not null default now(),  -- server clock
  temp_c       real not null check (temp_c between -20 and 70),
  rh_pct       real check (rh_pct between 0 and 100),
  seq          bigint,                              -- counts up by 1 per reading; gaps = lost readings
  uptime_s     bigint,
  state        text check (state in ('NORMAL', 'AMBER', 'ALERT', 'ACKNOWLEDGED', 'ESCALATED')),
  fw           text,
  source       text not null default 'device' check (source in ('device', 'simulated', 'manual_reference'))
);
create index if not exists readings_device_time on public.readings (device_id, received_at desc);

-- Button presses on the device (and any other check-in that does not come from the web app).
-- The family app "claims" each row once by setting handled_at, so an open browser applies it exactly once.
create table if not exists public.checkins (
  id            bigint generated always as identity primary key,
  household_id  text not null references public.households(id) on delete cascade,
  device_id     text references public.devices(device_id) on delete set null,
  at            timestamptz not null default now(),
  method        text not null default 'button' check (method in ('button', 'app', 'message')),
  status        text not null check (status in ('ok', 'help')),
  source        text not null default 'device' check (source in ('device', 'simulated')),
  handled_at    timestamptz
);
create index if not exists checkins_unhandled on public.checkins (household_id) where handled_at is null;

-- The web app's own state, mirrored from each browser's localStorage by demo/sync.js.
--   key 'checkin' = the family app state (account, members, settings, check-ins, log, week history)
--   key 'bot'     = the message bot preview's chats
-- Kept as JSON so the existing pages work unchanged. Split into proper tables when the
-- provider dashboard needs to query it.
create table if not exists public.household_state (
  household_id  text not null references public.households(id) on delete cascade,
  key           text not null check (key in ('checkin', 'bot')),
  value         jsonb not null,
  updated_at    timestamptz not null default now(),
  updated_by    text not null default '',            -- random id of the browser tab that wrote it
  primary key (household_id, key)
);

-- ---------------------------------------------------------------- automatic fields

-- Keep devices.last_seen current, so "sensor offline" can be shown.
create or replace function public.touch_device_last_seen() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  update public.devices set last_seen = new.received_at
   where device_id = new.device_id and (last_seen is null or last_seen < new.received_at);
  return new;
end $$;
drop trigger if exists readings_touch_device on public.readings;
create trigger readings_touch_device after insert on public.readings
  for each row execute function public.touch_device_last_seen();

-- The server sets received_at and the household's updated_at; clients cannot backdate them.
create or replace function public.set_server_time() returns trigger
language plpgsql as $$
begin
  if tg_table_name = 'readings' then new.received_at := now();
  else new.updated_at := now(); end if;
  return new;
end $$;
drop trigger if exists readings_server_time on public.readings;
create trigger readings_server_time before insert on public.readings
  for each row execute function public.set_server_time();
drop trigger if exists household_state_server_time on public.household_state;
create trigger household_state_server_time before insert or update on public.household_state
  for each row execute function public.set_server_time();

-- ---------------------------------------------------------------- device poll

-- The device calls this every few seconds (POST /rest/v1/rpc/device_status) to learn whether
-- the family has asked for a check-in, so it can chime and light up. Returns, for example:
--   {"waiting": true, "due": "2026-12-03T06:15:00+00:00"}
create or replace function public.device_status(p_device_id text) returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'waiting', coalesce(s.value #>> '{request,status}' = 'waiting', false),
    'due',     case when s.value #>> '{request,status}' = 'waiting'
                    then to_timestamp((s.value #>> '{request,due}')::double precision / 1000) end)
  from public.devices d
  left join public.household_state s on s.household_id = d.household_id and s.key = 'checkin'
  where d.device_id = p_device_id
$$;

-- ---------------------------------------------------------------- row level security

alter table public.households      enable row level security;
alter table public.devices         enable row level security;
alter table public.readings        enable row level security;
alter table public.checkins        enable row level security;
alter table public.household_state enable row level security;

-- Start from nothing, then grant only what the website and the device need. Nobody using the
-- public key can delete anything, or change a reading after it was stored.
revoke all on public.households, public.devices, public.readings, public.checkins, public.household_state from anon, authenticated;
grant select on public.households, public.devices to anon, authenticated;
grant select, insert on public.readings to anon, authenticated;
grant select, insert on public.checkins to anon, authenticated;
grant update (handled_at) on public.checkins to anon, authenticated;
grant select, insert, update on public.household_state to anon, authenticated;
grant execute on function public.device_status(text) to anon, authenticated;

drop policy if exists "read households" on public.households;
create policy "read households" on public.households for select using (true);

drop policy if exists "read devices" on public.devices;
create policy "read devices" on public.devices for select using (true);

drop policy if exists "read readings" on public.readings;
create policy "read readings" on public.readings for select using (true);
drop policy if exists "add readings" on public.readings;
create policy "add readings" on public.readings for insert with check (source in ('device', 'simulated'));

drop policy if exists "read checkins" on public.checkins;
create policy "read checkins" on public.checkins for select using (true);
drop policy if exists "add checkins" on public.checkins;
create policy "add checkins" on public.checkins for insert with check (handled_at is null);
drop policy if exists "claim checkins" on public.checkins;
create policy "claim checkins" on public.checkins for update using (handled_at is null) with check (handled_at is not null);

drop policy if exists "read state" on public.household_state;
create policy "read state" on public.household_state for select using (true);
drop policy if exists "add state" on public.household_state;
create policy "add state" on public.household_state for insert with check (true);
drop policy if exists "change state" on public.household_state;
create policy "change state" on public.household_state for update using (true) with check (true);

-- ---------------------------------------------------------------- realtime

-- Send new rows to open web pages straight away.
do $$
declare t text;
begin
  foreach t in array array['household_state', 'readings', 'checkins'] loop
    if not exists (select 1 from pg_publication_tables
                    where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = t) then
      execute format('alter publication supabase_realtime add table public.%I', t);
    end if;
  end loop;
end $$;

-- ---------------------------------------------------------------- demo data

insert into public.households (id, label) values ('demo', 'Demo household (test data only)')
  on conflict (id) do nothing;
insert into public.devices (device_id, household_id, label) values
  ('homeheat-01', 'demo', 'Breadboard prototype'),
  ('sim-01',      'demo', 'Simulated device (tools/fake_device.py)')
  on conflict (device_id) do nothing;
