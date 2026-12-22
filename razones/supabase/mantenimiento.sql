-- Cruce diario con OFS: resultados visibles para los encargados en "Sin autorizar en OFS".
create table if not exists public.sin_autorizacion(
  id bigserial primary key,
  fecha date not null,
  orden text not null,
  tecnico text,
  motivo_ofs text,
  motivo_app text,
  tipo text not null check (tipo in ('sin_autorizacion','razon_distinta','rechazada')),
  creado_en timestamptz not null default now()
);
-- Desde el 22/12/2026 el cruce guarda TODAS las órdenes razonadas en OFS (también las autorizadas)
-- y quién respondió en la app (autorizó o rechazó).
alter table public.sin_autorizacion add column if not exists respondio text;
alter table public.sin_autorizacion add column if not exists supervisor text;  -- supervisor del técnico ese día (22/12/2026)
alter table public.sin_autorizacion drop constraint if exists sin_autorizacion_tipo_check;
alter table public.sin_autorizacion add constraint sin_autorizacion_tipo_check
  check (tipo in ('autorizada','sin_autorizacion','razon_distinta','rechazada'));
create index if not exists sin_autorizacion_fecha on public.sin_autorizacion(fecha);
alter table public.sin_autorizacion enable row level security;
drop policy if exists sin_autorizacion_leer on public.sin_autorizacion;
create policy sin_autorizacion_leer on public.sin_autorizacion for select using (public.es_encargado());
revoke all on public.sin_autorizacion from anon, authenticated;
grant select on public.sin_autorizacion to authenticated;

-- La tarea de las 7:10 guarda aquí el cruce del día (reemplaza lo que hubiera de esa fecha).
create or replace function public.guardar_cruce(p_token text, p_fecha date, p_filas json) returns integer
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if p_token is null or p_token <> (select valor from config where clave = 'reporte_token') then
    raise exception 'Token inválido';
  end if;
  delete from sin_autorizacion where fecha = p_fecha;
  insert into sin_autorizacion(fecha, orden, tecnico, motivo_ofs, motivo_app, tipo, respondio, supervisor)
  select p_fecha, f->>'orden', f->>'tecnico', f->>'motivo_ofs', f->>'motivo_app', f->>'tipo', f->>'respondio', f->>'supervisor'
    from json_array_elements(p_filas) f;
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.guardar_cruce from public, anon;
grant execute on function public.guardar_cruce to anon, authenticated;

-- Limpieza de soportes de más de 60 días: la hace la app cuando Yojan abre "Registros"
-- (lista con esta función y borra por la API de Storage con su sesión; no se guarda ninguna llave secreta).
create or replace function public.soportes_vencidos() returns setof text
language plpgsql stable security definer set search_path = public, storage as $$
begin
  if not public.es_admin() then raise exception 'Solo el administrador'; end if;
  return query select o.name from storage.objects o
    where o.bucket_id = 'soportes' and o.created_at < now() - interval '60 days'
    order by o.created_at limit 1000;
end $$;
revoke all on function public.soportes_vencidos from public, anon;
grant execute on function public.soportes_vencidos to authenticated;

-- Yojan puede borrar soportes (limpieza de 60 días y reinicio de la app); nadie más.
drop policy if exists soportes_borrar_vencidos on storage.objects;
drop policy if exists soportes_borrar_admin on storage.objects;
create policy soportes_borrar_admin on storage.objects for delete to authenticated using (
  bucket_id = 'soportes' and public.es_admin());

create or replace function public.soportes_todos() returns setof text
language plpgsql stable security definer set search_path = public, storage as $$
begin
  if not public.es_admin() then raise exception 'Solo el administrador'; end if;
  return query select o.name from storage.objects o where o.bucket_id = 'soportes';
end $$;
revoke all on function public.soportes_todos from public, anon;
grant execute on function public.soportes_todos to authenticated;

-- Reiniciar la app desde cero: borra solicitudes, cruces, archivos y todas las cuentas menos la de quien lo pide (Yojan).
-- Conserva la configuración (razones, supervisores, token del reporte).
create or replace function public.reiniciar_app(p_confirmacion text) returns json
language plpgsql security definer set search_path = public, storage, auth as $$
declare n_sol integer; n_cru integer; n_arch integer; n_cue integer;
begin
  if not public.es_admin() then raise exception 'Solo el administrador'; end if;
  if p_confirmacion is distinct from 'BORRAR TODO' then raise exception 'Escribe BORRAR TODO para confirmar'; end if;
  delete from public.sin_autorizacion where id is not null; get diagnostics n_cru = row_count;
  delete from public.solicitudes where id is not null; get diagnostics n_sol = row_count;
  perform set_config('storage.allow_delete_query', 'true', true);
  delete from storage.objects where bucket_id = 'soportes'; get diagnostics n_arch = row_count;
  update public.usuarios set aprobado_por = null where id = auth.uid();
  delete from auth.users where id <> auth.uid(); get diagnostics n_cue = row_count;
  delete from public.usuarios where id <> auth.uid();
  return json_build_object('solicitudes', n_sol, 'cruces', n_cru, 'archivos', n_arch, 'cuentas', n_cue);
end $$;
revoke all on function public.reiniciar_app from public, anon;
grant execute on function public.reiniciar_app to authenticated;
