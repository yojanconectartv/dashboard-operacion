-- Casos de prueba de reglas y funciones. Cada caso imprime "OK <nombre>" si pasa.
-- Usuarios de prueba (ids fijos):
--   a1 admin (Yojan), t1 y t2 técnicos, s1 supervisor, i1 interventor, p1 pendiente
insert into auth.users(id, email) values
 ('00000000-0000-0000-0000-0000000000a1','1110000001@razones.local'),
 ('00000000-0000-0000-0000-0000000000f1','1110000002@razones.local'),
 ('00000000-0000-0000-0000-0000000000f2','1110000003@razones.local'),
 ('00000000-0000-0000-0000-0000000000b1','1110000004@razones.local'),
 ('00000000-0000-0000-0000-0000000000c1','1110000005@razones.local'),
 ('00000000-0000-0000-0000-0000000000d1','1110000006@razones.local');
insert into public.usuarios(id, cedula, nombre, rol, estado)
 values ('00000000-0000-0000-0000-0000000000a1','1110000001','Yojan Corsy','admin','activo');
insert into public.config(clave, valor) values ('reporte_token','tok-prueba')
 on conflict (clave) do update set valor = excluded.valor;

-- registro_queda_pendiente
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
select registrar('1110000004','William Reina','3001112233','supervisor',null);
do $$ begin assert (select estado from usuarios where id = auth.uid()) = 'pendiente', 'no quedó pendiente'; end $$;
commit;
\echo OK registro_queda_pendiente

-- registro_no_puede_ser_admin_ni_otra_cedula
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ begin
  begin perform registrar('1110000005','X','300','admin',null); raise exception 'FALLO admin';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin perform registrar('9999999999','X','300','interventor',null); raise exception 'FALLO cedula ajena';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$;
select registrar('1110000005','Ana Gómez','3001112244','interventor',null);
commit;
\echo OK registro_no_puede_ser_admin_ni_otra_cedula

begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
select registrar('1110000002','Juan Andrés Salcedo','3001112255','tecnico', null, 'William Reina');
do $$ begin assert (select supervisor_nombre from usuarios where id = auth.uid()) = 'William Reina', 'no guardó supervisor'; end $$; commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f2',true); set local role authenticated;
do $$ begin
  begin perform registrar('1110000003','Roselver Acosta','3001112266','tecnico', null, 'Supervisor Inventado'); raise exception 'FALLO supervisor inventado';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin perform registrar('1110000003','Roselver Acosta','3001112266','tecnico', null, null); raise exception 'FALLO técnico sin supervisor';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$;
select registrar('1110000003','Roselver Acosta','3001112266','tecnico', null, 'Darwin Suárez'); commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000d1',true); set local role authenticated;
select registrar('1110000006','Pedro Pendiente','300','backoffice',null); commit;

-- solo_admin_aprueba
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform aprobar_registro('00000000-0000-0000-0000-0000000000b1','activo','supervisor'); raise exception 'FALLO no admin aprobó';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
select aprobar_registro(u, 'activo', r) from (values
 ('00000000-0000-0000-0000-0000000000b1'::uuid,'supervisor'),('00000000-0000-0000-0000-0000000000c1'::uuid,'interventor'),
 ('00000000-0000-0000-0000-0000000000f1'::uuid,'tecnico'),('00000000-0000-0000-0000-0000000000f2'::uuid,'tecnico')) v(u,r);
do $$ begin
  assert (select aprobado_por from usuarios where id='00000000-0000-0000-0000-0000000000b1') = auth.uid(), 'no guardó quién aprobó';
  begin perform aprobar_registro('00000000-0000-0000-0000-0000000000b1','activo','admin'); raise exception 'FALLO creó admin';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$;
commit;
\echo OK solo_admin_aprueba

-- pendiente_no_ve_cola (y no puede enviar)
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
insert into solicitudes(cuenta, orden, motivo, detalle, foto_path, soporte_path, soporte_tipo)
values ('61408236','9468065','CLIENTE NO ATIENDE','La titular no abre','00000000-0000-0000-0000-0000000000f1/9468065-fachada.jpg','00000000-0000-0000-0000-0000000000f1/9468065-soporte.jpg','imagen');
commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000d1',true); set local role authenticated;
do $$ begin
  assert (select count(*) from solicitudes) = 0, 'un pendiente ve solicitudes';
  assert (select count(*) from personas) = 0, 'un pendiente ve personas';
end $$;
do $$ begin
  insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo, tecnico_id)
  values ('1234','5555555','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000d1/a.jpg','00000000-0000-0000-0000-0000000000d1/b.jpg','imagen','00000000-0000-0000-0000-0000000000d1');
  raise exception 'FALLO pendiente envió';
exception when others then if sqlerrm like 'FALLO%' then raise; end if; end $$;
rollback;
\echo OK pendiente_no_ve_cola

-- tecnico_ve_solo_lo_suyo
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f2',true); set local role authenticated;
do $$ begin assert (select count(*) from solicitudes) = 0, 'técnico ve solicitudes ajenas'; end $$; rollback;
\echo OK tecnico_ve_solo_lo_suyo

-- tecnico_no_puede_autorizar
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
do $$ begin
  begin update solicitudes set estado='autorizada', respondido_por=auth.uid(); raise exception 'FALLO update permitido';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin perform responder((select id from solicitudes limit 1), true, null); raise exception 'FALLO técnico respondió';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo, estado, respondido_por)
    values ('1234','7777777','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/a.jpg','00000000-0000-0000-0000-0000000000f1/b.jpg','imagen','autorizada',auth.uid());
    raise exception 'FALLO insert autorizado';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK tecnico_no_puede_autorizar

-- motivo_fuera_de_lista_falla, sin soportes falla, carpeta ajena falla
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
do $$ begin
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('1234','8888888','INVENTADA','00000000-0000-0000-0000-0000000000f1/a.jpg','00000000-0000-0000-0000-0000000000f1/b.jpg','imagen');
    raise exception 'FALLO motivo inventado';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('1234','8888888','GESTIÓN TERCEROS','00000000-0000-0000-0000-0000000000f1/a.jpg','00000000-0000-0000-0000-0000000000f1/b.jpg','imagen');
    raise exception 'FALLO motivo quitado por Yojan';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('1234','8888888','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/a.jpg',null,'imagen');
    raise exception 'FALLO sin soporte';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('1234','8888888','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f2/a.jpg','00000000-0000-0000-0000-0000000000f2/b.jpg','imagen');
    raise exception 'FALLO carpeta ajena';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK motivo_fuera_de_lista_falla

-- orden_repetida: otro técnico (u otro día) sí puede pedir la misma orden; el mismo técnico no puede duplicarla mientras esté pendiente
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f2',true); set local role authenticated;
insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
  values ('61408236','9468065','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f2/a.jpg','00000000-0000-0000-0000-0000000000f2/b.jpg','imagen');
rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
  values ('61408236','9468099','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/c.jpg','00000000-0000-0000-0000-0000000000f1/d.jpg','imagen');
do $$ begin
  insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('61408236','9468099','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/e.jpg','00000000-0000-0000-0000-0000000000f1/f.jpg','imagen');
  raise exception 'FALLO duplicada pendiente del mismo técnico';
exception when others then if sqlerrm like 'FALLO%' then raise; end if; end $$;
rollback;
\echo OK orden_repetida

-- tomar_y_expira_5_min
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ declare r json; begin
  r := tomar((select id from solicitudes where orden='9468065'));
  assert (r->>'ok')::boolean, 'no pudo tomar';
end $$; commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ declare r json; begin
  r := tomar((select id from solicitudes where orden='9468065'));
  assert not (r->>'ok')::boolean and r->>'revisando_por_nombre' = 'Ana Gómez', 'otro pudo tomar: ' || r::text;
end $$; rollback;
update solicitudes set revisando_desde = now() - interval '6 minutes' where orden='9468065';
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ declare r json; begin
  r := tomar((select id from solicitudes where orden='9468065'));
  assert (r->>'ok')::boolean, 'no se liberó a los 5 min';
end $$; rollback;
\echo OK tomar_y_expira_5_min

-- soltar: quien la tenía abierta la libera; nadie más puede soltarla
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ declare r json; i bigint; begin
  select id into i from solicitudes where orden='9468065';
  r := tomar(i); assert (r->>'ok')::boolean, 'no tomó';
  perform soltar(i);
  assert (select revisando_por from solicitudes where id = i) is null, 'no soltó';
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ declare i bigint; begin
  select id into i from solicitudes where orden='9468065';
  perform tomar(i);
end $$; commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ declare i bigint; begin
  select id into i from solicitudes where orden='9468065';
  perform soltar(i);
  assert (select revisando_por from solicitudes where id = i) is not null, 'soltó la de otro';
end $$; rollback;
\echo OK soltar

-- rechazo_sin_comentario_falla
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform responder((select id from solicitudes where orden='9468065'), false, '   '); raise exception 'FALLO rechazó sin comentario';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK rechazo_sin_comentario_falla

-- responder_guarda_quien y responder_concurrente
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ declare r json; begin
  r := responder((select id from solicitudes where orden='9468065'), true, null);
  assert (r->>'ok')::boolean, 'no autorizó';
  assert (select respondido_por from solicitudes where orden='9468065') = auth.uid(), 'no guardó quién';
  assert (select estado from solicitudes where orden='9468065') = 'autorizada';
  assert (select revisando_por from solicitudes where orden='9468065') is null;
end $$; commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ declare r json; begin
  r := responder((select id from solicitudes where orden='9468065'), false, 'tarde');
  assert not (r->>'ok')::boolean and r->>'respondido_por_nombre' = 'Ana Gómez', 'segunda respuesta ganó: ' || r::text;
  assert (select estado from solicitudes where orden='9468065') = 'autorizada';
end $$; rollback;
\echo OK responder_guarda_quien
\echo OK responder_concurrente

-- rechazada_permite_reenviar
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f2',true); set local role authenticated;
insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
 values ('17725762','483214881','CLIENTE RECIBE PERO NO PUEDE ATENDER','00000000-0000-0000-0000-0000000000f2/a.jpg','00000000-0000-0000-0000-0000000000f2/b.m4a','audio'); commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
select responder((select id from solicitudes where orden='483214881'), false, 'La captura no es del titular'); commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f2',true); set local role authenticated;
insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
 values ('17725762','483214881','CLIENTE RECIBE PERO NO PUEDE ATENDER','00000000-0000-0000-0000-0000000000f2/a2.jpg','00000000-0000-0000-0000-0000000000f2/b2.jpg','imagen');
do $$ begin assert (select count(*) from solicitudes where orden='483214881') = 2; end $$; commit;
\echo OK rechazada_permite_reenviar

-- encargado_ve_todo_y_personas_sin_cedula
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  assert (select count(*) from solicitudes) = 3, 'encargado no ve todo';
  assert (select count(*) from personas) >= 4, 'encargado no ve personas';
  assert (select count(*) from usuarios) = 1, 'encargado ve cédulas de otros';
end $$; rollback;
\echo OK encargado_ve_todo_y_personas_sin_cedula

-- personas_con_supervisor (el encargado ve el supervisor de cada técnico, sin cédula)
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  assert (select supervisor_nombre from personas where id = '00000000-0000-0000-0000-0000000000f1') = 'William Reina', 'no muestra supervisor';
  assert not exists (select 1 from information_schema.columns where table_name = 'personas' and column_name in ('cedula','celular')), 'personas expone cédula o celular';
end $$; rollback;
\echo OK personas_con_supervisor

-- storage_carpeta_propia
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
insert into storage.objects(bucket_id, name) values ('soportes','00000000-0000-0000-0000-0000000000f1/x.jpg');
do $$ begin
  insert into storage.objects(bucket_id, name) values ('soportes','00000000-0000-0000-0000-0000000000f2/x.jpg');
  raise exception 'FALLO subió a carpeta ajena';
exception when others then if sqlerrm like 'FALLO%' then raise; end if; end $$;
rollback;
\echo OK storage_carpeta_propia

-- reporte_token_invalido_falla
begin; set local role anon;
do $$ begin
  begin perform * from reporte_autorizaciones('malo', current_date - 1, current_date); raise exception 'FALLO token malo';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  assert (select count(*) from reporte_autorizaciones('tok-prueba', current_date - 1, current_date + 1)) = 3, 'reporte incompleto';
  assert (select respondido_por_nombre from reporte_autorizaciones('tok-prueba', current_date - 1, current_date + 1) where orden='9468065') = 'Ana Gómez';
end $$; rollback;
\echo OK reporte_token_invalido_falla

-- supervisores_sin_cedula (lista fija de Ibagué, sin depender de quién se ha registrado)
begin; set local role anon;
do $$ begin
  assert (select count(*) from supervisores()) = 8, 'no son los 8 supervisores';
  assert exists (select 1 from supervisores() where nombre = 'Jeisson Edelber Rivas Segovia'), 'falta Jeisson';
  assert exists (select 1 from supervisores() where nombre = 'Dilmer Castillo Peralta'), 'falta Dilmer';
  assert exists (select 1 from supervisores() where nombre = 'Oscar Pedrozo'), 'falta Oscar';
end $$; rollback;
\echo OK supervisores_sin_cedula

-- admin_cambia_clave / no_admin_no_cambia_clave
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
select cambiar_clave('00000000-0000-0000-0000-0000000000f1','nueva123');
do $$ begin
  begin perform cambiar_clave('00000000-0000-0000-0000-0000000000f1','123'); raise exception 'FALLO clave corta';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; commit;
do $$ begin
  assert (select encrypted_password = extensions.crypt('nueva123', encrypted_password) from auth.users
          where id='00000000-0000-0000-0000-0000000000f1'), 'no guardó la clave';
end $$;
\echo OK admin_cambia_clave
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform cambiar_clave('00000000-0000-0000-0000-0000000000f1','otra1234'); raise exception 'FALLO no admin cambió clave';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK no_admin_no_cambia_clave

-- admin_lista_registros (ve pendientes con cédula)
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
do $$ begin
  assert (select count(*) from usuarios where estado='pendiente') = 1, 'admin no ve pendientes';
  assert (select cedula from usuarios where id='00000000-0000-0000-0000-0000000000d1') = '1110000006';
end $$; rollback;
\echo OK admin_lista_registros

-- guardar_cruce (token, reemplaza el día, solo encargados leen)
begin; set local role anon;
do $$ begin
  begin perform guardar_cruce('malo', '2026-12-12', '[]'::json); raise exception 'FALLO token malo';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$;
select guardar_cruce('tok-prueba', '2026-12-12', '[{"orden":"483969765","fecha":"2026-12-12","tecnico":"EDWIN VELOZA","motivo_ofs":"PERMISOS DE ADMINISTRACION","motivo_app":null,"tipo":"sin_autorizacion"}]'::json);
select guardar_cruce('tok-prueba', '2026-12-12', '[{"orden":"483969765","fecha":"2026-12-12","tecnico":"EDWIN VELOZA","motivo_ofs":"PERMISOS DE ADMINISTRACION","motivo_app":null,"tipo":"sin_autorizacion"},{"orden":"9500000","fecha":"2026-12-12","tecnico":"X","motivo_ofs":"CLIENTE NO ATIENDE","motivo_app":"CLIENTE NO ATIENDE","tipo":"rechazada"}]'::json);
commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin assert (select count(*) from sin_autorizacion where fecha='2026-12-12') = 2, 'no reemplazó el día'; end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
do $$ begin assert (select count(*) from sin_autorizacion) = 0, 'técnico ve el cruce'; end $$; rollback;
begin; set local role anon;
select guardar_cruce('tok-prueba', '2026-12-13', '[{"orden":"9484102","fecha":"2026-12-13","tecnico":"JUAN","motivo_ofs":"CLIENTE NO ATIENDE","motivo_app":"CLIENTE NO ATIENDE","tipo":"autorizada","respondio":"Ana Gómez","supervisor":"William Reina"}]'::json);
commit;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin assert (select respondio from sin_autorizacion where fecha='2026-12-13' and tipo='autorizada') = 'Ana Gómez', 'no guardó la autorizada con quien autorizó';
  assert (select supervisor from sin_autorizacion where fecha='2026-12-13') = 'William Reina', 'no guardó el supervisor'; end $$; rollback;
\echo OK guardar_cruce

-- anon_no_ejecuta_funciones_internas
begin; set local role anon;
do $$ begin
  begin perform nombre_de('00000000-0000-0000-0000-0000000000a1'); raise exception 'FALLO anon leyó nombre';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  begin perform cambiar_clave('00000000-0000-0000-0000-0000000000a1', 'xxxxxx'); raise exception 'FALLO anon cambia clave';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK anon_no_ejecuta_funciones_internas

-- limpieza_60_dias (solo admin, solo archivos viejos)
insert into storage.objects(bucket_id, name, created_at) values
 ('soportes','00000000-0000-0000-0000-0000000000f1/viejo.jpg', now() - interval '61 days'),
 ('soportes','00000000-0000-0000-0000-0000000000f1/nuevo.jpg', now() - interval '10 days');
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
do $$ begin
  assert (select array_agg(n) from soportes_vencidos() n) = array['00000000-0000-0000-0000-0000000000f1/viejo.jpg'], 'vencidos mal';
  delete from storage.objects where bucket_id='soportes' and name like '%/viejo.jpg';
end $$; commit;
do $$ begin
  assert (select count(*) from storage.objects where name like '%/nuevo.jpg') = 1, 'tocó el nuevo';
  assert (select count(*) from storage.objects where name like '%/viejo.jpg') = 0, 'no borró el viejo';
end $$;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
do $$ begin
  delete from storage.objects where bucket_id='soportes';
  assert (select count(*) from storage.objects where bucket_id='soportes') > 0, 'técnico borró soportes';
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
do $$ begin
  begin perform soportes_vencidos(); raise exception 'FALLO técnico lista vencidos';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
\echo OK limpieza_60_dias

-- cambiar_supervisores (solo admin; solo técnicos; solo nombres de la lista)
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform cambiar_supervisores('[{"cedula":"1110000002","supervisor":"Oscar Pedrozo"}]'::json); raise exception 'FALLO no admin cambió';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
do $$ declare n int; begin
  n := cambiar_supervisores('[{"cedula":"1110000002","supervisor":"Jeisson Edelber Rivas Segovia"},{"cedula":"1110000004","supervisor":"Oscar Pedrozo"},{"cedula":"1110000003","supervisor":"Inventado"}]'::json);
  assert n = 1, 'debía cambiar solo 1, cambió ' || n;
  assert (select supervisor_nombre from usuarios where cedula='1110000002') = 'Jeisson Edelber Rivas Segovia';
  assert (select supervisor_nombre from usuarios where cedula='1110000004') is null, 'cambió a un no técnico';
  assert (select supervisor_nombre from usuarios where cedula='1110000003') = 'Darwin Suárez', 'aceptó supervisor inventado';
end $$; rollback;
\echo OK cambiar_supervisores

-- gestion: todos los encargados la ven (26/12/2026); solo back office (y admin) la responde
insert into auth.users(id, email) values ('00000000-0000-0000-0000-0000000000e1','1110000007@razones.local');
insert into public.usuarios(id, cedula, nombre, rol, estado) values ('00000000-0000-0000-0000-0000000000e1','1110000007','Lina Back','backoffice','activo');
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000f1',true); set local role authenticated;
insert into solicitudes(tipo, cuenta, orden, motivo, detalle, foto_path, soporte_path, soporte_tipo)
 values ('gestion','11112222','9600001','CLIENTE NO ATIENDE','No abre','00000000-0000-0000-0000-0000000000f1/g1.jpg', null, null);
insert into solicitudes(tipo, cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
 values ('gestion','11113333','9600002','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/g2.jpg', null, null);
do $$ begin
  begin insert into solicitudes(cuenta, orden, motivo, foto_path, soporte_path, soporte_tipo)
    values ('1234','9600009','CLIENTE NO ATIENDE','00000000-0000-0000-0000-0000000000f1/a.jpg', null, null);
    raise exception 'FALLO razón sin soporte';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
  assert (select count(*) from solicitudes where tipo = 'gestion') = 2, 'el técnico no ve su gestión';
end $$; commit;
select set_config('test.g1', (select id::text from solicitudes where orden = '9600001'), false);
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  assert (select count(*) from solicitudes where tipo = 'gestion') = 2, 'supervisor no ve gestiones';
  begin perform tomar(current_setting('test.g1')::bigint); raise exception 'FALLO supervisor tomó gestión';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform responder(current_setting('test.g1')::bigint, true, null); raise exception 'FALLO supervisor respondió gestión';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ begin
  assert (select count(*) from solicitudes where tipo = 'gestion') = 2, 'interventor no ve gestiones';
  begin perform tomar(current_setting('test.g1')::bigint); raise exception 'FALLO interventor tomó gestión';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true); set local role authenticated;
do $$ begin
  begin perform responder(current_setting('test.g1')::bigint, true, null); raise exception 'FALLO interventor respondió gestión';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000e1',true); set local role authenticated;
do $$ declare r json; g1 bigint; g2 bigint; begin
  assert (select count(*) from solicitudes where tipo = 'gestion') = 2, 'back office no ve gestiones';
  select id into g1 from solicitudes where orden = '9600001'; select id into g2 from solicitudes where orden = '9600002';
  r := tomar(g1); assert (r->>'ok')::boolean, 'back office no pudo tomar';
  r := responder(g1, false, ''); assert (r->>'ok')::boolean, 'no rechazó gestión sin comentario';
  r := responder(g2, true, null); assert (r->>'ok')::boolean;
end $$; commit;
do $$ begin
  assert (select estado || '|' || comentario from solicitudes where orden = '9600001') = 'rechazada|El cliente atiende: realiza la instalación.', 'rechazo de gestión';
  assert (select estado from solicitudes where orden = '9600002') = 'autorizada';
end $$;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
do $$ begin assert (select count(*) from solicitudes where tipo = 'gestion') = 2, 'admin no ve gestiones'; end $$; rollback;
\echo OK gestion

-- reiniciar_app (solo admin, con confirmación; conserva solo la cuenta del admin)
insert into public.sin_autorizacion(fecha, orden, tipo) values ('2026-12-14','123456','sin_autorizacion');
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000b1',true); set local role authenticated;
do $$ begin
  begin perform reiniciar_app('BORRAR TODO'); raise exception 'FALLO no admin reinició';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$; rollback;
begin; select set_config('test.uid','00000000-0000-0000-0000-0000000000a1',true); set local role authenticated;
do $$ begin
  begin perform reiniciar_app('borrar'); raise exception 'FALLO sin confirmación exacta';
  exception when others then if sqlerrm like 'FALLO%' then raise; end if; end;
end $$;
do $$ declare r json; begin
  r := reiniciar_app('BORRAR TODO');
  assert (r->>'solicitudes')::int >= 2 and (r->>'cuentas')::int = 6, 'conteos: ' || r::text;
end $$; commit;
do $$ begin
  assert (select count(*) from public.usuarios) = 1 and (select rol from public.usuarios) = 'admin', 'no quedó solo el admin';
  assert (select count(*) from auth.users) = 1, 'quedaron cuentas';
  assert (select count(*) from public.solicitudes) = 0, 'quedaron solicitudes';
  assert (select count(*) from public.sin_autorizacion) = 0, 'quedó cruce';
  assert (select count(*) from storage.objects where bucket_id = 'soportes') = 0, 'quedaron archivos';
  assert (select count(*) from public.razones) = 25 and (select count(*) from public.supervisores_ibague) = 8, 'borró configuración';
end $$;
\echo OK reiniciar_app
