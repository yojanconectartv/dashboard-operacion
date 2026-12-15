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
  insert into sin_autorizacion(fecha, orden, tecnico, motivo_ofs, motivo_app, tipo)
  select p_fecha, f->>'orden', f->>'tecnico', f->>'motivo_ofs', f->>'motivo_app', f->>'tipo'
    from json_array_elements(p_filas) f;
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.guardar_cruce from public, anon;
grant execute on function public.guardar_cruce to anon, authenticated;
