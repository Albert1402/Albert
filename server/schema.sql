-- Vorblick: Datenbank für Meldungen. In Supabase unter "SQL Editor" einfügen und ausführen.
create table if not exists public.meldungen (
  id uuid primary key default gen_random_uuid(),
  typ text not null check (typ in ('fest','mobil','ampel','strecke','unfall','stau','panne','glatt','wild','bau')),
  lat double precision not null check (lat between 34 and 72),
  lng double precision not null check (lng between -32 and 45),
  tempo int check (tempo between 5 and 130),
  ok int not null default 1, weg int not null default 0,
  geraet uuid not null, erstellt timestamptz not null default now(), zuletzt timestamptz not null default now()
);
create index if not exists meldungen_ort on public.meldungen (lat, lng);
create table if not exists public.stimmen (
  meldung uuid references public.meldungen on delete cascade, geraet uuid not null, zeit timestamptz not null default now(),
  primary key (meldung, geraet)
);
create table if not exists public.gesperrt (geraet uuid primary key, grund text);

-- Niemand darf direkt an die Tabellen, nur über die drei Funktionen unten.
alter table public.meldungen enable row level security;
alter table public.stimmen enable row level security;
alter table public.gesperrt enable row level security;
revoke all on public.meldungen, public.stimmen, public.gesperrt from anon, authenticated;

create or replace function public.haltbar(p_typ text) returns interval language sql immutable set search_path = '' as $$
  select case p_typ when 'mobil' then interval '6 hours' when 'unfall' then interval '2 hours' when 'stau' then interval '1 hour'
    when 'panne' then interval '90 minutes' when 'glatt' then interval '5 hours' when 'wild' then interval '4 hours' when 'bau' then interval '3 days'
    else interval '1 year' end $$;

create or replace function public.meldungen_nahe(p_lat double precision, p_lng double precision)
returns table (id uuid, typ text, lat double precision, lng double precision, tempo int, ok int, weg int, zuletzt timestamptz)
language sql stable security definer set search_path = '' as $$
  select m.id, m.typ, m.lat, m.lng, m.tempo, m.ok, m.weg, m.zuletzt from public.meldungen m
  where m.lat between p_lat - 0.15 and p_lat + 0.15 and m.lng between p_lng - 0.22 and p_lng + 0.22
    and m.zuletzt > now() - public.haltbar(m.typ) and m.weg < greatest(3, m.ok + 1)
  order by m.zuletzt desc limit 500 $$;

create or replace function public.melden(p_typ text, p_lat double precision, p_lng double precision, p_tempo int, p_geraet uuid)
returns uuid language plpgsql security definer set search_path = '' as $$
declare neu uuid;
begin
  if exists (select 1 from public.gesperrt g where g.geraet = p_geraet) then raise exception 'gesperrt'; end if;
  -- Abgelaufene Meldungen samt Gerätekennung löschen
  delete from public.meldungen m where m.zuletzt < now() - public.haltbar(m.typ);
  if (select count(*) from public.meldungen m where m.geraet = p_geraet and m.erstellt > now() - interval '1 hour') >= 20 then raise exception 'zu viele Meldungen'; end if;
  insert into public.meldungen (typ, lat, lng, tempo, geraet) values (p_typ, p_lat, p_lng, p_tempo, p_geraet) returning meldungen.id into neu;
  insert into public.stimmen (meldung, geraet) values (neu, p_geraet);
  return neu;
end $$;

create or replace function public.bewerten(p_id uuid, p_da boolean, p_geraet uuid)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from public.gesperrt g where g.geraet = p_geraet) then raise exception 'gesperrt'; end if;
  -- Eigene Meldung zurücknehmen
  if not p_da and exists (select 1 from public.meldungen m where m.id = p_id and m.geraet = p_geraet and m.ok <= 1) then delete from public.meldungen where id = p_id; return; end if;
  -- Jedes Gerät zählt pro Meldung nur einmal in 30 Minuten
  insert into public.stimmen as s (meldung, geraet) values (p_id, p_geraet)
    on conflict (meldung, geraet) do update set zeit = now() where s.zeit < now() - interval '30 minutes';
  if not found then return; end if;
  update public.meldungen set ok = ok + (case when p_da then 1 else 0 end), weg = weg + (case when p_da then 0 else 1 end),
    zuletzt = case when p_da then now() else zuletzt end where id = p_id;
end $$;

revoke all on function public.melden, public.bewerten, public.meldungen_nahe from public;
grant execute on function public.melden, public.bewerten, public.meldungen_nahe to anon, authenticated;
