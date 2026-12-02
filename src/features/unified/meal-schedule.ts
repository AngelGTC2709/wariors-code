// Horario del menú infantil: qué comida se muestra según la hora local del dispositivo.
// La app no tiene una zona horaria propia: usa la del teléfono (Date local), igual que el resto
// de los registros diarios. Para cambiar los horarios, edita solo MEAL_SCHEDULE.
// Este módulo no importa nada para poder probarse directamente con `npm test`.

export type ScheduledMeal = 'desayuno' | 'comida' | 'cena';

export type MealSlot = { meal: ScheduledMeal; label: string; desde: string };

/**
 * Cada comida empieza en `desde` (HH:MM, 24 h) y dura hasta que empieza la siguiente; la última
 * llega hasta las 23:59. Así cada minuto pertenece a una sola comida y en los límites nunca se
 * muestran dos a la vez. Desde medianoche se muestra el desayuno del día que empieza.
 */
export const MEAL_SCHEDULE: readonly MealSlot[] = [
  { meal: 'desayuno', label: 'Desayuno', desde: '00:00' },
  { meal: 'comida', label: 'Comida', desde: '12:00' },
  { meal: 'cena', label: 'Cena', desde: '18:00' },
];

const MINUTES_PER_DAY = 24 * 60;

/** "HH:MM" a minutos desde medianoche; null si el formato o la hora no son válidos. */
export function toMinutes(hhmm: string): number | null {
  const match = /^(\d{2}):(\d{2})$/.exec(hhmm);
  if (!match) return null;
  const hours = Number(match[1]);
  const minutes = Number(match[2]);
  if (hours > 23 || minutes > 59) return null;
  return hours * 60 + minutes;
}

/** Devuelve un mensaje si el horario está mal configurado; null si es válido. */
export function validateMealSchedule(schedule: readonly MealSlot[]): string | null {
  if (!schedule.length) return 'El horario de comidas está vacío.';
  const starts = schedule.map(slot => toMinutes(slot.desde));
  if (starts.some(start => start === null)) return 'Cada comida necesita una hora de inicio en formato HH:MM.';
  if (starts[0] !== 0) return 'La primera comida debe empezar a las 00:00 para cubrir todo el día.';
  for (let i = 1; i < starts.length; i += 1) {
    if ((starts[i] as number) <= (starts[i - 1] as number)) return 'Las horas de inicio deben ir en orden y sin repetirse.';
  }
  if (new Set(schedule.map(slot => slot.meal)).size !== schedule.length) return 'Cada comida debe aparecer una sola vez.';
  return null;
}

/** Comida que corresponde a un minuto del día (0 a 1439). */
export function mealAtMinutes(minuteOfDay: number, schedule: readonly MealSlot[] = MEAL_SCHEDULE): ScheduledMeal {
  if (!Number.isInteger(minuteOfDay) || minuteOfDay < 0 || minuteOfDay >= MINUTES_PER_DAY) {
    throw new RangeError('El minuto del día debe ser un entero entre 0 y 1439.');
  }
  const problem = validateMealSchedule(schedule);
  if (problem) throw new Error(problem);
  let current = schedule[0].meal;
  for (const slot of schedule) {
    if ((toMinutes(slot.desde) as number) <= minuteOfDay) current = slot.meal;
  }
  return current;
}

/** Comida que corresponde a la hora local de `date`. */
export function mealAt(date: Date, schedule: readonly MealSlot[] = MEAL_SCHEDULE): ScheduledMeal {
  return mealAtMinutes(date.getHours() * 60 + date.getMinutes(), schedule);
}

/** Momento local en que cambia la comida mostrada; sirve para actualizar la vista justo a tiempo. */
export function nextMealChange(date: Date, schedule: readonly MealSlot[] = MEAL_SCHEDULE): Date {
  const minute = date.getHours() * 60 + date.getMinutes();
  const next = schedule.map(slot => toMinutes(slot.desde) as number).find(start => start > minute);
  const target = new Date(date);
  target.setSeconds(0, 0);
  if (next === undefined) {
    target.setDate(target.getDate() + 1);
    target.setHours(0, 0, 0, 0);
  } else {
    target.setHours(Math.floor(next / 60), next % 60, 0, 0);
  }
  return target;
}
