-- Pruebas de validación y permisos del servidor.
--
-- Ejecútalas en Supabase > SQL Editor DESPUÉS de aplicar
-- supabase/migrations/20261201120000_validacion_y_permisos.sql (o setup.sql completo).
-- No dejan cambios: crean dos cuentas ficticias dentro de una transacción que termina en ROLLBACK.
-- Si algo falla, el editor muestra «FALLA: …». Si todo pasa, muestra una fila con el resultado.

begin;

-- Dos tutores ficticios. El trigger crear_perfil_tutor crea su fila en public.padres.
insert into auth.users (instance_id, id, aud, role, email, encrypted_password, raw_app_meta_data, raw_user_meta_data, created_at, updated_at)
values
  ('00000000-0000-0000-0000-000000000000', '11111111-1111-4111-8111-111111111111', 'authenticated', 'authenticated',
   'prueba-a@ejemplo.test', '', '{}', '{"name":"Tutor de prueba A"}', now(), now()),
  ('00000000-0000-0000-0000-000000000000', '22222222-2222-4222-8222-222222222222', 'authenticated', 'authenticated',
   'prueba-b@ejemplo.test', '', '{}', '{"name":"Tutor de prueba B"}', now(), now());

-- Un reto de B, creado como administrador, para intentar leerlo o cambiarlo desde A.
insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
values ('22222222-2222-4222-8222-222222222222', 'Reto privado de B', 10, current_date, current_date);

-- Espacio familiar mínimo válido.
create function pg_temp.datos_validos() returns jsonb language sql as $$
  select '{"version":1,"nutribot":{},"warriorKids":{},"accounts":[],"profileLinks":[],"archivedProfiles":[],
           "weeklyMeals":{},"avatarSelections":{},"dailyLogs":{},"childProgress":{},"missionClaims":{},
           "tutorPin":null,"progressSharingEnabled":true}'::jsonb
$$;

-- A partir de aquí se actúa como el tutor A, igual que la app.
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated"}', true);
select set_config('request.jwt.claim.sub', '11111111-1111-4111-8111-111111111111', true);

do $$
declare
  a constant uuid := '11111111-1111-4111-8111-111111111111';
  b constant uuid := '22222222-2222-4222-8222-222222222222';
  filas integer;
begin
  -- ---------- Permisos ----------
  select count(*) into filas from public.padres;
  if filas <> 1 or not exists (select 1 from public.padres where id_padre = a) then
    raise exception 'FALLA: A debe ver solo su propia fila de padres (ve %).', filas;
  end if;

  update public.padres set datos_app = pg_temp.datos_validos() where id_padre = b;
  get diagnostics filas = row_count;
  if filas <> 0 then raise exception 'FALLA: A pudo cambiar el espacio familiar de B.'; end if;

  select count(*) into filas from public.retos where id_padre = b;
  if filas <> 0 then raise exception 'FALLA: A puede leer retos de B.'; end if;

  update public.retos set puntos_de_recompensa = 99 where id_padre = b;
  get diagnostics filas = row_count;
  if filas <> 0 then raise exception 'FALLA: A pudo cambiar un reto de B.'; end if;

  begin
    insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
    values (b, 'Reto a nombre de otro', 10, current_date, current_date);
    raise exception 'FALLA: A pudo crear un reto a nombre de B.';
  exception when insufficient_privilege then null;
  end;

  begin
    update public.padres set datos_app_version = 999 where id_padre = a;
    raise exception 'FALLA: A pudo cambiar datos_app_version a mano.';
  exception when insufficient_privilege then null;
  end;

  if pg_catalog.to_regclass('public.cat_materia') is not null then
    begin
      execute 'insert into public.cat_materia (nombre) values (''Materia inventada'')';
      raise exception 'FALLA: A pudo modificar un catálogo.';
    exception when insufficient_privilege then null;
    end;
  end if;

  -- ---------- Espacio familiar ----------
  update public.padres set datos_app = pg_temp.datos_validos() where id_padre = a;
  get diagnostics filas = row_count;
  if filas <> 1 then raise exception 'FALLA: A no pudo guardar un espacio familiar válido.'; end if;

  begin
    update public.padres set datos_app = pg_temp.datos_validos() || '{"esAdmin":true}' where id_padre = a;
    raise exception 'FALLA: se aceptó un campo inesperado en datos_app.';
  exception when invalid_parameter_value then null;
  end;

  begin
    update public.padres set datos_app = '[1,2,3]'::jsonb where id_padre = a;
    raise exception 'FALLA: se aceptó datos_app que no es un objeto.';
  exception when invalid_parameter_value then null;
  end;

  begin
    update public.padres set datos_app = pg_temp.datos_validos() - 'dailyLogs' where id_padre = a;
    raise exception 'FALLA: se aceptó datos_app sin un campo obligatorio.';
  exception when invalid_parameter_value then null;
  end;

  begin
    update public.padres set datos_app = pg_temp.datos_validos() || '{"tutorPin":"abc"}' where id_padre = a;
    raise exception 'FALLA: se aceptó un PIN con formato inválido.';
  exception when invalid_parameter_value then null;
  end;

  begin
    update public.padres
    set datos_app = pg_catalog.jsonb_set(pg_temp.datos_validos(), '{accounts}', pg_catalog.jsonb_build_array(pg_catalog.repeat('x', 6000001)))
    where id_padre = a;
    raise exception 'FALLA: se aceptó un envío de más de 6 MB.';
  exception when invalid_parameter_value then null;
  end;

  -- ---------- Rangos y longitudes ----------
  insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
  values (a, 'Reto válido de A', 50, current_date, current_date + 6);

  begin
    insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
    values (a, 'Demasiados puntos', 20000, current_date, current_date);
    raise exception 'FALLA: se aceptaron puntos fuera de rango.';
  exception when check_violation then null;
  end;

  begin
    insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
    values (a, '   ', 10, current_date, current_date);
    raise exception 'FALLA: se aceptó un reto sin descripción.';
  exception when check_violation then null;
  end;

  begin
    insert into public.retos (id_padre, descripcion_reto, puntos_de_recompensa, fecha_inicio, fecha_limite)
    values (a, 'Fechas al revés', 10, current_date, current_date - 1);
    raise exception 'FALLA: se aceptó una fecha límite anterior al inicio.';
  exception when check_violation then null;
  end;

  begin
    insert into public.recompensas (id_padre, nombre_premio, costo_en_puntos, cantidad_disponible, estado)
    values (a, 'Premio negativo', -1, 1, 'activa');
    raise exception 'FALLA: se aceptó un costo negativo.';
  exception when check_violation then null;
  end;
end;
$$;

select 'Todas las pruebas de validación y permisos pasaron' as resultado;

rollback;
