-- Solo en Supabase (usa pg_cron, pg_net y Vault). Borra cada día a las 3:00 a.m. (8:00 UTC)
-- los archivos de soportes con más de 60 días. Las solicitudes (quién autorizó) se conservan.
-- Antes de correrlo: guardar la service_role key en Vault con el nombre 'service_role_key'
-- y la URL del proyecto con el nombre 'project_url' (Supabase > Project Settings > Vault).
create extension if not exists pg_cron;
create extension if not exists pg_net;

create or replace function public.purgar_soportes() returns integer
language plpgsql security definer set search_path = public as $$
declare
  url text := (select decrypted_secret from vault.decrypted_secrets where name = 'project_url');
  llave text := (select decrypted_secret from vault.decrypted_secrets where name = 'service_role_key');
  viejos text[];
begin
  select array_agg(name) into viejos from (
    select name from storage.objects
     where bucket_id = 'soportes' and created_at < now() - interval '60 days'
     order by created_at limit 500) x;
  if viejos is null then return 0; end if;
  perform net.http_delete(
    url := url || '/storage/v1/object/soportes',
    headers := jsonb_build_object('apikey', llave, 'Authorization', 'Bearer ' || llave, 'Content-Type', 'application/json'),
    body := jsonb_build_object('prefixes', to_jsonb(viejos)));
  return array_length(viejos, 1);
end $$;
revoke all on function public.purgar_soportes from public, anon, authenticated;

select cron.unschedule('purgar-soportes') where exists (select 1 from cron.job where jobname = 'purgar-soportes');
select cron.schedule('purgar-soportes', '0 8 * * *', 'select public.purgar_soportes()');
