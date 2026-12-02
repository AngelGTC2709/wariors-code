import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { MEAL_SCHEDULE, mealAt, mealAtMinutes, nextMealChange, toMinutes, validateMealSchedule, type MealSlot } from '../src/features/unified/meal-schedule.ts';

const at = (hhmm: string) => {
  const [h, m] = hhmm.split(':').map(Number);
  return new Date(2026, 11, 1, h, m, 0, 0);
};

describe('comida según la hora local', () => {
  it('el horario configurado es válido', () => {
    assert.equal(validateMealSchedule(MEAL_SCHEDULE), null);
  });

  it('muestra desayuno, comida o cena en su franja', () => {
    assert.equal(mealAt(at('07:30')), 'desayuno');
    assert.equal(mealAt(at('14:15')), 'comida');
    assert.equal(mealAt(at('20:45')), 'cena');
  });

  it('en los límites cada minuto pertenece a una sola comida', () => {
    assert.equal(mealAt(at('11:59')), 'desayuno');
    assert.equal(mealAt(at('12:00')), 'comida');
    assert.equal(mealAt(at('17:59')), 'comida');
    assert.equal(mealAt(at('18:00')), 'cena');
    assert.equal(mealAt(at('23:59')), 'cena');
    assert.equal(mealAt(at('00:00')), 'desayuno');
  });

  it('cubre los 1440 minutos del día sin huecos ni empalmes', () => {
    const counts = { desayuno: 0, comida: 0, cena: 0 };
    for (let minute = 0; minute < 1440; minute += 1) counts[mealAtMinutes(minute)] += 1;
    assert.deepEqual(counts, { desayuno: 720, comida: 360, cena: 360 });
  });

  it('rechaza minutos fuera del día', () => {
    assert.throws(() => mealAtMinutes(-1), RangeError);
    assert.throws(() => mealAtMinutes(1440), RangeError);
    assert.throws(() => mealAtMinutes(12.5), RangeError);
  });

  it('calcula el siguiente cambio de comida', () => {
    assert.deepEqual(nextMealChange(at('11:59')), at('12:00'));
    assert.deepEqual(nextMealChange(at('12:00')), at('18:00'));
    const tomorrow = nextMealChange(at('22:10'));
    assert.equal(tomorrow.getDate(), 2);
    assert.equal(tomorrow.getHours(), 0);
  });
});

describe('configuración del horario', () => {
  const base: MealSlot[] = [...MEAL_SCHEDULE];

  it('lee horas HH:MM y rechaza formatos inválidos', () => {
    assert.equal(toMinutes('00:00'), 0);
    assert.equal(toMinutes('18:30'), 1110);
    assert.equal(toMinutes('24:00'), null);
    assert.equal(toMinutes('7:00'), null);
    assert.equal(toMinutes('12:60'), null);
  });

  it('exige empezar a medianoche, en orden y sin repetir comidas', () => {
    assert.ok(validateMealSchedule([]));
    assert.ok(validateMealSchedule([{ ...base[0], desde: '05:00' }, base[1], base[2]]));
    assert.ok(validateMealSchedule([base[0], { ...base[1], desde: '19:00' }, base[2]]));
    assert.ok(validateMealSchedule([base[0], base[1], { ...base[2], meal: 'comida' }]));
    assert.ok(validateMealSchedule([base[0], { ...base[1], desde: 'mediodía' }, base[2]]));
  });

  it('un horario mal configurado no se usa en silencio', () => {
    assert.throws(() => mealAtMinutes(600, [base[1], base[2]]));
  });

  it('un horario distinto cambia la comida sin tocar el código', () => {
    const custom: MealSlot[] = [base[0], { ...base[1], desde: '13:30' }, { ...base[2], desde: '19:00' }];
    assert.equal(mealAt(at('13:29'), custom), 'desayuno');
    assert.equal(mealAt(at('13:30'), custom), 'comida');
    assert.equal(mealAt(at('18:59'), custom), 'comida');
    assert.equal(mealAt(at('19:00'), custom), 'cena');
  });
});
