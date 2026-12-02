-- Validación de entradas y permisos en el servidor.
--
-- Los límites coinciden con src/features/unified/input-rules.ts (la base acepta lo mismo o un
-- poco más; nunca menos). El script es idempotente: se puede ejecutar más de una vez.
-- Las restricciones CHECK se crean NOT VALID para no fallar con filas que ya existen: solo se
-- revisan los INSERT y UPDATE nuevos. Para revisar también las filas viejas, usa
-- `alter table ... validate constraint ...` después de corregirlas.

-- ---------------------------------------------------------------------------------------------
-- 1. Perfil de tutor: el nombre que llega de Auth se recorta a 80 caracteres.
-- ---------------------------------------------------------------------------------------------
create or replace function public.crear_perfil_tutor()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.padres (id_padre, primer_nombre, apellido_paterno)
  values (
    new.id,
    pg_catalog.left(coalesce(
      nullif(pg_catalog.btrim(new.raw_user_meta_data ->> 'name'), ''),
      pg_catalog.split_part(coalesce(new.email, ''), '@', 1)
    ), 80),
    pg_catalog.left(coalesce(nullif(pg_catalog.btrim(new.raw_user_meta_data ->> 'apellido_paterno'), ''), ''), 80)
  )
  on conflict (id_padre) do nothing;
  return new;
end;
$$;
revoke all on function public.crear_perfil_tutor() from public, anon, authenticated;

-- ---------------------------------------------------------------------------------------------
-- 2. Espacio familiar (padres.datos_app): estructura, tamaño y campos permitidos.
-- ---------------------------------------------------------------------------------------------
create or replace function public.validar_datos_app()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  permitidas constant text[] := array[
    'version', 'nutribot', 'warriorKids', 'accounts', 'profileLinks', 'archivedProfiles',
    'weeklyMeals', 'avatarSelections', 'dailyLogs', 'childProgress', 'missionClaims', 'tutorPin',
    'progressSharingEnabled', 'soundEnabled', 'themeMode', 'profileColors', 'familyAssignments',
    'rewardRequests', 'mealPlans'
  ];
  anteriores text[] := '{}';
  datos jsonb := new.datos_app;
  clave text;
begin
  if datos is null then
    return new;
  end if;
  if pg_catalog.jsonb_typeof(datos) <> 'object' then
    raise exception using errcode = '22023', message = 'datos_app debe ser un objeto JSON.';
  end if;
  -- La app limita a 5 MB en UTF-8; el texto de jsonb agrega espacios, por eso aquí son 6 MB.
  if pg_catalog.octet_length(datos::text) > 6000000 then
    raise exception using errcode = '22023', message = 'datos_app supera el tamaño permitido.';
  end if;

  -- Campos nuevos no permitidos. Los que ya existían se conservan para no romper datos viejos.
  if tg_op = 'UPDATE' and pg_catalog.jsonb_typeof(old.datos_app) = 'object' then
    select coalesce(pg_catalog.array_agg(k), '{}') into anteriores
    from pg_catalog.jsonb_object_keys(old.datos_app) as k;
  end if;
  for clave in select pg_catalog.jsonb_object_keys(datos) loop
    if not (clave = any (permitidas) or clave = any (anteriores)) then
      raise exception using errcode = '22023',
        message = pg_catalog.format('datos_app trae un campo no permitido: %s', clave);
    end if;
  end loop;

  -- Campos obligatorios y sus tipos (mismo contrato que isUnifiedData en model.ts).
  if datos -> 'version' is distinct from '1'::jsonb
    or pg_catalog.jsonb_typeof(datos -> 'nutribot') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'warriorKids') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'accounts') is distinct from 'array'
    or pg_catalog.jsonb_typeof(datos -> 'profileLinks') is distinct from 'array'
    or pg_catalog.jsonb_typeof(datos -> 'archivedProfiles') is distinct from 'array'
    or pg_catalog.jsonb_typeof(datos -> 'weeklyMeals') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'avatarSelections') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'dailyLogs') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'childProgress') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'missionClaims') is distinct from 'object'
    or pg_catalog.jsonb_typeof(datos -> 'progressSharingEnabled') is distinct from 'boolean'
    or not (
      pg_catalog.jsonb_typeof(datos -> 'tutorPin') = 'null'
      or (pg_catalog.jsonb_typeof(datos -> 'tutorPin') = 'string' and (datos ->> 'tutorPin') ~ '^[0-9]{4,6}$')
    )
  then
    raise exception using errcode = '22023', message = 'datos_app no tiene la estructura esperada.';
  end if;

  -- Campos opcionales: si vienen, con el tipo correcto.
  if (datos ? 'soundEnabled' and pg_catalog.jsonb_typeof(datos -> 'soundEnabled') <> 'boolean')
    or (datos ? 'themeMode' and coalesce(datos ->> 'themeMode', '') not in ('system', 'light', 'dark'))
    or (datos ? 'profileColors' and pg_catalog.jsonb_typeof(datos -> 'profileColors') <> 'object')
    or (datos ? 'familyAssignments' and pg_catalog.jsonb_typeof(datos -> 'familyAssignments') <> 'array')
    or (datos ? 'rewardRequests' and pg_catalog.jsonb_typeof(datos -> 'rewardRequests') <> 'array')
    or (datos ? 'mealPlans' and pg_catalog.jsonb_typeof(datos -> 'mealPlans') <> 'array')
  then
    raise exception using errcode = '22023', message = 'datos_app trae un campo opcional con un tipo no válido.';
  end if;
  return new;
end;
$$;
revoke all on function public.validar_datos_app() from public, anon, authenticated;

drop trigger if exists padres_validar_datos_app on public.padres;
create trigger padres_validar_datos_app
  before insert or update of datos_app on public.padres
  for each row execute function public.validar_datos_app();

-- ---------------------------------------------------------------------------------------------
-- 3. Rangos y longitudes por tabla (solo si la tabla y la restricción no existen ya).
-- ---------------------------------------------------------------------------------------------
create or replace function pg_temp.agregar_restriccion(tabla text, nombre text, condicion text)
returns void
language plpgsql
as $$
begin
  if pg_catalog.to_regclass('public.' || tabla) is null then
    return;
  end if;
  if not exists (
    select 1 from pg_catalog.pg_constraint
    where conname = nombre and conrelid = pg_catalog.to_regclass('public.' || tabla)
  ) then
    execute pg_catalog.format('alter table public.%I add constraint %I check (%s) not valid', tabla, nombre, condicion);
  end if;
end;
$$;

select pg_temp.agregar_restriccion('retos', 'retos_descripcion_longitud', 'char_length(btrim(descripcion_reto)) between 1 and 200');
select pg_temp.agregar_restriccion('retos', 'retos_puntos_rango', 'puntos_de_recompensa between 0 and 10000');
select pg_temp.agregar_restriccion('retos', 'retos_fechas_orden', 'fecha_limite::date >= fecha_inicio::date and fecha_limite::date - fecha_inicio::date <= 366');
select pg_temp.agregar_restriccion('recompensas', 'recompensas_nombre_longitud', 'char_length(btrim(nombre_premio)) between 1 and 120');
select pg_temp.agregar_restriccion('recompensas', 'recompensas_costo_rango', 'costo_en_puntos between 0 and 100000');
select pg_temp.agregar_restriccion('recompensas', 'recompensas_cantidad_rango', 'cantidad_disponible between 0 and 1000');
select pg_temp.agregar_restriccion('actividades_fisicas', 'actividades_fisicas_distancia_rango', 'distancia_km is null or (distancia_km >= 0.1 and distancia_km <= 100)');
select pg_temp.agregar_restriccion('actividades_fisicas', 'actividades_fisicas_tiempo_rango', 'tiempo_minutos is null or tiempo_minutos between 1 and 600');
select pg_temp.agregar_restriccion('actividades_didacticas', 'actividades_didacticas_duracion_rango', 'duracion_horas between 0 and 12 and duracion_minutos between 0 and 59 and (duracion_horas > 0 or duracion_minutos > 0)');
select pg_temp.agregar_restriccion('hijos', 'hijos_nombres_longitud', 'char_length(btrim(nombres)) between 1 and 80 and char_length(apellidos) <= 120');
select pg_temp.agregar_restriccion('mediciones_hijo', 'mediciones_hijo_rangos', 'peso_kg between 10 and 150 and estatura_cm between 80 and 200');
-- Los ingredientes propios se limitan a 60 caracteres en la app; aquí 120 para no bloquear el catálogo.
select pg_temp.agregar_restriccion('ingredientes', 'ingredientes_nombre_longitud', 'char_length(btrim(nombre)) between 1 and 120');
select pg_temp.agregar_restriccion('planes_alimenticios', 'planes_alimenticios_rangos', 'meta_calorias_diarias between 300 and 5000 and fecha_fin >= fecha_inicio');
select pg_temp.agregar_restriccion('canjes_recompensa', 'canjes_recompensa_puntos_rango', 'puntos_gastados between 0 and 100000');
select pg_temp.agregar_restriccion('hijo_reto', 'hijo_reto_puntos_rango', 'puntos_otorgados is null or puntos_otorgados between 0 and 10000');

-- ---------------------------------------------------------------------------------------------
-- 4. Acceso solo a lo propio. Las políticas RESTRICTIVE se suman a las que ya existan: no dan
--    acceso nuevo, solo impiden leer o cambiar filas de otra cuenta tutora. Si una tabla no
--    tenía RLS ni políticas, se activa RLS y se crea una política de propietario.
-- ---------------------------------------------------------------------------------------------
create or replace function pg_temp.solo_propietario(tabla text, condicion text)
returns void
language plpgsql
as $$
begin
  if pg_catalog.to_regclass('public.' || tabla) is null then
    return;
  end if;
  execute pg_catalog.format('alter table public.%I enable row level security', tabla);
  if not exists (
    select 1 from pg_catalog.pg_policies
    where schemaname = 'public' and tablename = tabla and permissive = 'PERMISSIVE'
  ) then
    execute pg_catalog.format(
      'create policy %I on public.%I for all to authenticated using (%s) with check (%s)',
      tabla || '_propietario', tabla, condicion, condicion
    );
  end if;
  execute pg_catalog.format('drop policy if exists %I on public.%I', tabla || '_solo_propio', tabla);
  execute pg_catalog.format(
    'create policy %I on public.%I as restrictive for all to authenticated using (%s) with check (%s)',
    tabla || '_solo_propio', tabla, condicion, condicion
  );
end;
$$;

select pg_temp.solo_propietario('padres', 'id_padre = (select auth.uid())');
select pg_temp.solo_propietario('hijos', 'id_padre = (select auth.uid())');
select pg_temp.solo_propietario('retos', 'id_padre = (select auth.uid())');
select pg_temp.solo_propietario('recompensas', 'id_padre = (select auth.uid())');
select pg_temp.solo_propietario('mediciones_hijo', 'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('valoraciones_salud', 'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('hijo_ingrediente', 'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('planes_alimenticios', 'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('hijo_reto',
  'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid())) and id_reto in (select r.id_reto from public.retos r where r.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('canjes_recompensa',
  'id_hijo in (select h.id_hijo from public.hijos h where h.id_padre = (select auth.uid())) and id_recompensa in (select r.id_recompensa from public.recompensas r where r.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('actividades_fisicas', 'id_reto in (select r.id_reto from public.retos r where r.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('actividades_didacticas', 'id_reto in (select r.id_reto from public.retos r where r.id_padre = (select auth.uid()))');
select pg_temp.solo_propietario('plan_receta',
  'id_plan in (select p.id_plan from public.planes_alimenticios p join public.hijos h on h.id_hijo = p.id_hijo where h.id_padre = (select auth.uid()))');

-- Ingredientes: se pueden leer los del catálogo general (id_padre nulo) y los propios, pero solo
-- se crean, cambian o borran los propios.
do $$
begin
  if pg_catalog.to_regclass('public.ingredientes') is not null then
    alter table public.ingredientes enable row level security;
    if not exists (select 1 from pg_catalog.pg_policies where schemaname = 'public' and tablename = 'ingredientes' and permissive = 'PERMISSIVE') then
      create policy ingredientes_lectura on public.ingredientes for select to authenticated
        using (id_padre is null or id_padre = (select auth.uid()));
      create policy ingredientes_propios on public.ingredientes for insert to authenticated
        with check (id_padre = (select auth.uid()));
    end if;
    drop policy if exists ingredientes_lectura_restringida on public.ingredientes;
    create policy ingredientes_lectura_restringida on public.ingredientes as restrictive for select to authenticated
      using (id_padre is null or id_padre = (select auth.uid()));
    drop policy if exists ingredientes_alta_propia on public.ingredientes;
    create policy ingredientes_alta_propia on public.ingredientes as restrictive for insert to authenticated
      with check (id_padre = (select auth.uid()));
    drop policy if exists ingredientes_cambio_propio on public.ingredientes;
    create policy ingredientes_cambio_propio on public.ingredientes as restrictive for update to authenticated
      using (id_padre = (select auth.uid())) with check (id_padre = (select auth.uid()));
    drop policy if exists ingredientes_baja_propia on public.ingredientes;
    create policy ingredientes_baja_propia on public.ingredientes as restrictive for delete to authenticated
      using (id_padre = (select auth.uid()));
  end if;
end;
$$;

-- Catálogos: de solo lectura para las cuentas de la app (la app nunca los modifica).
do $$
declare
  tabla text;
begin
  foreach tabla in array array[
    'cat_tipo_deporte', 'cat_intensidad', 'cat_materia', 'cat_grupo_edad', 'recetas',
    'receta_ingrediente', 'catalogo_actividades_fisicas', 'catalogo_recetas_warrior_kids'
  ] loop
    if pg_catalog.to_regclass('public.' || tabla) is null then
      continue;
    end if;
    execute pg_catalog.format('revoke insert, update, delete, truncate on public.%I from anon, authenticated', tabla);
    execute pg_catalog.format('alter table public.%I enable row level security', tabla);
    if not exists (select 1 from pg_catalog.pg_policies where schemaname = 'public' and tablename = tabla and permissive = 'PERMISSIVE') then
      execute pg_catalog.format('create policy %I on public.%I for select to authenticated using (true)', tabla || '_lectura', tabla);
    end if;
    execute pg_catalog.format('drop policy if exists %I on public.%I', tabla || '_sin_escritura_alta', tabla);
    execute pg_catalog.format('create policy %I on public.%I as restrictive for insert to authenticated with check (false)', tabla || '_sin_escritura_alta', tabla);
    execute pg_catalog.format('drop policy if exists %I on public.%I', tabla || '_sin_escritura_cambio', tabla);
    execute pg_catalog.format('create policy %I on public.%I as restrictive for update to authenticated using (false)', tabla || '_sin_escritura_cambio', tabla);
    execute pg_catalog.format('drop policy if exists %I on public.%I', tabla || '_sin_escritura_baja', tabla);
    execute pg_catalog.format('create policy %I on public.%I as restrictive for delete to authenticated using (false)', tabla || '_sin_escritura_baja', tabla);
  end loop;
end;
$$;

-- ---------------------------------------------------------------------------------------------
-- 5. Fotos de evidencia: máximo 5 MB y solo imágenes.
-- ---------------------------------------------------------------------------------------------
update storage.buckets
set file_size_limit = 5242880,
    allowed_mime_types = array['image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'image/heic', 'image/heif']
where id = 'activity-evidence';
