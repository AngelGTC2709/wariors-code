# Warrior Kids — guía del repositorio

Este archivo sirve a dos públicos: a quien entra por primera vez al código y a los agentes de IA que trabajan en él. Describe cómo está armado el proyecto, qué reglas no se rompen y dónde están las trampas.

Para instalar y arrancar la app, y para configurar Supabase paso a paso, usa [`README.md`](./README.md). Aquí está el *por qué* del código.

---

## Resumen en 30 segundos

Aplicación móvil familiar (Expo SDK 58 + React Native 0.88 + Expo Router) con Supabase como backend. Una cuenta de tutor administra perfiles infantiles; hay dos experiencias, **Tutor** y **Niñez**, y el cambio de Niñez a Tutor exige contraseña.

El flujo de lectura es corto:

```
src/app/index.tsx  →  src/features/unified/screen.tsx  →  cloud-data.ts  →  Supabase
```

Todo el producto vive en `src/features/unified/`. Los archivos de `src/app/` solo delegan.

---

## Reglas que no se rompen

1. **Todo el texto visible va en español de México**, con el mismo tono amable que el resto de la app.
2. **Expo 58 es más nuevo que cualquier modelo.** Antes de usar una API de Expo, EAS o React Native, lee `https://docs.expo.dev/versions/v58.0.0/` o parte de `https://docs.expo.dev/llms.txt`. No respondas de memoria.
3. **npm y `npx expo install`.** Para dependencias de Expo o React Native usa `npx expo install <paquete>`; `npm install` puede traer una versión incompatible con el SDK.
4. **Nunca ejecutes `npm run reset-project`**: el script de plantilla mueve y reemplaza `src` y `scripts`.
5. **No inventes pruebas ni afirmes haber ejecutado comandos.** Verifica y reporta el resultado real.
6. **No escribas directo en Supabase ni en `dataRef`.** Todas las escrituras pasan por `updateData`.
7. **No agregues una segunda llamada a `SplashScreen.preventAutoHideAsync()`.** `AnimatedSplashOverlay` es quien la oculta.
8. **No borres `react-native-reanimated.d.ts`**: es un stub intencional sin tipos.

---

## Comandos

```bash
npm install                 # dependencias
npm start                   # Expo; regenera .expo/types
npm run android|ios|web     # abre una plataforma
npm run lint                # ESLint (lento la primera vez)
npx tsc --noEmit            # tipos del código (estricto)
npx tsc --noEmit -p tests   # tipos de las pruebas
npm test                    # node --test, sin dependencias extra
npx expo-doctor             # diagnóstico de dependencias
npm run build:android:apk   # APK interno con EAS
```

Línea base: **0 errores de tipos** y **2 advertencias** de ESLint en `src/hooks/use-color-scheme.web.ts`. No las corrijas salvo que la tarea toque ese archivo.

No hay CI ni pruebas de componentes. Las pruebas de `tests/` cubren lógica pura.

---

## Mapa del código

| Archivo | Responsabilidad |
| --- | --- |
| `src/app/index.tsx`, `familiar.tsx` | `/` y `/familiar`. Solo re-exportan `UnifiedApp`. No pongas lógica aquí. |
| `src/app/_layout.tsx` | `Stack` sin encabezado, `ThemeProvider` y splash. |
| `src/app/reset-password.tsx` | Ruta de recuperación de contraseña. |
| `screen.tsx` | UI y estado de toda la app (~5,200 líneas): pestañas, formularios, modales, sesión, sincronización. |
| `design.tsx` | Componentes visuales: hoja inferior, tarjetas, barra inferior, gráficas, botones tipo píldora. |
| `ui.tsx` | Primitivas: `Button`, `Field`, `Icon`, textos y estilos base. |
| `tokens.ts` | Sistema de diseño: temas claro/oscuro, colores, espacios, radios, sombras, `useAppTheme`. |
| `motion.tsx` | `AnimatedPress` y `useReduceMotion`. |
| `loading.tsx` | Pantallas de carga y overlay del splash. |
| `cloud-data.ts` | Lecturas, escrituras, Realtime y Storage de Supabase. |
| `offline-cache.ts` | Copia de trabajo cifrada en el teléfono. |
| `offline-merge.ts` | Reglas puras: detectar fallas de red y combinar cambios (`mergeThreeWay`). |
| `model.ts` | Esquema `UnifiedData`, validación `isUnifiedData`, datos iniciales y tipos. |
| `progress-rules.ts` | Reglas puras de puntos, retos y actividades (probadas). |
| `child-profile-validation.ts` | Validación de captura del perfil infantil (probada). |
| `input-rules.ts` | Contrato de validación de entradas (`LIMITS`, validadores por formulario, `checkDataEnvelope`). Sus límites deben coincidir con la migración `20261201120000_validacion_y_permisos.sql` (probado). |
| `meal-schedule.ts` | Horario del menú infantil según la hora local (`MEAL_SCHEDULE`, único lugar para cambiarlo) (probado). |
| `database-management.tsx` | Pantalla de Gestión: retos, recompensas y planes. |
| `database-activities.tsx` | Actividades físicas y didácticas de cada reto. |
| `plato.tsx`, `plate-sector.tsx` | Plato del Buen Comer y su variante web. |
| `avatar.tsx` | Constructor y render del avatar. |
| `date-field.tsx`, `format.ts`, `utils.ts` | Fechas, formato de textos y utilidades puras. |
| `sound-effects.tsx` | Efectos de sonido con `expo-audio`. |
| `animations/` | Escenas animadas del jaguar para las actividades. |
| `src/lib/supabase.ts` | Único cliente Supabase (singleton) y tipo `Database`. |
| `src/lib/encrypted-storage.ts` | AES-256-GCM sobre AsyncStorage; la llave vive en SecureStore. |
| `src/lib/utf8.ts` | Codificación UTF-8 propia, usada por el cifrado. |
| `src/constants/` | Catálogos de contenido: recetas, actividades, avatares, plan de dieta. |
| `src/features/unified/constants.ts` | Catálogos internos (ánimo, alimentos, preguntas frecuentes) y `COLORS`. |
| `src/components/` | Restos de la plantilla de Expo. `app-tabs*` apunta a una ruta `explore` inexistente. |

Alias: `@/*` → `src/*`, `@/assets/*` → `assets/*`.

---

## Flujo de datos

`padres.datos_app` (JSONB) es la fuente de verdad: una fila por usuario de Auth, con RLS por `id_padre = auth.uid()`.

```
loadCloudData()      carga la fila; si está vacía crea el espacio con createEmptyUnifiedData()
      ↓
updateData()         actualiza dataRef de forma optimista y marca dirtyRef
      ↓
syncPending()        encolado en writeQueue; guarda con la versión de baseRef
      ↓
saveCloudData()      valida con isUnifiedData y envía la versión esperada
      ↓
conflicto            isVersionConflict() → recarga + mergeThreeWay(base, local, remoto) + reintento
      ↓
subscribeToCloudData()  Realtime; ignora snapshots con cambios pendientes o versión vieja
```

- `datos_app_version` lo incrementa un trigger de la base. **No lo modifiques a mano.**
- Solo un error que no sea de red ni de versión bloquea escrituras (`writesBlocked`).
- Si agregas una ruta de escritura nueva, respeta `pendingWrites` y `dataVersion`.

### Esquema

`UnifiedData` + `isUnifiedData()` en `model.ts` son el contrato. Un campo nuevo debe agregarse a **los dos** y a `createEmptyUnifiedData()`.

Los perfiles se derivan con `buildProfiles()` desde los dos arreglos fuente y los `profileLinks` manuales. `dailyLogs`, `childProgress` y `missionClaims` usan `progressKey` (`nutribot:<id>`, `warrior-kids:<id>`); `avatarSelections` usa `profile.key`.

`recompensas.cantidad_disponible` es el total. Lo disponible se deriva con `rewardStockLeft()`: cada pedido no cancelado de `rewardRequests` aparta una unidad. No lo descuentes también en Supabase.

---

## Autenticación y roles

- Supabase Auth con correo y contraseña, solo para tutores. Los perfiles infantiles no tienen credenciales.
- Pasar de Niñez a Tutor exige `signInWithPassword` con la cuenta actual, con bloqueo temporal tras varios intentos.
- Pasar a Niñez es libre y fija un único perfil elegido por el tutor. En modo Niñez no se puede cambiar de perfil; si el perfil desaparece por una actualización remota, no selecciones otro ni permitas registrar actividad.
- El evento de autenticación con el mismo `user.id` no debe reiniciar `loadData` ni Realtime.
- La contraseña del modal se limpia al cerrar o terminar la verificación y nunca se persiste.
- En Android/iOS la sesión se conserva cifrada y al reabrir se vuelve al último modo. Iniciar sesión con contraseña siempre entra a Tutor. En web, `persistSession` es `false`.

---

## Modo sin conexión

- La copia vive en `offline-cache.ts`, cifrada con AES-256-GCM en `src/lib/encrypted-storage.ts`; la llave se crea en el teléfono y vive en `expo-secure-store`.
- En web, `encrypted-storage.web.ts` exporta `null`: no se guarda nada.
- Al abrir sin red se usa la cuenta guardada (solo existe si no se cerró sesión) y se restaura el último modo y perfil.
- Al volver la red se confirma la sesión, se recarga y se combinan los cambios.
- Sin red **no** funcionan Gestión, las fotos de evidencia, NutriBot, el registro de datos de salud ni volver de Niñez a Tutor.
- Cerrar sesión borra la copia y se bloquea si hay cambios sin subir.

---

## Base de datos

- Tablas que la app usa: `padres`, `hijos`, `mediciones_hijo`, `valoraciones_salud`, `hijo_ingrediente`, `ingredientes`, `cat_tipo_deporte`, `cat_intensidad`, `cat_materia`, `retos`, `actividades_fisicas`, `actividades_didacticas`, `recompensas`, `recetas` y los catálogos de solo lectura.
- Tablas conservadas pero **no leídas** por la app: `hijo_reto`, `canjes_recompensa`, `planes_alimenticios`, `plan_receta`. Sus equivalentes viven en `datos_app` (`familyAssignments`, `rewardRequests`, `mealPlans`).
- No amplíes políticas RLS sin revisar la propiedad por tutor.
- La migración `20261201120000_validacion_y_permisos.sql` (también al final de `setup.sql`) agrega: el trigger `validar_datos_app` (estructura, 6 MB máximo y sin claves nuevas fuera de la lista), restricciones CHECK `NOT VALID` de rangos y longitudes, políticas **RESTRICTIVE** de propietario en todas las tablas del tutor, catálogos de solo lectura y límites del bucket de fotos (5 MB, solo imágenes). Si cambias un límite, cámbialo también en `input-rules.ts`.
- `supabase/tests/validacion_y_permisos.sql` prueba permisos y validaciones con dos cuentas ficticias dentro de una transacción con `ROLLBACK`. Se ejecuta a mano en el SQL Editor; `npm test` no lo corre.
- Al cambiar el esquema, actualiza `supabase/setup.sql`, las migraciones y el tipo `Database` de `src/lib/supabase.ts`.
- Bucket privado `activity-evidence`: la ruta empieza con el UUID del usuario y en `datos_app` solo se guarda la ruta.
- `supabase/functions/nutribot-chat` es la Edge Function que llama a Gemini. `GEMINI_API_KEY` vive solo en el servidor. Recibe texto escrito por menores: no amplíes los datos enviados ni afirmes que el chat es local.

---

## Convenciones de interfaz

- **Estilos**: `tokens.ts` es la fuente de verdad (`SPACE`, `RADIUS`, `BORDER`, `SHADOW`, temas). Evita colores y tamaños sueltos.
- **Iconos**: Phosphor, importado por ruta individual (`phosphor-react-native/src/icons/...`) para no cargar los ~1,500 en el bundle.
- **Plataforma**: las variantes usan `.web.tsx` / `.web.ts`, siguiendo el patrón existente.
- **Movimiento**: anima solo `transform` y `opacity`; nunca `height`, `width`, `margin` o `top`. Nada de `scale(0)`. Todo debe respetar `useReduceMotion()`.
- **Accesibilidad**: todo control interactivo necesita `accessibilityRole` y `accessibilityLabel`; los mensajes de error usan `accessibilityRole="alert"`.
- No hay NativeWind ni Tailwind. Los estilos se escriben con `StyleSheet.create`.

---

## Trampas conocidas

- `ios/` y `android/` están ignorados y se generan (CNG). Configura lo nativo en `app.json`; nunca edites esas carpetas.
- `experiments.typedRoutes` está activo: una ruta nueva debe existir antes de que las cadenas de ruta pasen el typecheck. `npm start` regenera `.expo/types`.
- `expo-symbols` solo se usa en restos de plantilla; la iconografía real es Phosphor.
- `promo/capturas/` está ignorado por git porque puede contener datos reales.
- `entrega/` está ignorado: contiene documentos y ZIP de entrega escolar, no código.
- `interfas/` y `docs/` son referencias de diseño, no código que se ejecute.
- Expo Go solo trae los módulos nativos propios. Tras agregar una librería nativa necesitas un dev build (`npx expo run:android`).

---

## Antes de entregar un cambio

1. `npm run lint`
2. `npx tsc --noEmit`
3. `npx tsc --noEmit -p tests`
4. `npm test`
5. Probar en dispositivo los flujos tocados: iniciar sesión, cambiar de rol, registrar una actividad y abrir sin red si el cambio toca datos.
6. Reportar lo que se verificó y lo que no.
