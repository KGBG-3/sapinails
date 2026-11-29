-- Run once in the Supabase SQL editor on top of the 2026-11-15 schema.
-- Safe to run again. The same statements are part of supabase/schema.sql.
-- To undo: supabase/rollback/2026-11-29_booking_ad.sql
--
-- 2026-11-29 · each ad gets its own link to the booking page (/book/?ad=video), and the booking keeps the ad
--   1. appointments.ad keeps the name of the ad: lower-case letters, digits, - and _, at most 30.
--      It is empty (null) when she did not come from an ad link, and for every booking from before today.
--   2. request_booking() takes it (p_ad). The seven-argument version from 2026-11-15 is dropped in the same
--      transaction: two versions side by side would make every booking call ambiguous.
--   Nothing else changes: the checks, the limits, the club card, "no invitations" and the phone alert work as before.
-- Everything runs in one transaction and checks itself at the end: if a check fails, nothing is changed.

begin;

alter table public.appointments add column if not exists ad text
  constraint appointments_ad_name check (ad ~ '^[a-z0-9_-]{1,30}$');  -- the ad link the booking came from (2026-11-29)

drop function if exists public.request_booking(text, timestamptz, text, text, text, text[], boolean);

create or replace function public.request_booking(
  p_service text, p_start timestamptz, p_name text, p_phone text,
  p_note text default '', p_addons text[] default '{}', p_no_promo boolean default false,
  p_ad text default null)
returns jsonb
language plpgsql volatile security definer set search_path = '' as $$
declare
  tz constant text := 'Asia/Jerusalem';
  st jsonb;
  svc public.services%rowtype;
  v_name text := left(regexp_replace(btrim(coalesce(p_name, '')), '\s+', ' ', 'g'), 60);
  v_phone text := public.norm_phone(p_phone);
  v_note text := left(btrim(coalesce(p_note, '')), 300);
  v_no_promo boolean := coalesce(p_no_promo, false);
  -- the ad link she came from (/book/?ad=video): lower-case letters, digits, - and _ only, at most 30
  v_ad text := nullif(left(regexp_replace(lower(btrim(coalesce(p_ad, ''))), '[^a-z0-9_-]+', '', 'g'), 30), '');
  v_addons text[];
  step int; buf int; notice int; ahead int;
  local_ts timestamp; start_min int; wd int;
  w jsonb; ws int; we int; fits boolean := false;
  v_end timestamptz;
  v_client text; v_known boolean; v_status text; v_id uuid;
begin
  select data into st from public.settings where id = 'main';
  if st is null then return jsonb_build_object('ok', false, 'error', 'closed'); end if;
  select * into svc from public.services where id = p_service and active;
  if not found then return jsonb_build_object('ok', false, 'error', 'service'); end if;
  if char_length(v_name) < 2 then return jsonb_build_object('ok', false, 'error', 'name'); end if;
  if v_phone !~ '^0[0-9]{8,9}$' and v_phone !~ '^[1-9][0-9]{9,14}$' then
    return jsonb_build_object('ok', false, 'error', 'phone');
  end if;
  select coalesce(array_agg(distinct left(btrim(x), 40)), '{}') into v_addons
    from unnest(coalesce(p_addons, '{}')) x where btrim(x) <> '';
  v_addons := v_addons[1:6];

  step := greatest(5, coalesce((st ->> 'slotMinutes')::int, 30));
  buf := greatest(0, coalesce((st ->> 'bufferMinutes')::int, 0));
  notice := greatest(0, coalesce((st ->> 'minNoticeMinutes')::int, 0));
  ahead := greatest(1, coalesce((st ->> 'maxDaysAhead')::int, 30));

  local_ts := p_start at time zone tz;
  start_min := extract(hour from local_ts)::int * 60 + extract(minute from local_ts)::int;
  wd := extract(dow from local_ts)::int;
  if extract(second from local_ts) <> 0 then return jsonb_build_object('ok', false, 'error', 'time'); end if;
  if p_start < now() + make_interval(mins => notice) then return jsonb_build_object('ok', false, 'error', 'notice'); end if;
  if local_ts::date > (now() at time zone tz)::date + ahead then return jsonb_build_object('ok', false, 'error', 'ahead'); end if;

  for w in select * from jsonb_array_elements(coalesce(st -> 'hours' -> (wd::text), '[]'::jsonb)) loop
    ws := public.hhmm_to_min(w ->> 'from');
    we := public.hhmm_to_min(w ->> 'to');
    if ws is not null and we is not null and start_min >= ws and start_min + svc.minutes <= we
       and (start_min - ws) % step = 0 then
      fits := true;
      exit;
    end if;
  end loop;
  if not fits then return jsonb_build_object('ok', false, 'error', 'time'); end if;

  v_end := p_start + make_interval(mins => svc.minutes);

  perform pg_advisory_xact_lock(hashtext('sapinails.booking'));

  if exists (select 1 from public.appointments a
              where a.status in ('pending', 'confirmed')
                and a.starts_at < v_end + make_interval(mins => buf)
                and a.ends_at + make_interval(mins => buf) > p_start)
     or exists (select 1 from public.blocks b
              where b.starts_at < v_end + make_interval(mins => buf)
                and b.ends_at + make_interval(mins => buf) > p_start) then
    return jsonb_build_object('ok', false, 'error', 'taken');
  end if;

  if (select count(*) from public.appointments a
       where a.phone_norm = v_phone and a.status in ('pending', 'confirmed') and a.starts_at > now()) >= 2 then
    return jsonb_build_object('ok', false, 'error', 'limit');
  end if;
  if (select count(*) from public.appointments a
       where a.source = 'online' and a.created_at > now() - interval '1 hour') >= 20 then
    return jsonb_build_object('ok', false, 'error', 'busy');
  end if;

  select c.id into v_client from public.clients c where c.phone_norm = v_phone order by c.updated_at desc limit 1;
  v_known := v_client is not null
          or exists (select 1 from public.appointments a where a.phone_norm = v_phone and a.status in ('confirmed', 'done'));
  v_status := case when v_known and coalesce(st ->> 'approval', 'new') = 'new' then 'confirmed' else 'pending' end;

  -- no_promo reaches her card in the appointments_card trigger
  insert into public.appointments (starts_at, ends_at, service_id, service_name, minutes, price,
                                   name, phone, note, addons, client_id, status, source, is_new, no_promo, ad)
  values (p_start, v_end, svc.id, svc.name, svc.minutes, svc.price,
          v_name, v_phone, v_note, v_addons, v_client, v_status, 'online', not v_known, v_no_promo, v_ad)
  returning id into v_id;

  return jsonb_build_object('ok', true, 'id', v_id, 'status', v_status, 'isNew', not v_known,
                            'start', p_start, 'end', v_end, 'service', svc.name,
                            'minutes', svc.minutes, 'price', svc.price);
exception when exclusion_violation then
  return jsonb_build_object('ok', false, 'error', 'taken');
end;
$$;

revoke execute on function public.request_booking(text, timestamptz, text, text, text, text[], boolean, text) from public;
grant execute on function public.request_booking(text, timestamptz, text, text, text, text[], boolean, text) to anon, authenticated;

-- the checks: an error here undoes everything above
do $$
declare
  n int;
begin
  select count(*) into n from pg_proc p join pg_namespace s on s.oid = p.pronamespace
   where s.nspname = 'public' and p.proname = 'request_booking';
  if n <> 1 then raise exception 'request_booking: % versions, expected exactly 1', n; end if;
  if not has_function_privilege('anon', 'public.request_booking(text, timestamptz, text, text, text, text[], boolean, text)', 'execute') then
    raise exception 'request_booking: visitors (anon) cannot run it';
  end if;
  if not exists (select 1 from information_schema.columns
                  where table_schema = 'public' and table_name = 'appointments' and column_name = 'ad') then
    raise exception 'appointments.ad is missing';
  end if;
end $$;

commit;

-- the API re-reads the list of functions (Supabase also does this by itself after a change)
notify pgrst, 'reload schema';

-- what is in place now (one row; every value should be true, and booking_versions 1)
select
  (select count(*) from pg_proc p join pg_namespace s on s.oid = p.pronamespace
    where s.nspname = 'public' and p.proname = 'request_booking') as booking_versions,
  has_function_privilege('anon', 'public.request_booking(text, timestamptz, text, text, text, text[], boolean, text)', 'execute') as visitors_can_book,
  exists (select 1 from information_schema.columns
           where table_schema = 'public' and table_name = 'appointments' and column_name = 'ad') as column_added,
  exists (select 1 from pg_trigger where tgname = 'clients_keep_no_promo' and not tgisinternal) as mark_kept_on_save,
  exists (select 1 from pg_trigger where tgname = 'appointments_card' and not tgisinternal) as card_trigger,
  exists (select 1 from pg_trigger where tgname = 'appointments_notify' and not tgisinternal) as phone_alert_trigger;
