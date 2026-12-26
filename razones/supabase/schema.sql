-- Autorización de razones No Done · esquema para Supabase.
-- Se puede correr varias veces (idempotente). Toda regla de confianza vive aquí.
create extension if not exists pgcrypto with schema extensions;

create table if not exists public.config(clave text primary key, valor text not null);
alter table public.config enable row level security;

create table if not exists public.razones(
  ofs text primary key,
  texto text not null,
  activa boolean not null default true
);
alter table public.razones enable row level security;

create table if not exists public.usuarios(
  id uuid primary key references auth.users(id) on delete cascade,
  cedula text not null unique check (cedula ~ '^\d{5,12}$'),
  nombre text not null check (length(trim(nombre)) > 2),
  celular text,
  rol text not null check (rol in ('tecnico','supervisor','interventor','backoffice','admin')),
  supervisor_id uuid references public.usuarios(id),
  estado text not null default 'pendiente' check (estado in ('pendiente','activo','rechazado','inactivo')),
  creado_en timestamptz not null default now(),
  aprobado_por uuid references public.usuarios(id),
  aprobado_en timestamptz
);
alter table public.usuarios enable row level security;
alter table public.usuarios add column if not exists supervisor_nombre text;

-- Supervisores de Ibagué (lista fija; el técnico escoge de aquí aunque el supervisor no se haya registrado).
create table if not exists public.supervisores_ibague(nombre text primary key, activo boolean not null default true);
alter table public.supervisores_ibague enable row level security;
insert into public.supervisores_ibague(nombre) values
 ('Alexander Pedraza'),('Darwin Suárez'),('Dilmer Castillo Peralta'),('Edwar Lozano'),('Jeisson Edelber Rivas Segovia'),
 ('Juan Pablo Forero'),('Oscar Pedrozo'),('William Reina')
on conflict (nombre) do nothing;

create table if not exists public.solicitudes(
  id bigserial primary key,
  tecnico_id uuid not null default auth.uid() references public.usuarios(id),
  cuenta text not null check (cuenta ~ '^\d{4,12}$'),
  orden text not null check (orden ~ '^\d{5,12}$'),
  motivo text not null references public.razones(ofs),
  detalle text check (length(detalle) <= 500),
  foto_path text not null,
  soporte_path text,
  soporte_tipo text check (soporte_tipo in ('imagen','audio')),
  estado text not null default 'pendiente' check (estado in ('pendiente','autorizada','rechazada')),
  revisando_por uuid references public.usuarios(id),
  revisando_desde timestamptz,
  respondido_por uuid references public.usuarios(id),
  respondido_en timestamptz,
  comentario text,
  creado_en timestamptz not null default now()
);
-- Una misma orden puede pedirse varias veces (otro día, otro técnico). Solo se evita el envío doble:
-- el mismo técnico no puede tener dos solicitudes pendientes de la misma orden.
drop index if exists public.solicitudes_orden_viva;
create unique index if not exists solicitudes_orden_pendiente on public.solicitudes(orden, tecnico_id) where estado = 'pendiente';
create index if not exists solicitudes_estado on public.solicitudes(estado, creado_en);
alter table public.solicitudes enable row level security;
-- Tipo: 'razon' (con foto y captura/grabación; la ven y responden todos los encargados) o 'gestion' (solo foto;
-- desde el 26/12/2026 la ven todos los encargados, pero solo back office la responde).
alter table public.solicitudes add column if not exists tipo text not null default 'razon' check (tipo in ('razon','gestion'));
alter table public.solicitudes alter column soporte_path drop not null;
alter table public.solicitudes alter column soporte_tipo drop not null;
alter table public.solicitudes drop constraint if exists solicitudes_soporte_razon;
alter table public.solicitudes add constraint solicitudes_soporte_razon
  check (tipo = 'gestion' or (soporte_path is not null and soporte_tipo is not null));

-- Ayudantes de rol (security definer para poder leer usuarios sin RLS)
create or replace function public.mi_rol() returns text language sql stable security definer set search_path = public as
$$ select rol from usuarios where id = auth.uid() and estado = 'activo' $$;
create or replace function public.es_encargado() returns boolean language sql stable security definer set search_path = public as
$$ select coalesce(mi_rol() in ('supervisor','interventor','backoffice','admin'), false) $$;
create or replace function public.es_admin() returns boolean language sql stable security definer set search_path = public as
$$ select coalesce(mi_rol() = 'admin', false) $$;
create or replace function public.es_backoffice() returns boolean language sql stable security definer set search_path = public as
$$ select coalesce(mi_rol() in ('backoffice','admin'), false) $$;
create or replace function public.puede_ver(p_tipo text) returns boolean language sql stable security definer set search_path = public as
$$ select es_encargado() $$;
create or replace function public.puede_responder(p_tipo text) returns boolean language sql stable security definer set search_path = public as
$$ select case when p_tipo = 'gestion' then es_backoffice() else es_encargado() end $$;
create or replace function public.es_tecnico() returns boolean language sql stable security definer set search_path = public as
$$ select coalesce(mi_rol() = 'tecnico', false) $$;
create or replace function public.nombre_de(p uuid) returns text language sql stable security definer set search_path = public as
$$ select nombre from usuarios where id = p $$;

-- Políticas
drop policy if exists razones_leer on public.razones;
create policy razones_leer on public.razones for select using (true);

drop policy if exists usuarios_leer on public.usuarios;
create policy usuarios_leer on public.usuarios for select using (id = auth.uid() or es_admin());

drop policy if exists solicitudes_leer on public.solicitudes;
create policy solicitudes_leer on public.solicitudes for select
  using (tecnico_id = auth.uid() or puede_ver(tipo));
drop policy if exists solicitudes_crear on public.solicitudes;
create policy solicitudes_crear on public.solicitudes for insert with check (
  es_tecnico()
  and tecnico_id = auth.uid()
  and estado = 'pendiente'
  and revisando_por is null and revisando_desde is null
  and respondido_por is null and respondido_en is null and comentario is null
  and exists (select 1 from razones r where r.ofs = motivo and r.activa)
  and foto_path like auth.uid()::text || '/%'
  and (soporte_path like auth.uid()::text || '/%' or (tipo = 'gestion' and soporte_path is null))
);

-- Personas: nombre, rol y supervisor (de los técnicos) de usuarios activos, sin cédula ni celular, solo para usuarios activos.
create or replace view public.personas as
  select id, nombre, rol, supervisor_nombre from public.usuarios
  where estado = 'activo' and public.mi_rol() is not null;

revoke all on public.usuarios, public.solicitudes, public.razones, public.config, public.personas from anon, authenticated;
grant select on public.razones to anon, authenticated;
grant select on public.usuarios to authenticated;
grant select, insert on public.solicitudes to authenticated;
grant select on public.personas to authenticated;
grant usage on sequence public.solicitudes_id_seq to authenticated;

-- Registro: el propio usuario crea su ficha, siempre pendiente y nunca admin.
drop function if exists public.registrar(text, text, text, text, uuid);
create or replace function public.registrar(p_cedula text, p_nombre text, p_celular text, p_rol text,
  p_supervisor uuid default null, p_supervisor_nombre text default null)
returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Debes iniciar sesión'; end if;
  if p_rol not in ('tecnico','supervisor','interventor','backoffice') then raise exception 'Rol inválido'; end if;
  if (select email from auth.users where id = auth.uid()) <> p_cedula || '@razones.local' then
    raise exception 'La cédula no corresponde a la cuenta';
  end if;
  if p_rol = 'tecnico' and not exists (select 1 from supervisores_ibague where nombre = p_supervisor_nombre and activo) then
    raise exception 'Escoge tu supervisor a cargo';
  end if;
  insert into usuarios(id, cedula, nombre, celular, rol, supervisor_id, supervisor_nombre)
  values (auth.uid(), p_cedula, trim(p_nombre), p_celular, p_rol,
          case when p_rol = 'tecnico' then p_supervisor end,
          case when p_rol = 'tecnico' then p_supervisor_nombre end);
end $$;

-- Tomar: marca "La revisa X". Se libera sola a los 5 minutos.
create or replace function public.tomar(p_id bigint) returns json
language plpgsql security definer set search_path = public as $$
declare v solicitudes;
begin
  if not puede_responder((select tipo from solicitudes where id = p_id)) then raise exception 'No autorizado'; end if;
  update solicitudes set revisando_por = auth.uid(), revisando_desde = now()
   where id = p_id and estado = 'pendiente'
     and (revisando_por is null or revisando_por = auth.uid() or revisando_desde < now() - interval '5 minutes')
  returning * into v;
  if found then return json_build_object('ok', true); end if;
  select * into v from solicitudes where id = p_id;
  return json_build_object('ok', false, 'estado', v.estado,
    'revisando_por_nombre', nombre_de(v.revisando_por), 'respondido_por_nombre', nombre_de(v.respondido_por));
end $$;

-- Soltar: quien la abrió la cierra sin responder (botón "Volver"); queda libre para los demás.
create or replace function public.soltar(p_id bigint) returns void
language sql security definer set search_path = public as $$
  update solicitudes set revisando_por = null, revisando_desde = null
   where id = p_id and estado = 'pendiente' and revisando_por = auth.uid()
$$;

-- Responder: la primera respuesta vale; quién respondió lo pone la base.
create or replace function public.responder(p_id bigint, p_autorizar boolean, p_comentario text) returns json
language plpgsql security definer set search_path = public as $$
declare v solicitudes; v_tipo text := (select tipo from solicitudes where id = p_id);
begin
  if not puede_responder(v_tipo) then raise exception 'No autorizado'; end if;
  if not p_autorizar and coalesce(trim(p_comentario), '') = '' then
    if v_tipo = 'gestion' then p_comentario := 'El cliente atiende: realiza la instalación.';
    else raise exception 'El comentario es obligatorio para rechazar'; end if;
  end if;
  update solicitudes set
     estado = case when p_autorizar then 'autorizada' else 'rechazada' end,
     respondido_por = auth.uid(), respondido_en = now(),
     comentario = nullif(trim(p_comentario), ''),
     revisando_por = null, revisando_desde = null
   where id = p_id and estado = 'pendiente'
  returning * into v;
  if found then return json_build_object('ok', true); end if;
  select * into v from solicitudes where id = p_id;
  return json_build_object('ok', false, 'estado', v.estado, 'respondido_por_nombre', nombre_de(v.respondido_por));
end $$;

-- Administración (solo Yojan)
create or replace function public.aprobar_registro(p_usuario uuid, p_estado text, p_rol text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not es_admin() then raise exception 'Solo el administrador'; end if;
  if p_estado not in ('activo','rechazado','inactivo') then raise exception 'Estado inválido'; end if;
  if p_rol not in ('tecnico','supervisor','interventor','backoffice') then raise exception 'Rol inválido'; end if;
  if p_usuario = auth.uid() then raise exception 'No puedes cambiar tu propia cuenta'; end if;
  update usuarios set estado = p_estado, rol = p_rol, aprobado_por = auth.uid(), aprobado_en = now() where id = p_usuario;
  if not found then raise exception 'Usuario no existe'; end if;
end $$;

create or replace function public.cambiar_clave(p_usuario uuid, p_clave text) returns void
language plpgsql security definer set search_path = public, extensions as $$
begin
  if not es_admin() then raise exception 'Solo el administrador'; end if;
  if length(coalesce(p_clave, '')) < 6 then raise exception 'La contraseña debe tener al menos 6 caracteres'; end if;
  update auth.users set encrypted_password = extensions.crypt(p_clave, extensions.gen_salt('bf')) where id = p_usuario;
  if not found then raise exception 'Usuario no existe'; end if;
end $$;

-- Reporte para el cruce diario con OFS (sin cédulas). Protegido con token.
create or replace function public.reporte_autorizaciones(p_token text, p_desde date, p_hasta date)
returns table(orden text, motivo text, estado text, respondido_por_nombre text, respondido_en timestamptz)
language plpgsql security definer set search_path = public as $$
begin
  if p_token is null or p_token <> (select valor from config where clave = 'reporte_token') then
    raise exception 'Token inválido';
  end if;
  return query
    select s.orden, s.motivo, s.estado, nombre_de(s.respondido_por), s.respondido_en
      from solicitudes s
     where (s.creado_en at time zone 'America/Bogota')::date between p_desde and p_hasta
     order by s.creado_en;
end $$;

revoke all on function public.registrar, public.tomar, public.soltar, public.responder, public.aprobar_registro,
  public.cambiar_clave, public.reporte_autorizaciones, public.mi_rol, public.es_encargado, public.es_admin,
  public.es_tecnico, public.nombre_de, public.es_backoffice, public.puede_ver, public.puede_responder from public, anon;
grant execute on function public.registrar, public.tomar, public.soltar, public.responder, public.aprobar_registro,
  public.cambiar_clave, public.mi_rol, public.es_encargado, public.es_admin, public.es_tecnico, public.nombre_de,
  public.es_backoffice, public.puede_ver, public.puede_responder to authenticated;
grant execute on function public.reporte_autorizaciones to anon, authenticated;

-- Lista de supervisores para el registro (lista fija de Ibagué).
drop function if exists public.supervisores();
create or replace function public.supervisores() returns table(nombre text)
language sql stable security definer set search_path = public as
$$ select nombre from supervisores_ibague where activo order by nombre $$;
revoke all on function public.supervisores from public, anon;
grant execute on function public.supervisores to anon, authenticated;

-- Yojan cambia el supervisor de varios técnicos a la vez (desde un archivo). Devuelve cuántos cambió.
create or replace function public.cambiar_supervisores(p_cambios json) returns integer
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if not es_admin() then raise exception 'Solo el administrador'; end if;
  update usuarios u set supervisor_nombre = c->>'supervisor'
    from json_array_elements(p_cambios) c
   where u.cedula = c->>'cedula' and u.rol = 'tecnico'
     and exists (select 1 from supervisores_ibague s where s.nombre = c->>'supervisor' and s.activo)
     and u.supervisor_nombre is distinct from c->>'supervisor';
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.cambiar_supervisores from public, anon;
grant execute on function public.cambiar_supervisores to authenticated;

-- Archivos: carpeta privada "soportes", cada técnico sube en su carpeta.
insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types)
values ('soportes', 'soportes', false, 2097152,
        array['image/jpeg','audio/mpeg','audio/mp4','audio/x-m4a','audio/aac','audio/ogg','audio/webm','audio/amr','audio/3gpp','audio/wav'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists soportes_subir on storage.objects;
create policy soportes_subir on storage.objects for insert to authenticated with check (
  bucket_id = 'soportes' and (storage.foldername(name))[1] = auth.uid()::text and public.es_tecnico());
drop policy if exists soportes_ver on storage.objects;
create policy soportes_ver on storage.objects for select to authenticated using (
  bucket_id = 'soportes' and ((storage.foldername(name))[1] = auth.uid()::text or public.es_encargado()));

-- Razones habilitadas (texto exacto de OFS)
insert into public.razones(ofs, texto) values
 ('CAMARA/SOLDADA O INUNDADA','Cámara/soldada o inundada'),
 ('CLIENTE NO ATIENDE','Cliente no atiende'),
 ('CLIENTE RECIBE PERO NO PUEDE ATENDER','Cliente recibe pero no puede atender'),
 ('DIRECCION Y/O DATOS ERRADOS','Dirección y/o datos errados'),
 ('DUCTOS INFRAESTRUCTURA PREDIO NO APTA','Ductos infraestructura predio no apta'),
 ('EQUIPOS CLIENTE NO APTOS/NO DISPONIBLES','Equipos cliente no aptos/no disponibles'),
 ('FACTORES CLIMÁTICOS / SEGURIDAD','Factores climáticos / seguridad'),
 ('FALTA DE MATERIALES','Falta de materiales'),
 ('FTTH CTO fisica diferente OT','FTTH CTO física diferente a la OT'),
 ('FTTH CTO no se encuentra','FTTH CTO no se encuentra'),
 ('FTTH Hilos Cruzados','FTTH hilos cruzados'),
 ('FTTH Potencia optica atenuda','FTTH potencia óptica atenuada'),
 ('FTTH Sin Potencia Óptica','FTTH sin potencia óptica'),
 ('FUERA ZONA/ SIN COBERTURA RED','Fuera zona/ sin cobertura red'),
 ('HFC Problema Niveles de Señal RF','HFC problema niveles de señal RF'),
 ('INSTALACION REQUIERE ANDAMIOS/ARNES','Instalación requiere andamios/arnés'),
 ('LLUVIA/ FACTORES CLIMATICOS','Lluvia/ factores climáticos'),
 ('MAL AGENDADO/MAL PROGRAMADO','Mal agendado/mal programado'),
 ('PERMISOS DE ADMINISTRACION','Permisos de administración'),
 ('PROBLEMAS RED EXTERNA / ODN / HFC','Problemas red externa / ODN / HFC'),
 ('PROBLEMAS SISTEMAS DE INFORMACIÓN','Problemas sistemas de información'),
 ('Puerto dañado/copado/no disponible','Puerto dañado/copado/no disponible'),
 ('REPLANTEAMIENTO VT','Replanteamiento VT'),
 ('UNIDAD POSIBLE FRAUDE','Unidad posible fraude'),
 ('VENTA DEVUELTA AL ASESOR','Venta devuelta al asesor')
on conflict (ofs) do update set texto = excluded.texto, activa = true;
