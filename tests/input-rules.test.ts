import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import {
  LIMITS,
  UNIFIED_DATA_KEYS,
  checkDataEnvelope,
  decimalField,
  integerField,
  isoDateField,
  textField,
  utf8ByteLength,
  validateChallenge,
  validateChatMessage,
  validateCredentials,
  validateDidacticActivity,
  validateMealPlanFields,
  validatePhysicalActivity,
  validateReward,
  validateSleepHours,
} from '../src/features/unified/input-rules.ts';

const challenge = { descripcion_reto: 'Caminar en familia', puntos_de_recompensa: '50', fecha_inicio: '2026-12-01', fecha_limite: '2026-12-07' };
const reward = { nombre_premio: 'Tarde de juegos', costo_en_puntos: '100', cantidad_disponible: '2', estado: 'activa' };
const physical = { id_reto: 1, id_tipo_deporte: 2, id_intensidad: 3, distancia_km: 1.5, tiempo_minutos: 30 };
const didactic = { id_reto: 1, id_materia: 4, duracion_horas: 0, duracion_minutos: 45 };

describe('texto', () => {
  it('recorta espacios y acepta texto válido', () => {
    assert.deepEqual(textField('  Hola  ', 'Nombre', { min: 1, max: 10 }), { value: 'Hola', error: null });
  });

  it('rechaza vacíos, otros tipos, longitud excesiva y caracteres de control', () => {
    assert.ok(textField('   ', 'Nombre', { min: 1, max: 10 }).error);
    assert.ok(textField(42, 'Nombre', { min: 1, max: 10 }).error);
    assert.ok(textField({ texto: 'x' }, 'Nombre', { min: 1, max: 10 }).error);
    assert.ok(textField('a'.repeat(11), 'Nombre', { min: 1, max: 10 }).error);
    assert.ok(textField('Hola\u0000', 'Nombre', { min: 1, max: 10 }).error);
  });

  it('cuenta emojis como un carácter y permite opcionales vacíos', () => {
    assert.equal(textField('🍎🍎', 'Nombre', { min: 1, max: 2 }).error, null);
    assert.deepEqual(textField('', 'Otras alergias', { min: 1, max: 60 }, false), { value: '', error: null });
  });

  it('guarda texto con apariencia de inyección como texto literal, sin interpretarlo', () => {
    const text = "Robert'); DROP TABLE retos;--";
    assert.equal(textField(text, 'Descripción', { min: 1, max: 200 }).value, text);
  });
});

describe('números y fechas', () => {
  it('acepta enteros como número o como texto de dígitos', () => {
    assert.equal(integerField('15', 'Puntos', { min: 0, max: 100 }).value, 15);
    assert.equal(integerField(15, 'Puntos', { min: 0, max: 100 }).value, 15);
  });

  it('rechaza texto, decimales, notación científica, negativos, infinitos y valores fuera de rango', () => {
    for (const raw of ['abc', '1.5', '1e3', '-5', '', ' ', Number.NaN, Number.POSITIVE_INFINITY, 2.5, '12abc', null, undefined, true]) {
      assert.ok(integerField(raw, 'Puntos', { min: 0, max: 100 }).error, `debió rechazar ${String(raw)}`);
    }
    assert.ok(integerField('101', 'Puntos', { min: 0, max: 100 }).error);
    assert.ok(integerField(-1, 'Puntos', { min: 0, max: 100 }).error);
  });

  it('acepta decimales con coma o punto y rechaza formatos raros', () => {
    assert.equal(decimalField('2,5', 'Distancia', { min: 0.1, max: 100 }).value, 2.5);
    assert.ok(decimalField('2.555', 'Distancia', { min: 0.1, max: 100 }).error);
    assert.ok(decimalField('0', 'Distancia', { min: 0.1, max: 100 }).error);
  });

  it('solo acepta fechas reales en formato AAAA-MM-DD', () => {
    assert.equal(isoDateField('2026-02-28', 'Fecha').error, null);
    assert.ok(isoDateField('2026-02-30', 'Fecha').error);
    assert.ok(isoDateField('01/12/2026', 'Fecha').error);
    assert.ok(isoDateField(20261201, 'Fecha').error);
  });
});

describe('formularios de Gestión', () => {
  it('reto válido se normaliza', () => {
    assert.deepEqual(validateChallenge(challenge).value, { ...challenge, puntos_de_recompensa: 50 });
  });

  it('reto: obligatorios, rangos, fechas y campos inesperados', () => {
    assert.ok(validateChallenge({ ...challenge, descripcion_reto: '' }).error);
    assert.ok(validateChallenge({ ...challenge, puntos_de_recompensa: '' }).error);
    assert.ok(validateChallenge({ ...challenge, puntos_de_recompensa: String(LIMITS.challengePoints.max + 1) }).error);
    assert.ok(validateChallenge({ ...challenge, fecha_limite: '2026-11-30' }).error);
    assert.ok(validateChallenge({ ...challenge, fecha_limite: '2028-01-01' }).error);
    assert.ok(validateChallenge({ ...challenge, id_padre: 'otro-usuario' }).error, 'no se debe poder elegir el dueño');
    assert.ok(validateChallenge('reto').error);
  });

  it('recompensa: estado permitido, rangos y campos inesperados', () => {
    assert.equal(validateReward(reward).value?.costo_en_puntos, 100);
    assert.ok(validateReward({ ...reward, estado: 'regalada' }).error);
    assert.ok(validateReward({ ...reward, costo_en_puntos: '-1' }).error);
    assert.ok(validateReward({ ...reward, cantidad_disponible: '5000' }).error);
    assert.ok(validateReward({ ...reward, nombre_premio: 'x'.repeat(LIMITS.rewardName.max + 1) }).error);
    assert.ok(validateReward({ ...reward, id_recompensa: 9 }).error);
  });

  it('actividades: identificadores, rangos y duración mínima', () => {
    assert.equal(validatePhysicalActivity(physical).error, null);
    assert.equal(validatePhysicalActivity({ ...physical, distancia_km: null, tiempo_minutos: null }).error, null);
    assert.ok(validatePhysicalActivity({ ...physical, id_reto: 0 }).error);
    assert.ok(validatePhysicalActivity({ ...physical, id_reto: '1' }).error);
    assert.ok(validatePhysicalActivity({ ...physical, distancia_km: 500 }).error);
    assert.ok(validatePhysicalActivity({ ...physical, tiempo_minutos: 0 }).error);
    assert.equal(validateDidacticActivity(didactic).error, null);
    assert.ok(validateDidacticActivity({ ...didactic, duracion_minutos: 0 }).error);
    assert.ok(validateDidacticActivity({ ...didactic, duracion_minutos: 75 }).error);
    assert.ok(validateDidacticActivity({ ...didactic, duracion_horas: 13 }).error);
  });

  it('plan alimenticio: meta calórica en rango y fechas en orden', () => {
    assert.equal(validateMealPlanFields({ calories: '1800', starts: '2026-12-01', ends: '2026-12-31' }).value?.calories, 1800);
    assert.ok(validateMealPlanFields({ calories: '50', starts: '2026-12-01', ends: '2026-12-31' }).error);
    assert.ok(validateMealPlanFields({ calories: '1800', starts: '2026-12-31', ends: '2026-12-01' }).error);
  });
});

describe('cuenta, chat y hábitos', () => {
  it('credenciales: correo válido, contraseña entre 6 y 72 y nombre al registrarse', () => {
    assert.equal(validateCredentials({ email: ' Familia@Ejemplo.com ', password: 'secreta1' }, false).value?.email, 'familia@ejemplo.com');
    assert.ok(validateCredentials({ email: 'sin-arroba', password: 'secreta1' }, false).error);
    assert.ok(validateCredentials({ email: 'a@b.co', password: '123' }, false).error);
    assert.ok(validateCredentials({ email: 'a@b.co', password: 'x'.repeat(73) }, false).error);
    assert.ok(validateCredentials({ email: 'a@b.co', password: 'secreta1', name: 'A' }, true).error);
    assert.equal(validateCredentials({ email: 'a@b.co', password: 'secreta1', name: 'Mariana' }, true).value?.name, 'Mariana');
  });

  it('chat: no vacío y hasta 1000 caracteres', () => {
    assert.ok(validateChatMessage('   ').error);
    assert.ok(validateChatMessage('x'.repeat(1001)).error);
    assert.equal(validateChatMessage('¿Qué desayuno es sano?').error, null);
  });

  it('horas de sueño entre 0 y 24', () => {
    assert.equal(validateSleepHours('9.5').value, 9.5);
    assert.ok(validateSleepHours('25').error);
    assert.ok(validateSleepHours('1e1').error);
    assert.ok(validateSleepHours('nueve').error);
  });
});

describe('espacio familiar', () => {
  const data = Object.fromEntries(UNIFIED_DATA_KEYS.map(key => [key, null]));

  it('acepta solo las claves conocidas', () => {
    assert.equal(checkDataEnvelope(data, null), null);
    assert.match(checkDataEnvelope({ ...data, esAdmin: true }, null) ?? '', /esAdmin/);
  });

  it('conserva claves que ya existían para no romper datos guardados antes', () => {
    assert.equal(checkDataEnvelope({ ...data, campoAntiguo: 1 }, { ...data, campoAntiguo: 0 }), null);
  });

  it('rechaza envíos que superan el tamaño permitido', () => {
    assert.ok(checkDataEnvelope({ ...data, accounts: ['x'.repeat(LIMITS.dataBytes)] }, null));
    assert.ok(checkDataEnvelope('texto', null));
  });

  it('mide bytes en UTF-8', () => {
    assert.equal(utf8ByteLength('abc'), 3);
    assert.equal(utf8ByteLength('ñ'), 2);
    assert.equal(utf8ByteLength('€'), 3);
    assert.equal(utf8ByteLength('😀'), 4);
  });
});
