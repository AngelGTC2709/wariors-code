// Contrato de validación de entradas. Los mismos límites se aplican en la base de datos
// (supabase/migrations/20261201120000_validacion_y_permisos.sql); si cambias uno, cambia ambos.
// Este módulo no importa nada para poder probarse directamente con `npm test`.

export const LIMITS = {
  tutorName: { min: 2, max: 80 },
  email: { max: 254 },
  password: { min: 6, max: 72 },
  childName: { min: 2, max: 80 },
  ingredientName: { min: 1, max: 60 },
  challengeText: { min: 1, max: 200 },
  challengePoints: { min: 0, max: 10_000 },
  challengeDays: { max: 366 },
  rewardName: { min: 1, max: 120 },
  rewardCost: { min: 0, max: 100_000 },
  rewardQuantity: { min: 0, max: 1_000 },
  activityMinutes: { min: 1, max: 600 },
  distanceKm: { min: 0.1, max: 100 },
  didacticHours: { min: 0, max: 12 },
  calories: { min: 300, max: 5_000 },
  sleepHours: { min: 0, max: 24 },
  chatMessage: { min: 1, max: 1_000 },
  /** Tamaño máximo de padres.datos_app en UTF-8. La base acepta un poco más por su formato de texto. */
  dataBytes: 5_000_000,
} as const;

export type Check<T> = { value: T; error: null } | { value: null; error: string };

const ok = <T,>(value: T): Check<T> => ({ value, error: null });
const fail = <T,>(error: string): Check<T> => ({ value: null, error });

// Caracteres de control invisibles (no incluye saltos de línea ni tabulador).
const CONTROL_CHARS = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/;

/** Longitud en caracteres visibles (los emojis cuentan como uno). */
export const charLength = (text: string) => [...text].length;

/** Claves de un objeto que no están permitidas. */
export function unexpectedKeys(value: Record<string, unknown>, allowed: readonly string[]): string[] {
  return Object.keys(value).filter(key => !allowed.includes(key));
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** Texto obligatorio u opcional: recorta espacios, revisa longitud y rechaza caracteres de control. */
export function textField(raw: unknown, label: string, limits: { min: number; max: number }, required = true): Check<string> {
  if (raw === undefined || raw === null) raw = '';
  if (typeof raw !== 'string') return fail(`${label}: el valor no es un texto.`);
  const value = raw.trim();
  if (!value) return required ? fail(`${label}: este dato es obligatorio.`) : ok('');
  if (CONTROL_CHARS.test(value)) return fail(`${label}: contiene caracteres no permitidos.`);
  const length = charLength(value);
  if (length < limits.min) return fail(`${label}: escribe al menos ${limits.min} caracteres.`);
  if (length > limits.max) return fail(`${label}: puede tener hasta ${limits.max} caracteres.`);
  return ok(value);
}

/** Entero dentro de un rango. Acepta número o texto con solo dígitos. */
export function integerField(raw: unknown, label: string, limits: { min: number; max: number }): Check<number> {
  let value: number;
  if (typeof raw === 'number') {
    value = raw;
  } else if (typeof raw === 'string' && /^\d{1,9}$/.test(raw.trim())) {
    value = Number(raw.trim());
  } else {
    return fail(`${label}: escribe un número entero.`);
  }
  if (!Number.isSafeInteger(value)) return fail(`${label}: escribe un número entero.`);
  if (value < limits.min || value > limits.max) return fail(`${label}: debe estar entre ${limits.min} y ${limits.max}.`);
  return ok(value);
}

/** Decimal con hasta dos decimales (acepta coma o punto) dentro de un rango. */
export function decimalField(raw: unknown, label: string, limits: { min: number; max: number }): Check<number> {
  let value: number;
  if (typeof raw === 'number') {
    value = raw;
  } else if (typeof raw === 'string' && /^\d{1,4}(?:[.,]\d{1,2})?$/.test(raw.trim())) {
    value = Number(raw.trim().replace(',', '.'));
  } else {
    return fail(`${label}: escribe un número, por ejemplo 2.5.`);
  }
  if (!Number.isFinite(value)) return fail(`${label}: escribe un número válido.`);
  if (value < limits.min || value > limits.max) return fail(`${label}: debe estar entre ${limits.min} y ${limits.max}.`);
  return ok(value);
}

/** Identificador numérico positivo (llaves de la base de datos). */
export function idField(raw: unknown, label: string): Check<number> {
  return typeof raw === 'number' && Number.isSafeInteger(raw) && raw > 0 ? ok(raw) : fail(`${label}: elige una opción válida.`);
}

/** Fecha real en formato AAAA-MM-DD. */
export function isoDateField(raw: unknown, label: string): Check<string> {
  if (typeof raw !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(raw)) return fail(`${label}: elige una fecha válida.`);
  const date = new Date(`${raw}T00:00:00.000Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== raw) return fail(`${label}: elige una fecha válida.`);
  return ok(raw);
}

const daysBetween = (a: string, b: string) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86_400_000);

function shape(input: unknown, allowed: readonly string[], what: string): string | null {
  if (!isRecord(input)) return `${what}: los datos no tienen el formato esperado.`;
  const extra = unexpectedKeys(input, allowed);
  return extra.length ? `${what}: se recibieron campos no permitidos (${extra.join(', ')}).` : null;
}

function first<T>(checks: Check<unknown>[], build: () => T): Check<T> {
  const failed = checks.find(check => check.error);
  return failed?.error ? fail(failed.error) : ok(build());
}

// ---------- Validadores por formulario ----------

export function validateChallenge(input: unknown) {
  const problem = shape(input, ['descripcion_reto', 'puntos_de_recompensa', 'fecha_inicio', 'fecha_limite'], 'Reto');
  if (problem) return fail<never>(problem);
  const value = input as Record<string, unknown>;
  const text = textField(value.descripcion_reto, 'Descripción del reto', LIMITS.challengeText);
  const points = integerField(value.puntos_de_recompensa, 'Puntos del reto', LIMITS.challengePoints);
  const starts = isoDateField(value.fecha_inicio, 'Fecha de inicio');
  const ends = isoDateField(value.fecha_limite, 'Fecha límite');
  const result = first([text, points, starts, ends], () => ({
    descripcion_reto: text.value as string,
    puntos_de_recompensa: points.value as number,
    fecha_inicio: starts.value as string,
    fecha_limite: ends.value as string,
  }));
  if (result.error !== null) return result;
  const days = daysBetween(result.value.fecha_inicio, result.value.fecha_limite);
  if (days < 0) return fail<never>('La fecha límite no puede ser anterior al inicio.');
  if (days > LIMITS.challengeDays.max) return fail<never>(`Un reto puede durar hasta ${LIMITS.challengeDays.max} días.`);
  return result;
}

export const REWARD_STATES = ['activa', 'inactiva', 'agotada'] as const;

export function validateReward(input: unknown) {
  const problem = shape(input, ['nombre_premio', 'costo_en_puntos', 'cantidad_disponible', 'estado'], 'Recompensa');
  if (problem) return fail<never>(problem);
  const value = input as Record<string, unknown>;
  const name = textField(value.nombre_premio, 'Nombre del premio', LIMITS.rewardName);
  const cost = integerField(value.costo_en_puntos, 'Costo en puntos', LIMITS.rewardCost);
  const quantity = integerField(value.cantidad_disponible, 'Cantidad total', LIMITS.rewardQuantity);
  const state = REWARD_STATES.includes(value.estado as never) ? ok(value.estado as (typeof REWARD_STATES)[number]) : fail<never>('Estado de la recompensa: elige una opción válida.');
  return first([name, cost, quantity, state], () => ({
    nombre_premio: name.value as string,
    costo_en_puntos: cost.value as number,
    cantidad_disponible: quantity.value as number,
    estado: state.value as (typeof REWARD_STATES)[number],
  }));
}

export function validatePhysicalActivity(input: unknown) {
  const problem = shape(input, ['id_reto', 'id_tipo_deporte', 'id_intensidad', 'distancia_km', 'tiempo_minutos'], 'Actividad física');
  if (problem) return fail<never>(problem);
  const value = input as Record<string, unknown>;
  const challenge = idField(value.id_reto, 'Reto');
  const sport = idField(value.id_tipo_deporte, 'Deporte');
  const intensity = idField(value.id_intensidad, 'Intensidad');
  const distance = value.distancia_km === null ? ok(null) : decimalField(value.distancia_km, 'Distancia (km)', LIMITS.distanceKm);
  const minutes = value.tiempo_minutos === null ? ok(null) : integerField(value.tiempo_minutos, 'Tiempo (minutos)', LIMITS.activityMinutes);
  return first([challenge, sport, intensity, distance, minutes], () => ({
    id_reto: challenge.value as number,
    id_tipo_deporte: sport.value as number,
    id_intensidad: intensity.value as number,
    distancia_km: distance.value as number | null,
    tiempo_minutos: minutes.value as number | null,
  }));
}

export function validateDidacticActivity(input: unknown) {
  const problem = shape(input, ['id_reto', 'id_materia', 'duracion_horas', 'duracion_minutos'], 'Actividad didáctica');
  if (problem) return fail<never>(problem);
  const value = input as Record<string, unknown>;
  const challenge = idField(value.id_reto, 'Reto');
  const subject = idField(value.id_materia, 'Materia');
  const hours = integerField(value.duracion_horas, 'Horas', LIMITS.didacticHours);
  const minutes = integerField(value.duracion_minutos, 'Minutos', { min: 0, max: 59 });
  const result = first([challenge, subject, hours, minutes], () => ({
    id_reto: challenge.value as number,
    id_materia: subject.value as number,
    duracion_horas: hours.value as number,
    duracion_minutos: minutes.value as number,
  }));
  if (result.error !== null) return result;
  if (result.value.duracion_horas === 0 && result.value.duracion_minutos === 0) return fail<never>('La actividad didáctica debe durar al menos 1 minuto.');
  return result;
}

export function validateMealPlanFields(input: { calories: unknown; starts: unknown; ends: unknown }) {
  const calories = integerField(input.calories, 'Meta de calorías diarias', LIMITS.calories);
  const starts = isoDateField(input.starts, 'Fecha de inicio');
  const ends = isoDateField(input.ends, 'Fecha de fin');
  const result = first([calories, starts, ends], () => ({ calories: calories.value as number, starts: starts.value as string, ends: ends.value as string }));
  if (result.error !== null) return result;
  if (result.value.ends < result.value.starts) return fail<never>('La fecha de fin no puede ser anterior al inicio.');
  return result;
}

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateCredentials(input: { email: unknown; password: unknown; name?: unknown }, registering: boolean) {
  const email = textField(input.email, 'Correo electrónico', { min: 3, max: LIMITS.email.max });
  if (email.error) return fail<never>(email.error);
  const normalized = (email.value as string).toLocaleLowerCase('es-MX');
  if (!EMAIL.test(normalized)) return fail<never>('Escribe un correo electrónico válido.');
  if (typeof input.password !== 'string' || input.password.length < LIMITS.password.min) {
    return fail<never>(`La contraseña debe tener al menos ${LIMITS.password.min} caracteres.`);
  }
  if (input.password.length > LIMITS.password.max) return fail<never>(`La contraseña puede tener hasta ${LIMITS.password.max} caracteres.`);
  let name = '';
  if (registering) {
    const check = textField(input.name, 'Nombre', LIMITS.tutorName);
    if (check.error) return fail<never>(check.error);
    name = check.value as string;
  }
  return ok({ email: normalized, password: input.password, name });
}

export function validateChatMessage(raw: unknown) {
  return textField(raw, 'Mensaje', LIMITS.chatMessage);
}

export function validateSleepHours(raw: unknown) {
  return decimalField(raw, 'Horas de sueño', LIMITS.sleepHours);
}

// ---------- Espacio familiar (padres.datos_app) ----------

/** Claves de primer nivel de UnifiedData. La base de datos rechaza claves nuevas fuera de esta lista. */
export const UNIFIED_DATA_KEYS = [
  'version', 'nutribot', 'warriorKids', 'accounts', 'profileLinks', 'archivedProfiles', 'weeklyMeals',
  'avatarSelections', 'dailyLogs', 'childProgress', 'missionClaims', 'tutorPin', 'progressSharingEnabled',
  'soundEnabled', 'themeMode', 'profileColors', 'familyAssignments', 'rewardRequests', 'mealPlans',
] as const;

/** Bytes que ocupa un texto en UTF-8. */
export function utf8ByteLength(text: string): number {
  let bytes = 0;
  for (let i = 0; i < text.length; i += 1) {
    const code = text.charCodeAt(i);
    if (code < 0x80) bytes += 1;
    else if (code < 0x800) bytes += 2;
    else if (code >= 0xd800 && code <= 0xdbff) {
      bytes += 4;
      i += 1;
    } else bytes += 3;
  }
  return bytes;
}

/**
 * Revisa el sobre del espacio familiar antes de enviarlo: tamaño y claves inesperadas. Las claves
 * que ya existían en la versión anterior se conservan para no romper datos guardados antes.
 */
export function checkDataEnvelope(next: unknown, previous: unknown): string | null {
  if (!isRecord(next)) return 'Los datos del espacio familiar no tienen el formato esperado.';
  const previousKeys = isRecord(previous) ? Object.keys(previous) : [];
  const extra = unexpectedKeys(next, [...UNIFIED_DATA_KEYS, ...previousKeys]);
  if (extra.length) return `Los datos traen campos no permitidos: ${extra.join(', ')}.`;
  if (utf8ByteLength(JSON.stringify(next)) > LIMITS.dataBytes) {
    return 'El espacio familiar superó el tamaño permitido, así que este cambio no se guardó.';
  }
  return null;
}
