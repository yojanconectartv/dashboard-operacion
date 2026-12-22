import { test } from 'node:test';
import assert from 'node:assert/strict';
import { tablaSinAutorizar, resumenSinAutorizar } from '../js/excel.js';

const filas = [
  { fecha: '2026-12-17', orden: '9512345', tecnico: 'CARLOS PEREZ', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: null, tipo: 'sin_autorizacion' },
  { fecha: '2026-12-18', orden: '9512346', tecnico: 'ANA DIAZ', motivo_ofs: 'PERMISOS DE ADMINISTRACION', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'razon_distinta', respondio: 'William Reina', supervisor: 'William Reina' },
  { fecha: '2026-12-18', orden: '9512347', tecnico: 'LUIS GIL', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'rechazada', respondio: 'Lina Back' },
  { fecha: '2026-12-18', orden: '9512348', tecnico: 'EVA RUIZ', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'autorizada', respondio: 'Darwin Suárez', supervisor: 'Darwin Armando Suarez Silva' },
];

test('tablaSinAutorizar: todas las razonadas, si quedó autorizada y quién respondió', () => {
  const t = tablaSinAutorizar(filas);
  assert.deepEqual(t[0], ['Fecha', 'Orden', 'Técnico (OFS)', 'Supervisor', 'Razón en OFS', 'Razón en la app', '¿Autorizada?', 'Situación', 'Autorizó / respondió']);
  assert.equal(t.length, 5);
  assert.deepEqual(t[1], ['18/12/2026', '9512346', 'ANA DIAZ', 'William Reina', 'Permisos de administración', 'Cliente no atiende', 'Sí, con otra razón', 'Razón distinta a la autorizada', 'William Reina']);
  assert.deepEqual(t[2], ['18/12/2026', '9512347', 'LUIS GIL', '', 'Cliente no atiende', 'Cliente no atiende', 'No', 'Rechazada en la app y razonada igual', 'Lina Back']);
  assert.deepEqual(t[3], ['18/12/2026', '9512348', 'EVA RUIZ', 'Darwin Armando Suarez Silva', 'Cliente no atiende', 'Cliente no atiende', 'Sí', 'Autorizada en la app', 'Darwin Suárez']);
  assert.deepEqual(t[4], ['17/12/2026', '9512345', 'CARLOS PEREZ', '', 'Cliente no atiende', '', 'No', 'Razonada sin autorización', '']);
});

test('resumenSinAutorizar: conteos y rango de fechas', () => {
  assert.deepEqual(resumenSinAutorizar(filas), { total: 4, autorizadas: 1, sin: 1, distinta: 1, rechazada: 1, desde: '17/12/2026', hasta: '18/12/2026' });
  assert.deepEqual(resumenSinAutorizar([]), { total: 0, autorizadas: 0, sin: 0, distinta: 0, rechazada: 0, desde: null, hasta: null });
});
