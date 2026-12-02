<p align="center">
  <img src="assets/images/wk-logo.png" width="150" alt="Warrior Kids" />
</p>

<h1 align="center">Warrior Kids</h1>

<p align="center">
  Aplicación móvil familiar para acompañar hábitos saludables: agua, alimentación, descanso, ánimo y movimiento.
</p>

<p align="center">
  <img alt="Expo SDK" src="https://img.shields.io/badge/Expo_SDK-58-000020" />
  <img alt="React Native" src="https://img.shields.io/badge/React_Native-0.88-61DAFB" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-estricto-3178C6" />
  <img alt="Supabase" src="https://img.shields.io/badge/Supabase-Auth_·_Postgres_·_Realtime-3ECF8E" />
</p>

---

## ¿Qué es?

Warrior Kids es una aplicación para Android, iOS y web, en español de México, pensada para que una familia registre y sostenga hábitos saludables. Una sola cuenta de tutor administra los perfiles infantiles de la casa, y la aplicación distingue dos experiencias: **Tutor** y **Niñez**.

La idea central es que el hábito se sostiene cuando toda la familia participa y el progreso se ve. Por eso el registro diario convive con puntos, insignias, retos, recompensas y la aprobación del adulto.

Los datos viven en Supabase y se sincronizan entre dispositivos. En Android e iOS la app guarda una copia cifrada en el teléfono, así que puede abrirse y usarse sin internet.

---

## Funcionalidades

### Persona tutora
- Alta y edición de perfiles infantiles con avatar, fecha de nacimiento, medidas y dictamen del especialista.
- Aprobación de actividades físicas con evidencia fotográfica.
- Gestión de retos, recompensas y planes por perfil.
- Catálogo de recetas con búsqueda y filtros, y menú semanal de desayuno, comida y cena.
- Ajustes de privacidad, control parental y preferencias de la experiencia.

### Niñez
- Inicio con secciones plegables y gráfica semanal de agua, alimentación y descanso.
- Registro de agua, grupos de alimentos, ánimo y horas de descanso.
- Actividades de movimiento con escenas animadas y consejos de seguridad.
- Logros, puntos e insignias.

### Transversal
- **Sincronización en tiempo real** entre dispositivos de la misma cuenta.
- **Modo sin conexión** en Android e iOS con copia cifrada AES-256-GCM.
- **Resolución de conflictos** cuando dos dispositivos guardan a la vez, sin sobrescribir datos.
- **Control parental real**: volver de Niñez a Tutor exige la contraseña de la cuenta.
- **Recuperación de contraseña** por correo con enlace de un solo uso.
- **NutriBot**, asistente educativo que responde con IA desde el servidor.
- **Accesibilidad**: respeta la preferencia de movimiento reducido y usa etiquetas para lectores de pantalla.

---

## Tecnologías

| Pieza | Uso |
| --- | --- |
| Expo SDK 58 + React Native 0.88 | Aplicación multiplataforma |
| TypeScript estricto | Tipado del código y de las pruebas |
| Expo Router | Navegación por rutas y enlaces profundos |
| Supabase | Autenticación, Postgres, Realtime, Storage y Edge Functions |
| Reanimated 4 + Worklets | Animaciones en el hilo de interfaz |
| Phosphor Icons | Iconografía vectorial |
| expo-secure-store + expo-crypto | Llave y copia local cifrada |
| Gemini API | Respuestas de NutriBot (solo desde el servidor) |

---

## Requisitos

- **Node.js 24 o superior** (las pruebas usan el runner nativo de Node con archivos `.ts`).
- **npm** (el proyecto usa `package-lock.json`).
- Una **cuenta de Supabase** con un proyecto propio.
- Opcional: **Expo Go** para probar en el teléfono, o un dev build si agregas módulos nativos.

---

## Puesta en marcha

```bash
# 1. Clona el repositorio
git clone https://github.com/AngelGTC2709/wariors-code.git
cd wariors-code

# 2. Instala dependencias
npm install

# 3. Crea el archivo de variables de entorno
#    (ver la sección siguiente)
```

Crea `.env.local` en la raíz:

```env
EXPO_PUBLIC_SUPABASE_URL=https://tu-proyecto.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=tu-clave-anonima
```

> Nunca uses una clave `service_role` ni `sb_secret_` aquí. Las variables `EXPO_PUBLIC_*` terminan dentro del paquete que se instala en el teléfono.

Después ejecuta el SQL de configuración (siguiente sección) y arranca:

```bash
npm start          # Expo; también regenera los tipos de rutas
npm run android    # o ios / web
```

---

## Configuración de Supabase

1. **Esquema y políticas.** Abre *SQL Editor* y ejecuta [`supabase/setup.sql`](./supabase/setup.sql). El script asume que `public.padres` ya existe con `id_padre uuid` como llave primaria y foránea a `auth.users(id)`. Agrega `datos_app` y `datos_app_version`, crea la fila de cada tutor nuevo por trigger, completa las cuentas existentes, configura RLS, publica `padres` en Realtime y crea el bucket privado `activity-evidence`.

2. **Autenticación.** En *Authentication* habilita el proveedor **Email**. Si dejas activa la confirmación de correo, cada persona debe confirmar su dirección antes de iniciar sesión.

3. **Enlaces de recuperación.** En *Authentication → URL Configuration → Redirect URLs* agrega:
   - Builds instaladas: `warriorkids://reset-password`
   - Expo Go: `exp://<host>:<puerto>/--/reset-password`
   - Web: el dominio publicado o el callback de desarrollo

4. **Plantilla de correo.** En *Authentication → Email Templates → Reset Password* usa un enlace que entregue el token a la app:

   ```html
   <a href="{{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=recovery">Restablecer contraseña</a>
   ```

5. **NutriBot (opcional).** En *Edge Functions → Secrets* agrega `GEMINI_API_KEY` y despliega `supabase/functions/nutribot-chat`. Mantén activada la verificación JWT: la función solo acepta sesiones iniciadas. La clave nunca llega a la aplicación.

Detalle completo del flujo, incluidas las migraciones de perfiles y recetas, en [`AGENTS.md`](./AGENTS.md).

---

## Estructura del proyecto

```
src/
├── app/                      Rutas de Expo Router (delgadas, solo delegan)
│   ├── _layout.tsx           Stack raíz, tema y splash
│   ├── index.tsx             "/"          → UnifiedApp
│   ├── familiar.tsx          "/familiar"  → UnifiedApp
│   └── reset-password.tsx    "/reset-password"
├── features/unified/         Núcleo de la aplicación
│   ├── screen.tsx            Pantallas, estado de sesión y navegación
│   ├── design.tsx            Componentes visuales (hoja inferior, tarjetas, barras)
│   ├── ui.tsx                Primitivas: botones, campos, iconos
│   ├── tokens.ts             Sistema de diseño: colores, espacios, temas
│   ├── motion.tsx            Animaciones y preferencia de movimiento reducido
│   ├── cloud-data.ts         Lectura/escritura en Supabase, Realtime y Storage
│   ├── offline-cache.ts      Copia cifrada del espacio familiar
│   ├── offline-merge.ts      Reglas puras de red y combinación de cambios
│   ├── model.ts              Esquema UnifiedData y validación
│   ├── progress-rules.ts     Reglas de puntos, retos y actividades
│   ├── child-profile-validation.ts  Validación de captura del perfil
│   ├── database-management.tsx      Gestión de retos y recompensas
│   ├── database-activities.tsx      Actividades de los retos
│   ├── plato.tsx / avatar.tsx / date-field.tsx / format.ts / utils.ts
│   └── animations/           Escenas animadas del jaguar
├── lib/                      Cliente Supabase, cifrado y utilidades
├── constants/                Catálogos de contenido (recetas, actividades, avatares)
├── components/               Restos de la plantilla de Expo (sin uso)
└── hooks/                    Hooks de tema y web

supabase/                     SQL de configuración, migraciones y Edge Function
tests/                        Pruebas de lógica pura con `node --test`
docs/                         Guías de diseño e iconografía
interfas/                     PDFs de referencia de la interfaz
promo/                        Material de difusión (capturas y videos; no versionado)
```

---

## Scripts

| Comando | Qué hace |
| --- | --- |
| `npm start` | Inicia Expo y regenera los tipos de rutas |
| `npm run android` | Abre la app en Android |
| `npm run ios` | Abre la app en iOS |
| `npm run web` | Abre la app en el navegador |
| `npm run lint` | Revisa el código con ESLint (la primera vez tarda minutos) |
| `npm test` | Ejecuta las pruebas de lógica pura |
| `npm run build:android:apk` | Compila un APK de distribución interna |
| `npm run build:ios:ipa` | Compila una IPA de distribución interna |

Para instalar una dependencia de Expo o React Native usa **siempre**:

```bash
npx expo install <paquete>
```

Así se resuelve la versión compatible con el SDK. `npm install <paquete>` puede traer una versión incompatible.

---

## Verificación antes de subir cambios

```bash
npm run lint
npx tsc --noEmit
npx tsc --noEmit -p tests
npm test
```

El proyecto no tiene integración continua ni pruebas de componentes. La línea base es **cero errores de tipos** y **dos advertencias de ESLint** en `src/hooks/use-color-scheme.web.ts` (variables sin usar).

---

## Compilar un APK

```bash
npx eas-cli@latest login
npm run build:android:apk
```

`eas.json` solo define el perfil `preview`. Para compilar en la nube, agrega `EXPO_PUBLIC_SUPABASE_URL` y `EXPO_PUBLIC_SUPABASE_ANON_KEY` en *expo.dev → Settings → Environment variables* con entorno `preview`: `.env.local` no se envía a las compilaciones remotas.

---

## Modo sin conexión

En Android e iOS, al iniciar sesión se guardan la sesión y una copia del espacio familiar cifradas con AES-256-GCM. La llave se genera en el dispositivo y vive en el almacén seguro del sistema.

- Al abrir sin red se usa esa copia y se restaura el último modo y perfil.
- Los cambios se marcan como pendientes y se suben al volver la conexión.
- Si otro dispositivo guardó mientras tanto, la app combina ambos cambios en lugar de sobrescribir.
- Sin red no funcionan Gestión, las fotos de evidencia, NutriBot, el registro de datos de salud ni volver de Niñez a Tutor.
- Cerrar sesión borra la copia y se bloquea si quedan cambios sin subir.
- En web no se guarda nada: la sesión termina al cerrar la pestaña.

---

## Seguridad y privacidad

- Autenticación con correo y contraseña solo para tutores; los perfiles infantiles no tienen credenciales.
- RLS en Postgres: cada cuenta solo puede leer y actualizar su propia fila.
- Las fotografías se guardan en un bucket privado por carpeta de usuario y se consultan con URL firmadas.
- El control parental verifica la contraseña con Supabase y aplica bloqueo temporal tras varios intentos.
- La clave de Gemini vive únicamente en el servidor.

---

## Problemas comunes

| Síntoma | Causa probable |
| --- | --- |
| «No se pudo conectar con tu espacio familiar» | Falta `.env.local`, tiene valores incorrectos o no se ejecutó `setup.sql` |
| El inicio de sesión funciona pero el espacio está vacío | La cuenta no tiene fila en `padres`; vuelve a ejecutar `setup.sql` para completar perfiles |
| El correo de recuperación no abre la app | Falta la Redirect URL `warriorkids://reset-password` |
| NutriBot no responde | Falta `GEMINI_API_KEY` en los secretos de la Edge Function |
| «Los datos cambiaron en otro dispositivo» | Otro dispositivo guardó antes; recarga para combinar los cambios |
| Un módulo nativo no existe en Expo Go | Ese paquete requiere un dev build: `npx expo run:android` |
| Cambios que no aparecen al guardar | La sesión expiró: vuelve a iniciar sesión |

---

## Documentación adicional

- [`AGENTS.md`](./AGENTS.md) — arquitectura, flujo de datos, convenciones y trampas del proyecto.
- [`docs/diseno/GUIA_IMPLEMENTACION.md`](./docs/diseno/GUIA_IMPLEMENTACION.md) — guía de implementación visual.
- [`interfas/`](./interfas) — PDFs de referencia de la interfaz en español.
- [`supabase/setup.sql`](./supabase/setup.sql) — configuración completa de la base de datos.

---

## Aviso

Las recetas, el menú y el Plato del Buen Comer son material educativo, no indicaciones médicas. Las actividades físicas requieren supervisión de una persona adulta. NutriBot no da diagnósticos ni tratamientos; ante cualquier duda de salud, consulta a un profesional.

La información de salud de menores es sensible: no compartas capturas con datos reales y nunca subas credenciales al repositorio.

---

## Licencia

MIT. Consulta [`LICENSE`](./LICENSE).
